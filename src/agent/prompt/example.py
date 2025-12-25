"""
Example prompt configurations using the lean prompt compiler.

This module demonstrates how to use the prompt compiler to generate
agent instructions from YAML templates with variable substitution.
"""

from pathlib import Path
from .compiler import compile_prompt_to_string

# Get the templates directory
TEMPLATES_DIR = Path(__file__).parent / "templates"

# Simple example: Use the basic assistant template with defaults
INSTRUCTIONS = compile_prompt_to_string(
    TEMPLATES_DIR / "simple_assistant" / "main.yaml"
)
