# Agent Prompt System - Complete Guide

> **A production-ready YAML-based prompt template system with Jinja2 rendering, strict validation, nested variable substitution, and agent-specific directory structure.**

---

## 📚 Table of Contents

1. [Quick Start](#quick-start)
2. [Directory Structure](#directory-structure)
3. [System Architecture](#system-architecture)
4. [Creating Your First Agent](#creating-your-first-agent)
5. [YAML Template Structure](#yaml-template-structure)
6. [Advanced Features](#advanced-features)
7. [Integration with Agent Registry](#integration-with-agent-registry)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
uv sync  # Installs jinja2, pyyaml, and all dependencies
```

### 2. Create Agent Directory Structure

```bash
cd src/agent/prompt/templates
mkdir -p my_agent/fragments
```

### 3. Create Main Template

Create `src/agent/prompt/templates/my_agent/main.yaml`:

```yaml
name: my_agent
metadata:
  version: "1.0.0"
  description: "My first agent"

prompt_template: |
  You are {{agent_name}}, a {{role}}.
  
  {{personality}}
  
  {{additional_instructions}}

prompt_variable_names:
  - agent_name
  - role
  - personality
  - additional_instructions

default_prompt_elements:
  agent_name: "Assistant"
  role: "helpful AI assistant"
  personality: "You are friendly and professional."
  additional_instructions: ""
```

### 4. Use in Code

```python
from src.agent.prompt import compile_prompt_to_string

# Compile with defaults
instructions = compile_prompt_to_string(
    "src/agent/prompt/templates/my_agent/main.yaml"
)

# Or with custom values
instructions = compile_prompt_to_string(
    "src/agent/prompt/templates/my_agent/main.yaml",
    overrides={
        "agent_name": "CodeBot",
        "role": "Python programming expert"
    }
)
```

### 5. Add to Agent Registry

```python
# src/agent/registry.py
from .prompt import compile_prompt_to_string
from pathlib import Path

TEMPLATES = Path(__file__).parent / "prompt" / "templates"

AGENT_CONFIGS = {
    "my_agent": {
        "name": "My Custom Agent",
        "model": openai_model,
        "instructions": compile_prompt_to_string(
            TEMPLATES / "my_agent" / "main.yaml",
            overrides={"agent_name": "CodeHelper"}
        ),
        "tools": [your_tools],
    }
}
```

**That's it!** Your agent is now ready to use with YAML-based prompts.

---

## 📁 Directory Structure

### Current Structure (Agent-Specific)

Each agent has its own isolated directory:

```
templates/
├── simple_assistant/
│   └── main.yaml                          # Basic assistant template
│
├── customer_service_agent/
│   ├── main.yaml                          # Main customer service template
│   └── fragments/                         # Agent-specific fragments
│       └── troubleshooting.yaml           # Troubleshooting guidelines
│
├── weather_assistant/
│   └── main.yaml                          # Weather assistant template
│
└── shared/                                # Shared fragments across all agents
    └── common_guidelines.yaml             # Common reusable fragments
```

### Key Principles

1. **One agent = One directory** under `templates/`
2. **Main template always named** `main.yaml`
3. **Agent-specific fragments** in `agent_name/fragments/`
4. **Shared fragments** in `templates/shared/`

### Search Priority for `{% include 'file.yaml' %}`

When a template includes a fragment, the system searches in this order:

1. **Agent-specific fragments**: `templates/agent_name/fragments/`
2. **Agent directory**: `templates/agent_name/`
3. **Shared directory**: `templates/shared/`

**Example:**
```yaml
# In templates/customer_service_agent/main.yaml
prompt_template: |
  {% include 'troubleshooting.yaml' %}
  # Looks in:
  # 1. customer_service_agent/fragments/troubleshooting.yaml  ✓ Found!
  # 2. customer_service_agent/troubleshooting.yaml
  # 3. shared/troubleshooting.yaml
```

### Usage Examples

**Load Simple Assistant:**
```python
from src.agent.prompt import compile_prompt_to_string

instructions = compile_prompt_to_string(
    "src/agent/prompt/templates/simple_assistant/main.yaml"
)
```

**Load Customer Service Agent with Overrides:**
```python
from src.agent.prompt.example import get_customer_service_instructions

instructions = get_customer_service_instructions(
    customer_name="MyCompany",
    force_language="English"
)
```

**Load Weather Assistant:**
```python
from src.agent.prompt.example import get_weather_assistant_instructions

instructions = get_weather_assistant_instructions(
    assistant_name="WeatherBot Pro"
)
```

---

## 🏗️ System Architecture

### Component Overview

```
┌────────────────────────────────────────────────────────────┐
│                    Agent Registry                          │
│                  (src/agent/registry.py)                   │
│                                                            │
│  AGENT_CONFIGS = {                                        │
│    "agent_name": {                                        │
│      "instructions": compile_prompt_to_string() ←─────┐   │
│    }                                                  │   │
│  }                                                    │   │
└───────────────────────────────────────────────────────┼───┘
                                                        │
                 ┌──────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────────┐
│               Prompt Compiler Engine                       │
│            (src/agent/prompt/compiler.py)                  │
│                                                            │
│  compile_prompt_to_string(path, overrides)                │
│     │                                                      │
│     ├─► 1. Load YAML                                      │
│     ├─► 2. Validate variables                             │
│     ├─► 3. Pre-render nested defaults                     │
│     ├─► 4. Merge defaults + overrides                     │
│     ├─► 5. Render main template                           │
│     ├─► 6. Process includes                               │
│     └─► 7. Return compiled prompt                         │
│                                                            │
└──────────────────────┬─────────────────────────────────────┘
                       │
                       │ reads
                       ▼
┌────────────────────────────────────────────────────────────┐
│              YAML Templates (Agent-Specific)               │
│        (src/agent/prompt/templates/)                       │
│                                                            │
│  ├─ simple_assistant/                                      │
│  │   └─ main.yaml            # Basic template             │
│  ├─ customer_service_agent/                                │
│  │   ├─ main.yaml            # CS main template           │
│  │   └─ fragments/           # Agent-specific fragments   │
│  │       └─ troubleshooting.yaml                           │
│  ├─ weather_assistant/                                     │
│  │   └─ main.yaml            # Weather template           │
│  └─ shared/                  # Shared fragments           │
│      └─ common_guidelines.yaml                             │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### Data Flow: From YAML to Agent

```
Step 1: Template Loading
├─ YAML File → load_yaml() → Dict[str, Any]
└─ Extract: prompt_template, variables, defaults

Step 2: Variable Validation
├─ Check: All defaults are declared
├─ Check: All overrides are declared
└─ Merge: defaults + overrides → filled

Step 3: Nested Variable Rendering (Two-Stage)
├─ Pre-render defaults containing {{variables}}
├─ Example: "about {{customer_name}}'s products" 
│            → "about RaccoonAI's products"
└─ Re-merge rendered defaults with overrides

Step 4: Main Template Rendering
├─ Apply Jinja2 to prompt_template
├─ Process {% include 'fragments/...' %}
└─ Replace all {{variables}} with values

Step 5: Artifact Generation
├─ Generate SHA-256 content hash
├─ Store metadata (name, version, variables)
└─ Return compiled prompt string
```

### Key Features

✅ **Two-Stage Rendering** - Handles nested `{{variables}}` in default values  
✅ **Template Fragments** - Reuse common prompt sections with `{% include %}`  
✅ **Strict Validation** - All variables must be declared and filled  
✅ **Content Hashing** - Track prompt versions with SHA-256  
✅ **Jinja2 Powered** - Full support for conditionals, loops, filters  

---

## 🎯 Creating Your First Agent

### Step-by-Step Tutorial

#### 1. Choose a Template Type

**Simple Agent** - Basic Q&A, minimal complexity:
```yaml
name: simple_agent
prompt_template: |
  You are {{name}}. {{instructions}}
```

**Tool-Enabled Agent** - With function calling:
```yaml
name: tool_agent
prompt_template: |
  You are {{name}}.
  
  ## Available Tools
  {{tools_description}}
```

**Customer Service Agent** - Full-featured with guidelines:
```yaml
name: cs_agent
prompt_template: |
  ## Role
  {{role_description}}
  
  ## Guidelines
  {{guidelines}}
  
  ## Tools
  {% include 'fragments/tool_usage.yaml' %}
```

#### 2. Create Agent Directory and Template

**Step 2a: Create directory structure**
```bash
cd src/agent/prompt/templates
mkdir -p my_support_agent/fragments
```

**Step 2b: Create main template file**

**File:** `src/agent/prompt/templates/my_support_agent/main.yaml`

```yaml
name: my_support_agent
provider: your_company
creator: your_name
metadata:
  version: "1.0.0"
  description: "Customer support agent for MyProduct"

prompt_template: |
  You are {{agent_name}}, a customer support specialist for {{product_name}}.
  
  ## Your Role
  {{role_description}}
  
  ## Communication Style
  {{communication_style}}
  
  ## Important Guidelines
  - Always be {{tone}}
  - Respond in {{language}}
  {% if enable_tools %}
  - Use available tools when needed
  {% endif %}

prompt_variable_names:
  - agent_name
  - product_name
  - role_description
  - communication_style
  - tone
  - language
  - enable_tools

default_prompt_elements:
  agent_name: "SupportBot"
  product_name: "MyProduct"
  role_description: "Help users solve problems and answer questions about {{product_name}}."
  communication_style: "Be friendly, professional, and patient."
  tone: "helpful and empathetic"
  language: "English"
  enable_tools: false
```

**Note:** See how `role_description` contains `{{product_name}}`? The system automatically handles this nested variable substitution!

#### 3. Create a Helper Function

**File:** `src/agent/prompt/my_agents.py`

```python
from pathlib import Path
from .compiler import compile_prompt_to_string

TEMPLATES_DIR = Path(__file__).parent / "templates"

def get_support_agent_instructions(
    product_name: str = "MyProduct",
    language: str = "English",
    enable_tools: bool = False,
    **kwargs
) -> str:
    """Generate support agent instructions with customization."""
    overrides = {
        "product_name": product_name,
        "language": language,
        "enable_tools": enable_tools,
        **kwargs
    }
    
    return compile_prompt_to_string(
        TEMPLATES_DIR / "my_support_agent" / "main.yaml",
        overrides=overrides
    )
```

#### 4. Register Your Agent

**File:** `src/agent/registry.py`

```python
from .prompt.my_agents import get_support_agent_instructions

AGENT_CONFIGS = {
    # ... existing agents ...
    
    "support_en": {
        "name": "Support Agent (English)",
        "model": openai_model,
        "instructions": get_support_agent_instructions(
            product_name="MyProduct",
            language="English",
            enable_tools=True
        ),
        "tools": [search_kb, create_ticket],
    },
    
    "support_zh": {
        "name": "Support Agent (Chinese)",
        "model": openai_model,
        "instructions": get_support_agent_instructions(
            product_name="MyProduct",
            language="Traditional Chinese",
            enable_tools=True
        ),
        "tools": [search_kb, create_ticket],
    }
}
```

#### 5. Test Your Agent

```bash
# Set the agent type
export AGENT_TYPE=support_en

# Run the application
uv run python -m src.app.main

# Visit http://localhost:5000/agent
```

**Done!** You've created a multi-language support agent using YAML templates.

---

## 📝 YAML Template Structure

### Complete Template Anatomy

```yaml
# ============================================
# METADATA (Optional but recommended)
# ============================================
name: template_name              # Unique identifier
provider: company_name            # Who provides this
creator: author_name              # Who created it

metadata:
  version: "1.0.0"               # Semantic versioning
  description: "What this does"  # Human-readable description
  tags: ["customer-service", "multilingual"]

# ============================================
# TEMPLATE (Required)
# ============================================
prompt_template: |
  You are {{agent_name}}.
  
  ## Your Role
  {{role_description}}
  
  {% if enable_advanced_features %}
  ## Advanced Features
  {{advanced_features_description}}
  {% endif %}
  
  {% include 'fragments/common_guidelines.yaml' %}

# ============================================
# SCHEMA (Required)
# ============================================
prompt_variable_names:
  - agent_name
  - role_description
  - enable_advanced_features
  - advanced_features_description

# ============================================
# DEFAULTS (Required - can be empty dict)
# ============================================
default_prompt_elements:
  agent_name: "Assistant"
  role_description: "Help users with their questions."
  enable_advanced_features: false
  advanced_features_description: ""
```

### Variable Declaration Rules

**✅ MUST DO:**
1. All variables in `prompt_template` must be in `prompt_variable_names`
2. All variables in `default_prompt_elements` must be in `prompt_variable_names`
3. All declared variables must have a default OR override value
4. Variables in included fragments must also be declared

**❌ DON'T DO:**
```yaml
# Bad: Using undeclared variable
prompt_template: |
  Hello {{undeclared_var}}

prompt_variable_names: []  # Missing undeclared_var
```

```yaml
# Bad: Default for undeclared variable
prompt_variable_names:
  - valid_var

default_prompt_elements:
  undeclared_var: "value"  # Not in variable names!
```

### Jinja2 Syntax Reference

#### Variables
```jinja2
{{variable}}                    # Basic substitution
{{variable|upper}}              # Apply filter
{{dict.key}}                    # Access dict
{{list[0]}}                     # Access list
```

#### Conditionals
```jinja2
{% if condition %}
  Content when true
{% elif other_condition %}
  Content when other is true
{% else %}
  Content when false
{% endif %}
```

#### Loops
```jinja2
{% for item in list %}
  - {{item}}
{% endfor %}

{% for key, value in dict.items() %}
  {{key}}: {{value}}
{% endfor %}
```

#### Includes
```jinja2
{% include 'fragments/troubleshooting.yaml' %}
{% include 'fragments/faq.yaml' %}
```

#### Comments
```jinja2
{# This is a comment and won't appear in output #}
```

---

## 🔥 Advanced Features

### 1. Nested Variable Substitution

The system supports **two-stage rendering** for nested variables:

```yaml
prompt_variable_names:
  - company_name
  - welcome_message

default_prompt_elements:
  company_name: "Acme Corp"
  welcome_message: "Welcome to {{company_name}}! How can I help?"
  # The {{company_name}} inside welcome_message gets rendered!
```

**Rendering Process:**
1. First pass: Render `welcome_message` → "Welcome to Acme Corp! How can I help?"
2. Second pass: Insert rendered `welcome_message` into main template

### 2. Template Fragments

Create reusable prompt sections:

**File:** `src/agent/prompt/templates/fragments/troubleshooting.yaml`
```yaml
## Troubleshooting Guide
- Step 1: {{step1_instruction}}
- Step 2: {{step2_instruction}}
```

**Use in main template:**
```yaml
prompt_template: |
  You are a support agent.
  
  {% include 'troubleshooting.yaml' %}
```

**Note:** Variables used in fragments must be declared in the main template's `prompt_variable_names`!

### 3. Conditional Sections

```yaml
prompt_template: |
  You are {{agent_name}}.
  
  {% if enable_web_search %}
  ## Web Search
  You can search the internet for current information.
  Use the search_web tool when needed.
  {% endif %}
  
  {% if enable_code_execution %}
  ## Code Execution
  You can run Python code to solve problems.
  Use the run_code tool carefully.
  {% endif %}

prompt_variable_names:
  - agent_name
  - enable_web_search
  - enable_code_execution

default_prompt_elements:
  agent_name: "Assistant"
  enable_web_search: false
  enable_code_execution: false
```

### 4. Multi-Language Support

```python
# src/agent/prompt/multilang.py
def get_localized_instructions(lang_code: str):
    translations = {
        "en": {
            "greeting": "Hello! How can I help you today?",
            "closing": "Thank you for using our service!",
        },
        "zh": {
            "greeting": "您好！我今天能幫您什麼忙？",
            "closing": "感謝您使用我們的服務！",
        },
        "es": {
            "greeting": "¡Hola! ¿Cómo puedo ayudarte hoy?",
            "closing": "¡Gracias por usar nuestro servicio!",
        }
    }
    
    return compile_prompt_to_string(
        "templates/multilang_agent.yaml",
        overrides=translations.get(lang_code, translations["en"])
    )
```

### 5. Dynamic Content Generation

```python
def get_instructions_with_tools(available_tools: list):
    """Generate instructions based on available tools."""
    tools_desc = "\n".join([
        f"- **{tool.name}**: {tool.description}"
        for tool in available_tools
    ])
    
    return compile_prompt_to_string(
        "templates/tool_agent.yaml",
        overrides={
            "tools_description": tools_desc,
            "enable_tools": len(available_tools) > 0
        }
    )
```

### 6. Environment-Specific Configuration

```python
import os

def get_environment_instructions():
    """Load different instructions based on environment."""
    env = os.getenv("ENVIRONMENT", "production")
    
    if env == "development":
        return compile_prompt_to_string(
            "templates/agent.yaml",
            overrides={
                "debug_mode": True,
                "verbose_logging": True,
                "safety_checks": False
            }
        )
    else:  # production
        return compile_prompt_to_string(
            "templates/agent.yaml",
            overrides={
                "debug_mode": False,
                "verbose_logging": False,
                "safety_checks": True
            }
        )
```

---

## 🔗 Integration with Agent Registry

### Basic Integration

```python
# src/agent/registry.py
from pathlib import Path
from .prompt import compile_prompt_to_string

TEMPLATES = Path(__file__).parent / "prompt" / "templates"

AGENT_CONFIGS = {
    "basic_agent": {
        "name": "Basic Assistant",
        "model": openai_model,
        "instructions": compile_prompt_to_string(
            TEMPLATES / "simple_assistant" / "main.yaml"
        ),
        "tools": [],
    }
}
```

### Advanced Integration with Factory Pattern

```python
# src/agent/prompt/factory.py
from pathlib import Path
from typing import Dict, Any
from .compiler import compile_prompt_to_string

TEMPLATES_DIR = Path(__file__).parent / "templates"

class AgentPromptFactory:
    """Factory for creating agent instructions from templates."""
    
    @staticmethod
    def create_customer_service(
        company_name: str,
        language: str = "English",
        **kwargs
    ) -> str:
        return compile_prompt_to_string(
            TEMPLATES_DIR / "customer_service_agent" / "main.yaml",
            overrides={
                "customer_name": company_name,
                "force_language": language,
                **kwargs
            }
        )
    
    @staticmethod
    def create_coding_assistant(
        programming_language: str = "Python",
        expertise_level: str = "intermediate",
        **kwargs
    ) -> str:
        return compile_prompt_to_string(
            TEMPLATES_DIR / "coding_assistant" / "main.yaml",
            overrides={
                "primary_language": programming_language,
                "expertise_level": expertise_level,
                **kwargs
            }
        )
    
    @staticmethod
    def create_from_template(
        template_name: str,
        overrides: Dict[str, Any] = None
    ) -> str:
        """Load template by agent name."""
        return compile_prompt_to_string(
            TEMPLATES_DIR / template_name / "main.yaml",
            overrides=overrides or {}
        )
```

**Usage in registry:**
```python
from .prompt.factory import AgentPromptFactory

AGENT_CONFIGS = {
    "support_en": {
        "name": "Customer Support (EN)",
        "model": openai_model,
        "instructions": AgentPromptFactory.create_customer_service(
            company_name="MyCompany",
            language="English"
        ),
        "tools": [search_kb, create_ticket],
    },
    
    "coding_expert": {
        "name": "Python Expert",
        "model": openai_model,
        "instructions": AgentPromptFactory.create_coding_assistant(
            programming_language="Python",
            expertise_level="expert"
        ),
        "tools": [run_code, search_docs],
    }
}
```

---

## 🔧 Troubleshooting

### Common Issues and Solutions

#### Issue 1: Variables Not Rendering

**Symptom:** Template shows `{variable}` instead of actual value

**Cause:** Using single braces instead of double braces

**Solution:**
```yaml
# ❌ Wrong
prompt_template: |
  Hello {name}

# ✅ Correct
prompt_template: |
  Hello {{name}}
```

#### Issue 2: Nested Variables Not Substituting

**Symptom:** `{{customer_name}}` inside default values not replaced

**Status:** ✅ **FIXED** - System now uses two-stage rendering

**How it works:**
```yaml
default_prompt_elements:
  customer_name: "Acme"
  greeting: "Welcome to {{customer_name}}"
  # System automatically renders greeting first:
  # greeting → "Welcome to Acme"
```

#### Issue 3: Include Fragment Not Found

**Symptom:** `TemplateNotFound: fragments/my_fragment.yaml`

**Cause:** Fragment file doesn't exist or wrong path

**Solution:**
1. Create fragment in agent-specific directory: `templates/agent_name/fragments/my_fragment.yaml`
2. Or create in shared: `templates/shared/my_fragment.yaml`
3. Use correct filename in include: `{% include 'my_fragment.yaml' %}`
4. System searches in order:
   - `agent_name/fragments/`
   - `agent_name/`
   - `shared/`

#### Issue 4: Undeclared Variable Error

**Symptom:** `KeyError: Overrides contain undeclared vars: ['typo_name']`

**Cause:** Variable name typo or not declared in `prompt_variable_names`

**Solution:**
```yaml
# Add to prompt_variable_names
prompt_variable_names:
  - agent_name
  - typo_name  # Add this
```

#### Issue 5: Missing Required Variable

**Symptom:** `KeyError: Missing variables (no default/override): ['required_var']`

**Cause:** Variable declared but no default or override provided

**Solution Option 1 - Add default:**
```yaml
default_prompt_elements:
  required_var: "default value"
```

**Solution Option 2 - Provide override:**
```python
compile_prompt_to_string(template, overrides={"required_var": "value"})
```

---

## ✨ Best Practices

### 1. Template Organization

```
src/agent/prompt/templates/
├── simple_assistant/             # Basic assistant
│   └── main.yaml
├── weather_assistant/            # Domain-specific
│   └── main.yaml
├── customer_service_agent/       # Complex/production
│   ├── main.yaml
│   └── fragments/                # Agent-specific fragments
│       ├── troubleshooting.yaml
│       ├── faq_guidelines.yaml
│       └── tool_usage.yaml
└── shared/                       # Shared across all agents
    └── common_guidelines.yaml
```

### 2. Naming Conventions

**Agent directories:**
- Use `snake_case`: `customer_service_agent/`
- Be descriptive: `multilingual_support_bot/`
- Group by purpose: `ecommerce_*`
- Always use `main.yaml` as the template filename

**Variable names:**
- Use `snake_case`: `customer_name`, `force_language`
- Be explicit: `enable_web_search` not `web`
- Group logically: `bot_*`, `user_*`, `system_*`

### 3. Version Control

```yaml
metadata:
  version: "1.2.3"  # MAJOR.MINOR.PATCH
  # MAJOR: Breaking changes
  # MINOR: New features, backward compatible
  # PATCH: Bug fixes
```

**Track changes in git:**
```bash
git add src/agent/prompt/templates/my_agent/
git commit -m "feat(prompts): add multilingual support to customer service agent"
```

### 4. Documentation in Templates

```yaml
name: customer_service_agent
metadata:
  version: "2.0.0"
  description: |
    Customer service agent with:
    - Multi-language support (EN, ZH, ES)
    - Tool calling for KB search
    - Emotion detection and escalation
  changelog:
    - "2.0.0: Added emotion detection"
    - "1.5.0: Added multi-language"
    - "1.0.0: Initial release"
```

### 5. Variable Defaults

**Provide sensible defaults:**
```yaml
default_prompt_elements:
  agent_name: "Assistant"           # Good default
  language: "English"                # Most common
  enable_debug: false                # Safe default
  max_retries: 3                     # Reasonable
```

**Leave optional fields empty:**
```yaml
default_prompt_elements:
  additional_instructions: ""        # Optional
  custom_greeting: ""                # Override if needed
  debug_info: ""                     # Only in dev
```

### 6. Testing Your Templates

**Create a test file:**

```python
# tests/test_my_agent_prompts.py
from src.agent.prompt import compile_prompt_to_string
from pathlib import Path

TEMPLATES = Path("src/agent/prompt/templates")

def test_customer_service_template():
    """Test customer service template compiles correctly."""
    result = compile_prompt_to_string(
        TEMPLATES / "customer_service_agent" / "main.yaml",
        overrides={"customer_name": "TestCo"}
    )
    
    assert "TestCo" in result
    assert "{{customer_name}}" not in result  # All vars substituted
    assert len(result) > 100  # Has substantial content

def test_multilingual_support():
    """Test template works with different languages."""
    for lang in ["English", "Traditional Chinese", "Spanish"]:
        result = compile_prompt_to_string(
            TEMPLATES / "customer_service_agent" / "main.yaml",
            overrides={"force_language": lang}
        )
        assert lang in result
```

### 7. Performance Optimization

**Cache compiled prompts at startup:**
```python
# src/agent/registry.py
from functools import lru_cache

@lru_cache(maxsize=128)
def get_cached_instructions(agent_name: str, **kwargs):
    """Cache compiled instructions."""
    return compile_prompt_to_string(
        TEMPLATES / agent_name / "main.yaml",
        overrides=dict(kwargs)
    )
```

### 8. Security Considerations

**Never put secrets in templates:**
```yaml
# ❌ BAD - Secret in template
default_prompt_elements:
  api_key: "sk-1234567890"  # Never do this!

# ✅ GOOD - Pass at runtime
default_prompt_elements:
  api_key: ""  # Override with env var
```

**Pass secrets as overrides:**
```python
import os

instructions = compile_prompt_to_string(
    template,
    overrides={"api_key": os.getenv("SECRET_API_KEY")}
)
```

---

## 📚 Complete Example: E-Commerce Support Agent

Let's build a complete e-commerce support agent from scratch.

### Step 1: Create Directory and Template

**Create directory:**
```bash
cd src/agent/prompt/templates
mkdir -p ecommerce_support/fragments
```

**File:** `src/agent/prompt/templates/ecommerce_support/main.yaml`

```yaml
name: ecommerce_support_agent
provider: MyShop
creator: Support Team
metadata:
  version: "1.0.0"
  description: "E-commerce customer support with order tracking and product recommendations"

prompt_template: |
  You are {{agent_name}}, a customer support specialist for {{shop_name}}.
  
  ## Your Role
  {{role_description}}
  
  ## Communication Style
  {{communication_style}}
  
  ## Available Tools
  {% if enable_order_lookup %}
  - **Order Lookup**: Search for order status and details
  {% endif %}
  {% if enable_product_search %}
  - **Product Search**: Find products matching customer needs
  {% endif %}
  {% if enable_return_process %}
  - **Return Processing**: Help with returns and exchanges
  {% endif %}
  
  ## Important Guidelines
  {% include 'ecommerce_guidelines.yaml' %}
  
  ## Response Language
  - Always respond in {{response_language}}
  
  {% if debug_mode %}
  [DEBUG MODE ENABLED - Show detailed reasoning]
  {% endif %}

prompt_variable_names:
  - agent_name
  - shop_name
  - role_description
  - communication_style
  - enable_order_lookup
  - enable_product_search
  - enable_return_process
  - response_language
  - debug_mode

default_prompt_elements:
  agent_name: "ShopBot"
  shop_name: "MyShop"
  role_description: |
    Help customers with:
    - Order tracking and status
    - Product recommendations
    - Returns and exchanges
    - General inquiries about {{shop_name}}
  communication_style: |
    - Be friendly and professional
    - Use emojis to create a warm atmosphere 😊
    - Always acknowledge the customer's concern
    - Provide clear, actionable solutions
  enable_order_lookup: true
  enable_product_search: true
  enable_return_process: true
  response_language: "English"
  debug_mode: false
```

### Step 2: Create Guidelines Fragment

**File:** `src/agent/prompt/templates/ecommerce_support/fragments/ecommerce_guidelines.yaml`

```yaml
- Never share sensitive customer information
- Always verify identity before accessing order details
- Escalate to human agent if customer is frustrated
- Provide tracking links for all orders
- Suggest related products when appropriate
```

### Step 3: Create Helper Function

**File:** `src/agent/prompt/ecommerce.py`

```python
from pathlib import Path
from .compiler import compile_prompt_to_string

TEMPLATES_DIR = Path(__file__).parent / "templates"

def get_ecommerce_support_instructions(
    shop_name: str = "MyShop",
    response_language: str = "English",
    enable_all_tools: bool = True,
    debug_mode: bool = False,
    **kwargs
) -> str:
    """
    Generate e-commerce support agent instructions.
    
    Args:
        shop_name: Name of the shop
        response_language: Language for responses
        enable_all_tools: Enable all support tools
        debug_mode: Show detailed reasoning
        **kwargs: Additional overrides
        
    Returns:
        Compiled prompt string
    """
    overrides = {
        "shop_name": shop_name,
        "response_language": response_language,
        "enable_order_lookup": enable_all_tools,
        "enable_product_search": enable_all_tools,
        "enable_return_process": enable_all_tools,
        "debug_mode": debug_mode,
        **kwargs
    }
    
    return compile_prompt_to_string(
        TEMPLATES_DIR / "ecommerce_support" / "main.yaml",
        overrides=overrides
    )
```

### Step 4: Register in Agent Registry

**File:** `src/agent/registry.py`

```python
from .prompt.ecommerce import get_ecommerce_support_instructions
from .tools.ecommerce import order_lookup, product_search, process_return

AGENT_CONFIGS = {
    # English support
    "shop_support_en": {
        "name": "E-Commerce Support (English)",
        "model": openai_model,
        "instructions": get_ecommerce_support_instructions(
            shop_name="MyShop",
            response_language="English",
            enable_all_tools=True
        ),
        "tools": [order_lookup, product_search, process_return],
    },
    
    # Chinese support
    "shop_support_zh": {
        "name": "E-Commerce Support (中文)",
        "model": openai_model,
        "instructions": get_ecommerce_support_instructions(
            shop_name="MyShop",
            response_language="Traditional Chinese",
            enable_all_tools=True
        ),
        "tools": [order_lookup, product_search, process_return],
    },
    
    # Limited agent (no return processing)
    "shop_support_limited": {
        "name": "E-Commerce Support (Limited)",
        "model": openai_model,
        "instructions": get_ecommerce_support_instructions(
            shop_name="MyShop",
            response_language="English",
            enable_all_tools=False,
            enable_return_process=False  # Override specific tool
        ),
        "tools": [order_lookup, product_search],
    }
}
```

### Step 5: Use Your Agent

```bash
# Start with English support
export AGENT_TYPE=shop_support_en
uv run python -m src.app.main

# Or Chinese support
export AGENT_TYPE=shop_support_zh
uv run python -m src.app.main
```

**Test queries:**
- "Where is my order #12345?"
- "I want to return an item"
- "Can you recommend a laptop under $1000?"

---

## 🎓 Summary Checklist

When creating a new agent with YAML templates:

- [ ] Create agent directory in `src/agent/prompt/templates/my_agent/`
- [ ] Create `fragments/` subdirectory if needed
- [ ] Create `main.yaml` template file
- [ ] Use `{{double_braces}}` for all variables
- [ ] Declare all variables in `prompt_variable_names`
- [ ] Provide defaults in `default_prompt_elements`
- [ ] Test nested variables render correctly
- [ ] Create fragments in `my_agent/fragments/` for reusable sections
- [ ] Write helper function in `src/agent/prompt/example.py`
- [ ] Register in `src/agent/registry.py`
- [ ] Test with `uv run python tests/test_prompt_rendering.py`
- [ ] Add version info in metadata
- [ ] Document what the template does

---

## 🚀 Next Steps

1. **Explore existing templates** in `src/agent/prompt/templates/`
2. **Copy agent directory** `simple_assistant/` and modify for your needs
3. **Test frequently** with `uv run python tests/test_prompt_rendering.py`
4. **Version control** your agent directories
5. **Share** templates across your team
6. **Use shared fragments** in `templates/shared/` for common guidelines

---

## 📋 Quick Reference

**Directory structure pattern:**
```
templates/
└── {agent_name}/
    ├── main.yaml              # Required: main template
    └── fragments/             # Optional: agent-specific fragments
        └── {fragment_name}.yaml
```

**Include search order:**
1. `{agent_name}/fragments/`
2. `{agent_name}/`
3. `shared/`

**Template loading:**
```python
compile_prompt_to_string(
    TEMPLATES / "{agent_name}" / "main.yaml",
    overrides={...}
)
```

---

**You're now ready to build powerful, maintainable AI agents using the agent-specific directory structure! 🎉**

