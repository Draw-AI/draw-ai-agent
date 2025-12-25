"""
Lean Prompt Compiler

A lightweight, production-ready prompt template compiler that:
- Loads YAML-based prompt templates with Jinja2 rendering
- Validates all variables are declared and filled
- Generates immutable prompt artifacts with content hashing
- Supports override mechanisms for runtime customization
"""

from __future__ import annotations
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional

import yaml
from jinja2 import Environment, StrictUndefined, TemplateError, meta, FileSystemLoader, nodes

# ---- Jinja env cached globally (for simple cases without includes)
_JINJA_ENV = Environment(
    autoescape=False,
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True
)


def _sha256(o: Any) -> str:
    """Generate SHA-256 hash of any JSON-serializable object."""
    return hashlib.sha256(
        json.dumps(o, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def load_yaml(path: str | Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _create_jinja_env_with_loader(template_file_path: Path) -> Environment:
    """
    Create a Jinja2 environment with FileSystemLoader for agent-specific templates.

    Args:
        template_file_path: Full path to the template file

    Returns:
        Configured Jinja2 Environment with proper search paths
    """
    # Agent directory (e.g., templates/customer_service_agent/)
    agent_dir = template_file_path.parent

    # Templates root directory (e.g., templates/)
    templates_root = agent_dir.parent

    # Set up search paths in priority order
    search_paths = [
        str(agent_dir / "fragments"),   # Agent-specific fragments
        str(agent_dir),                  # Agent directory
        str(templates_root / "shared"),  # Shared fragments across agents
    ]

    return Environment(
        loader=FileSystemLoader(search_paths),
        autoescape=False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True
    )


def discover_template_vars(template_src: str) -> List[str]:
    """
    Discover all undeclared variables used in a Jinja2 template.

    Args:
        template_src: Jinja2 template source string

    Returns:
        Sorted list of variable names used in the template
    """
    ast = _JINJA_ENV.parse(template_src)
    return sorted(meta.find_undeclared_variables(ast))


def discover_template_vars_with_includes(template_src: str, template_file_path: Path) -> List[str]:
    """
    Discover all undeclared variables including those in included templates.

    Args:
        template_src: Jinja2 template source string
        template_file_path: Full path to the template file

    Returns:
        Sorted list of variable names used in template and includes
    """
    env = _create_jinja_env_with_loader(template_file_path)

    # Parse main template
    ast = env.parse(template_src)
    variables = set(meta.find_undeclared_variables(ast))

    # Find include nodes and scan those files too
    for node in ast.find_all(nodes.Include):
        if hasattr(node.template, 'value'):  # Static include
            include_name = node.template.value
            try:
                # Load the included template
                include_template = env.get_template(include_name)
                include_ast = env.parse(include_template.source)
                include_vars = meta.find_undeclared_variables(include_ast)
                variables.update(include_vars)
            except Exception:
                # If include file doesn't exist or can't be parsed, skip it
                pass

    return sorted(variables)


def compile_prompt_fast(
    template_yaml_path: str | Path,
    overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Compile a prompt template with strict validation and hashing.

    Args:
        template_yaml_path: Path to YAML template file
        overrides: Optional dict of variable overrides at runtime

    Returns:
        Dict containing:
        - template_name: Name of the template
        - version: Template version
        - variables_used: List of variables actually used in template
        - variables_filled: All variable values used for rendering
        - rendered_prompt: The final compiled prompt string
        - content_hash: SHA-256 hash for artifact tracking

    Raises:
        ValueError: If template validation fails
        KeyError: If required variables are missing
        TemplateError: If Jinja2 rendering fails
    """
    # Load template specification
    template_path = Path(template_yaml_path)

    spec = load_yaml(template_path)
    tmpl_src: str = spec["prompt_template"]
    declared: List[str] = spec.get("prompt_variable_names", [])
    defaults: Dict[str, Any] = spec.get("default_prompt_elements", {})
    meta_info = spec.get("metadata", {})
    name = spec.get("name", "unnamed")

    # 1) Guard: defaults must be declared
    unknown_defaults = set(defaults) - set(declared)
    if unknown_defaults:
        raise ValueError(
            f"default_prompt_elements contain undeclared vars: {sorted(unknown_defaults)}"
        )

    # 2) Merge vars (overrides take precedence)
    overrides = overrides or {}
    unknown_overrides = set(overrides) - set(declared)
    if unknown_overrides:
        raise KeyError(
            f"Overrides contain undeclared vars: {sorted(unknown_overrides)}"
        )

    filled = {**defaults, **overrides}

    # 3) Pre-render default values that contain variables
    env_for_defaults = _create_jinja_env_with_loader(template_path)
    rendered_defaults = {}
    for key, value in defaults.items():
        if isinstance(value, str) and "{{" in value:
            try:
                rendered_defaults[key] = env_for_defaults.from_string(value).render(**filled)
            except TemplateError:
                rendered_defaults[key] = value
        else:
            rendered_defaults[key] = value

    # Re-merge with rendered defaults
    filled = {**rendered_defaults, **overrides}

    # 4) Guard: declared vars must exist (at least empty string)
    missing = [v for v in declared if v not in filled]
    if missing:
        raise KeyError(
            f"Missing variables (no default/override): {sorted(missing)}"
        )

    # 5) Guard: template doesn't reference undeclared variables (including includes)
    used_by_template = set(discover_template_vars_with_includes(tmpl_src, template_path))
    undeclared_in_template = used_by_template - set(declared)
    if undeclared_in_template:
        raise ValueError(
            f"Template uses vars not in prompt_variable_names: {sorted(undeclared_in_template)}"
        )

    # 6) Render with include support (StrictUndefined -> error on missing)
    try:
        env = _create_jinja_env_with_loader(template_path)
        template = env.from_string(tmpl_src)
        rendered = template.render(**filled)
    except TemplateError as te:
        raise ValueError(f"Template rendering error: {te}") from te

    # 7) Artifact hash (immutable compiled prompt)
    artifact = {
        "template_name": name,
        "version": meta_info.get("version", "0.0.0"),
        "variables_used": sorted(used_by_template),
        "variables_filled": filled,
        "rendered_prompt": rendered,
    }
    artifact["content_hash"] = _sha256({
        "name": name,
        "version": artifact["version"],
        "tmpl": tmpl_src,
        "vars": filled
    })

    return artifact


def compile_prompt_to_string(
    template_yaml_path: str | Path,
    overrides: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Convenience function to compile a prompt and return just the rendered string.

    Args:
        template_yaml_path: Path to YAML template file
        overrides: Optional dict of variable overrides

    Returns:
        The compiled prompt as a string
    """
    artifact = compile_prompt_fast(template_yaml_path, overrides)
    return artifact["rendered_prompt"]
