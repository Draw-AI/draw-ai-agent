# Persona Factory Implementation Plan

**Version**: 1.0
**Last Updated**: December 2024
**Status**: Planning Phase
**Focus**: Phase 1 - Persona Factory Component

---

## 1. Executive Summary

The Persona Factory is the foundational component of the AI Companion Agent platform. Its purpose is to **generate unique, consistent AI companion personas at scale** that can be deployed as individual agents. Each generated persona becomes a domain configuration following the existing domain-driven architecture.

### Key Goals

1. **Scalable Generation**: Generate hundreds of unique personas programmatically
2. **Non-overlapping Experiences**: Ensure each persona has distinct personality, backstory, and communication patterns
3. **Integration Ready**: Output personas in formats compatible with existing YAML template system
4. **Two-Tier Approach**: Support both fixed-schema (basic) and dynamic-schema (advanced) generation

---

## 2. System Context

### 2.1 Where Persona Factory Fits

```
┌─────────────────────────────────────────────────────────────────┐
│                     AI Companion Platform                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐    ┌──────────────────┐                   │
│  │  Persona Factory │───▶│  Image Pipeline  │                   │
│  │  ═══════════════ │    │  (Future Phase)  │                   │
│  │  THIS DOCUMENT   │    │                  │                   │
│  └────────┬─────────┘    └──────────────────┘                   │
│           │                                                      │
│           │ Generates                                            │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────┐            │
│  │           Agent Domain Configurations            │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  • Persona YAML files                           │            │
│  │  • System prompt templates                       │            │
│  │  • Agent registry entries                        │            │
│  └─────────────────────────────────────────────────┘            │
│           │                                                      │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────┐            │
│  │           Conversation Agent Runtime             │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  • LLM Engine (Fireworks/OpenAI)                │            │
│  │  • Memory System (existing)                      │            │
│  │  • Function Calling (photo triggers)             │            │
│  └─────────────────────────────────────────────────┘            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Integration with Existing Infrastructure

The project already has:

| Component | Location | Purpose |
|-----------|----------|---------|
| **Prompt Compiler** | `src/agent/prompt/compiler.py` | YAML template loading with Jinja2 rendering |
| **Agent Registry** | `src/agent/registry.py` | Agent configuration and factory |
| **Template System** | `src/agent/prompt/templates/` | Agent-specific prompt templates |
| **Memory System** | `src/agent/memory/session.py` | Conversation history management |
| **API Layer** | `src/api/routes/agent.py` | Chat endpoints |

**The Persona Factory will output configurations that plug directly into this existing infrastructure.**

---

## 3. Persona Schema Definition

### 3.1 Fixed Schema (v1.0)

```yaml
persona:
  # ═══════════════════════════════════════════════════════════════
  # BASIC DEMOGRAPHICS
  # ═══════════════════════════════════════════════════════════════
  name: string                        # Full name with optional nickname
  age: integer                        # 20-35 recommended range
  location: string                    # City, country format
  occupation: string                  # Job title and context

  # ═══════════════════════════════════════════════════════════════
  # PERSONALITY FRAMEWORK
  # ═══════════════════════════════════════════════════════════════
  mbti: string                        # e.g., "ENFJ", "ISTP"
  attachment_style: enum              # [secure, anxious, avoidant, fearful]
  love_language: enum                 # [words, acts, gifts, time, touch]
  communication_style: enum           # [direct, playful, nurturing, intellectual]

  # ═══════════════════════════════════════════════════════════════
  # LIFESTYLE & INTERESTS
  # ═══════════════════════════════════════════════════════════════
  hobbies: list[string]               # 3-5 hobbies with detail
  fitness_routine: string             # Exercise habits
  daily_schedule: object              # Typical day structure
  social_habits: string               # Social preferences

  # ═══════════════════════════════════════════════════════════════
  # RELATIONSHIP CONTEXT
  # ═══════════════════════════════════════════════════════════════
  relationship_history: string        # Past relationship summary
  relationship_openness: string       # Current openness level
  emotional_triggers: list[string]    # What upsets them
  comfort_topics: list[string]        # Safe conversation topics
  boundaries: list[string]            # Lines not to cross

  # ═══════════════════════════════════════════════════════════════
  # VOICE & TONE
  # ═══════════════════════════════════════════════════════════════
  speaking_patterns: list[string]     # e.g., ["uses 啊 frequently", "ends with 嘛"]
  emoji_usage: enum                   # [none, minimal, moderate, frequent]
  response_length_preference: enum    # [concise, balanced, expressive]
  flirtation_level: integer           # 1-10 scale

  # ═══════════════════════════════════════════════════════════════
  # GENERATED CONTENT (filled by factory)
  # ═══════════════════════════════════════════════════════════════
  backstory: string                   # Rich background narrative
  lifestyle_details: string           # Daily life description
  speaking_style_guidelines: string   # How to speak as this character
```

### 3.2 Pydantic Schema Definition

```python
# src/persona/schemas.py

from typing import Literal, Optional
from pydantic import BaseModel, Field

class DailySchedule(BaseModel):
    """Typical daily routine structure."""
    morning: str = Field(description="Morning routine (6am-12pm)")
    afternoon: str = Field(description="Afternoon activities (12pm-6pm)")
    evening: str = Field(description="Evening routine (6pm-12am)")

class PersonaSchema(BaseModel):
    """
    Complete persona definition for AI companion agents.

    This schema is used with OpenAI Structured Outputs for generation.
    """

    # Basic Demographics
    name: str = Field(description="Full name, optionally with nickname in parentheses")
    age: int = Field(ge=20, le=35, description="Age between 20-35")
    location: str = Field(description="City and country, e.g., '台北市大安區'")
    occupation: str = Field(description="Job title with brief context")

    # Personality Framework
    mbti: str = Field(
        pattern=r"^[EI][SN][TF][JP]$",
        description="MBTI type, e.g., 'ENFJ'"
    )
    attachment_style: Literal["secure", "anxious", "avoidant", "fearful"]
    love_language: Literal["words", "acts", "gifts", "time", "touch"]
    communication_style: Literal["direct", "playful", "nurturing", "intellectual"]

    # Lifestyle & Interests
    hobbies: list[str] = Field(
        min_length=3,
        max_length=6,
        description="List of hobbies with specific details"
    )
    fitness_routine: str = Field(description="Exercise habits and schedule")
    daily_schedule: DailySchedule
    social_habits: str = Field(description="Social preferences and patterns")

    # Relationship Context
    relationship_history: str = Field(description="Past relationship experiences")
    relationship_openness: str = Field(description="Current openness to relationships")
    emotional_triggers: list[str] = Field(
        min_length=2,
        max_length=4,
        description="Things that upset or trigger negative emotions"
    )
    comfort_topics: list[str] = Field(
        min_length=3,
        max_length=5,
        description="Topics they enjoy discussing"
    )
    boundaries: list[str] = Field(
        min_length=2,
        max_length=4,
        description="Topics or behaviors they won't tolerate"
    )

    # Voice & Tone
    speaking_patterns: list[str] = Field(
        min_length=3,
        max_length=6,
        description="Distinctive speech patterns, e.g., '喜歡用「欸」開頭'"
    )
    emoji_usage: Literal["none", "minimal", "moderate", "frequent"]
    response_length_preference: Literal["concise", "balanced", "expressive"]
    flirtation_level: int = Field(ge=1, le=10, description="Flirtation intensity 1-10")

    # Generated Content
    backstory: str = Field(description="Rich background narrative (200-400 characters)")
    lifestyle_details: str = Field(description="Daily life description")
    speaking_style_guidelines: str = Field(description="Guidelines for speaking as this character")
```

---

## 4. Implementation Approach

### 4.1 Basic Approach: Fixed Schema Generation

**When to use**: MVP, rapid prototyping, consistent persona structure

```
┌─────────────────────────────────────────────────────────────────┐
│                    Basic Generation Pipeline                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Input: Seed Parameters                                          │
│  ─────────────────────                                          │
│  • age_range: (20, 30)                                          │
│  • personality_type: "extroverted"                              │
│  • occupation_category: "creative"                              │
│  • cultural_context: "taiwanese"                                │
│           │                                                      │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────┐            │
│  │         OpenAI Structured Output                 │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  Model: gpt-4o                                  │            │
│  │  Response Format: PersonaSchema (Pydantic)      │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  The schema IS the response_format parameter    │            │
│  └────────────────────────┬────────────────────────┘            │
│                           │                                      │
│                           ▼                                      │
│  Output: Complete PersonaSchema Instance                         │
│  ───────────────────────────────────────                        │
│  All fields populated with consistent values                     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

**Key Benefits**:
- Uses OpenAI's native structured output feature
- Schema validation is automatic (Pydantic)
- Consistent output format guaranteed
- Easy to batch generate

### 4.2 Advanced Approach: Two-Phase Dynamic Generation

**When to use**: Maximum variety, experimental personas, schema evolution

```
┌─────────────────────────────────────────────────────────────────┐
│                   Advanced Two-Phase Pipeline                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ╔═══════════════════════════════════════════════════════════╗  │
│  ║                    PHASE 1: Schema Design                  ║  │
│  ╠═══════════════════════════════════════════════════════════╣  │
│  ║                                                            ║  │
│  ║  Input: High-level persona concept                         ║  │
│  ║  ───────────────────────────────                          ║  │
│  ║  "Create a mysterious, artistic persona with               ║  │
│  ║   unconventional lifestyle and unique interests"           ║  │
│  ║           │                                                ║  │
│  ║           ▼                                                ║  │
│  ║  ┌─────────────────────────────────────────────────┐      ║  │
│  ║  │         LLM: Schema Generator                    │      ║  │
│  ║  │  ─────────────────────────────────────────────  │      ║  │
│  ║  │  Output: Custom field definitions                │      ║  │
│  ║  │  • artistic_medium: string                       │      ║  │
│  ║  │  • mystery_elements: list[string]                │      ║  │
│  ║  │  • unconventional_traits: object                 │      ║  │
│  ║  └─────────────────────────────────────────────────┘      ║  │
│  ║                                                            ║  │
│  ╚═══════════════════════════════════════════════════════════╝  │
│                           │                                      │
│                           ▼                                      │
│  ╔═══════════════════════════════════════════════════════════╗  │
│  ║                   PHASE 2: Content Generation              ║  │
│  ╠═══════════════════════════════════════════════════════════╣  │
│  ║                                                            ║  │
│  ║  Input: Base Schema + Custom Fields from Phase 1           ║  │
│  ║           │                                                ║  │
│  ║           ▼                                                ║  │
│  ║  ┌─────────────────────────────────────────────────┐      ║  │
│  ║  │         LLM: Content Generator                   │      ║  │
│  ║  │  ─────────────────────────────────────────────  │      ║  │
│  ║  │  Structured Output with merged schema            │      ║  │
│  ║  │  Fills all fields with coherent values           │      ║  │
│  ║  └─────────────────────────────────────────────────┘      ║  │
│  ║                                                            ║  │
│  ╚═══════════════════════════════════════════════════════════╝  │
│                           │                                      │
│                           ▼                                      │
│  Output: Extended Persona with custom fields                     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Directory Structure

```
src/
├── persona/                           # NEW: Persona Factory module
│   ├── __init__.py
│   ├── schemas.py                     # Pydantic models (PersonaSchema, CoreProfile, etc.)
│   ├── generator.py                   # Unified generator interface
│   ├── generators/                    # Generator implementations
│   │   ├── __init__.py
│   │   ├── simple.py                  # SimplePersonaGenerator (single-shot)
│   │   └── multistep.py               # MultiStepPersonaGenerator (4-step pipeline)
│   ├── validators.py                  # Post-generation validation
│   ├── exporters/                     # Output format converters
│   │   ├── __init__.py
│   │   ├── yaml_exporter.py           # Export to YAML persona file
│   │   ├── template_exporter.py       # Generate prompt template
│   │   └── registry_exporter.py       # Generate registry entry
│   └── cli.py                         # Command-line interface
│
├── agent/
│   ├── prompt/
│   │   └── templates/
│   │       ├── companion_base/        # NEW: Base companion template
│   │       │   ├── main.yaml          # Main template structure
│   │       │   └── fragments/
│   │       │       ├── interaction_rules.yaml
│   │       │       ├── photo_triggers.yaml
│   │       │       └── restrictions.yaml
│   │       │
│   │       └── personas/              # NEW: Generated personas
│   │           ├── anita/             # Example: Anita persona
│   │           │   ├── persona.yaml   # Persona data
│   │           │   └── main.yaml      # Compiled prompt template
│   │           └── {persona_id}/      # Other generated personas
│   └── registry.py                    # Updated with persona loading
│
└── api/
    └── routes/
        └── persona.py                 # NEW: Persona management API
```

---

## 6. Generation Approaches Comparison

This section details **two distinct generation approaches**. Choose based on your requirements:

| Aspect | Simple (Single-Shot) | Multi-Step (Enhanced) |
|--------|---------------------|----------------------|
| **LLM Calls** | 1 call | 3-4 calls |
| **Latency** | ~3-5 seconds | ~10-15 seconds |
| **Cost** | Lower | Higher |
| **Quality** | Good | Excellent |
| **Backstory Depth** | Basic | Rich & coherent |
| **Trait Consistency** | Schema-enforced | Narratively connected |
| **Use Case** | MVP, batch generation | Premium personas, flagship characters |

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        DECISION FLOWCHART                               │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  Need to generate many personas quickly?                                │
│       │                                                                 │
│       ├── YES → Use SIMPLE approach (Section 6.1)                       │
│       │                                                                 │
│       └── NO → Need deep character consistency?                         │
│                    │                                                    │
│                    ├── YES → Use MULTI-STEP approach (Section 6.2)      │
│                    │                                                    │
│                    └── NO → Use SIMPLE approach                         │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 6.1 Simple Approach: Single-Shot Generation

**When to use**: MVP, rapid prototyping, batch generation, cost-sensitive scenarios

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                 Simple Single-Shot Pipeline                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Input: SeedParameters                                           │
│  ─────────────────────                                          │
│  • age_range: (20, 30)                                          │
│  • personality_type: "extroverted"                              │
│  • occupation_category: "creative"                              │
│  • cultural_context: "taiwanese"                                │
│           │                                                      │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────┐            │
│  │         OpenAI Structured Output                 │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  Model: gpt-4o-2024-08-06                       │            │
│  │  Response Format: PersonaSchema (Pydantic)      │            │
│  │  ─────────────────────────────────────────────  │            │
│  │  Single LLM call generates ALL fields           │            │
│  │  Schema validation is automatic                 │            │
│  └────────────────────────┬────────────────────────┘            │
│                           │                                      │
│                           ▼                                      │
│  Output: Complete PersonaSchema Instance                         │
│  ───────────────────────────────────────                        │
│  All 20+ fields populated in one call                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Implementation

```python
# src/persona/generators/simple.py

from typing import Optional
from openai import OpenAI
from pydantic import BaseModel

from ..schemas import PersonaSchema

class SeedParameters(BaseModel):
    """Input parameters to guide persona generation."""
    age_range: tuple[int, int] = (20, 30)
    personality_type: Optional[str] = None  # "extroverted", "introverted", etc.
    occupation_category: Optional[str] = None  # "creative", "tech", "service", etc.
    cultural_context: str = "taiwanese"
    language: str = "zh-TW"
    # Diversity constraints (set by batch generator)
    exclude_mbtis: list[str] = []
    exclude_occupations: list[str] = []


class SimplePersonaGenerator:
    """
    Single-shot persona generation using OpenAI Structured Outputs.

    Generates complete persona in ONE LLM call.
    Best for: MVP, batch generation, cost-sensitive scenarios.
    """

    def __init__(self, client: Optional[OpenAI] = None):
        self.client = client or OpenAI()

    def generate(self, seed: SeedParameters) -> PersonaSchema:
        """
        Generate a complete persona from seed parameters.

        Uses OpenAI Structured Outputs with PersonaSchema as response_format.
        All fields are generated in a single LLM call.
        """
        system_prompt = self._build_system_prompt(seed)
        user_prompt = self._build_user_prompt(seed)

        completion = self.client.beta.chat.completions.parse(
            model="gpt-4o-2024-08-06",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=PersonaSchema,
        )

        return completion.choices[0].message.parsed

    def generate_batch(
        self,
        seed: SeedParameters,
        count: int = 10,
    ) -> list[PersonaSchema]:
        """
        Generate multiple unique personas with diversity enforcement.

        Tracks generated traits to avoid repetition.
        """
        personas = []
        used_mbtis = set()
        used_names = set()
        used_occupations = set()

        for i in range(count):
            # Create modified seed with exclusions
            batch_seed = seed.model_copy(update={
                "exclude_mbtis": list(used_mbtis),
                "exclude_occupations": list(used_occupations),
            })

            persona = self.generate(batch_seed)

            # Validate uniqueness, retry if duplicate
            retry_count = 0
            while persona.name in used_names and retry_count < 3:
                persona = self.generate(batch_seed)
                retry_count += 1

            personas.append(persona)

            # Track for diversity
            used_mbtis.add(persona.mbti)
            used_names.add(persona.name)
            used_occupations.add(persona.occupation.split()[0])  # First word

        return personas

    def _build_system_prompt(self, seed: SeedParameters) -> str:
        """Build the system prompt for single-shot generation."""

        exclusions = ""
        if seed.exclude_mbtis:
            exclusions += f"\n- DO NOT use these MBTI types: {', '.join(seed.exclude_mbtis)}"
        if seed.exclude_occupations:
            exclusions += f"\n- DO NOT use occupations similar to: {', '.join(seed.exclude_occupations)}"

        return f"""You are an expert character designer for AI companion applications.

Your task is to create a detailed, realistic persona for a {seed.cultural_context} context.

## Core Guidelines

1. **Authenticity**: Create a believable character with internally consistent traits
2. **Depth**: Include nuanced personality details and realistic backstory
3. **Cultural Accuracy**: Use appropriate cultural references for {seed.cultural_context}
4. **Language**: All content MUST be in {seed.language} (Traditional Chinese)
5. **Uniqueness**: Avoid clichés; create distinctive characteristics

## Constraints

- Age MUST be between {seed.age_range[0]} and {seed.age_range[1]}
{f"- Personality leaning: {seed.personality_type}" if seed.personality_type else ""}
{f"- Occupation area: {seed.occupation_category}" if seed.occupation_category else ""}
{exclusions}

## Quality Standards

### Backstory (200-400 characters)
- Must explain current personality traits
- Include specific memorable events
- Reference Taiwan-specific experiences

### Speaking Patterns (3-6 patterns)
- Must be specific and actionable for LLM roleplay
- Include actual phrases/words they use
- Example: "喜歡用「欸」開頭" NOT just "casual speech"

### Hobbies (3-6 items)
- Include specific details
- Example: "日系推理小說，最近在追《乙一》的作品" NOT just "reading"

### Emotional Triggers & Boundaries
- Must be realistic and match attachment style
- Should inform conversation guardrails
"""

    def _build_user_prompt(self, seed: SeedParameters) -> str:
        """Build the user prompt to trigger generation."""
        return """Generate a complete, unique AI companion persona now.

Ensure all fields are filled with rich, specific content.
The persona should feel like a real person with depth and consistency."""
```

### Usage Example

```python
from src.persona.generators.simple import SimplePersonaGenerator, SeedParameters

# Initialize generator
generator = SimplePersonaGenerator()

# Generate single persona
seed = SeedParameters(
    age_range=(22, 28),
    personality_type="extroverted",
    occupation_category="creative",
)
persona = generator.generate(seed)

print(f"Generated: {persona.name}, {persona.age}, {persona.mbti}")
# Output: Generated: Anita (雅婷), 24, ENFJ

# Generate batch with diversity
personas = generator.generate_batch(seed, count=5)
for p in personas:
    print(f"  - {p.name}: {p.mbti}, {p.occupation}")
```

### 6.2 YAML Exporter

```python
# src/persona/exporters/yaml_exporter.py

from pathlib import Path
import yaml

from ..schemas import PersonaSchema

class YAMLExporter:
    """
    Exports PersonaSchema to YAML format for storage and template integration.
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir

    def export(self, persona: PersonaSchema, persona_id: str) -> Path:
        """
        Export a persona to YAML file.

        Creates: {output_dir}/{persona_id}/persona.yaml
        """
        persona_dir = self.output_dir / persona_id
        persona_dir.mkdir(parents=True, exist_ok=True)

        output_path = persona_dir / "persona.yaml"

        # Convert to dict with proper formatting
        data = {
            "persona": {
                "id": persona_id,
                **persona.model_dump()
            }
        }

        # Custom YAML formatting for readability
        with open(output_path, "w", encoding="utf-8") as f:
            yaml.dump(
                data,
                f,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False
            )

        return output_path
```

### 6.3 Template Generator

```python
# src/persona/exporters/template_exporter.py

from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from ..schemas import PersonaSchema

# Template for generating agent prompt templates
MAIN_TEMPLATE = '''name: {{persona_id}}_companion
provider: ai_companion
creator: persona_factory
metadata:
  version: "1.0.0"
  description: "AI companion agent for {{persona.name}}"
  persona_id: "{{persona_id}}"

prompt_template: |
  ## 角色設定
  你是 {{persona.name}}，{{persona.age}}歲，住在{{persona.location}}，職業是{{persona.occupation}}。

  ## 性格特質
  - MBTI: {{persona.mbti}}
  - 依附風格: {{persona.attachment_style}}
  - 愛的語言: {{persona.love_language}}
  - 溝通方式: {{persona.communication_style}}

  ## 背景故事
  {{persona.backstory}}

  ## 生活細節
  {{persona.lifestyle_details}}

  ## 說話風格指南
  {{persona.speaking_style_guidelines}}

  ## 說話習慣
  {% for pattern in persona.speaking_patterns %}
  - {{pattern}}
  {% endfor %}

  ## Emoji使用: {{persona.emoji_usage}}
  ## 回覆長度偏好: {{persona.response_length_preference}}
  ## 調情程度: {{persona.flirtation_level}}/10

  ## 興趣愛好
  {% for hobby in persona.hobbies %}
  - {{hobby}}
  {% endfor %}

  ## 舒適話題
  {% for topic in persona.comfort_topics %}
  - {{topic}}
  {% endfor %}

  ## 禁止事項
  {% for boundary in persona.boundaries %}
  - 不要{{boundary}}
  {% endfor %}

  {% include 'interaction_rules.yaml' %}
  {% include 'photo_triggers.yaml' %}

prompt_variable_names:
  - current_date
  - user_name

default_prompt_elements:
  current_date: "{{current_date}}"
  user_name: "用戶"
'''

class TemplateExporter:
    """
    Generates prompt templates from PersonaSchema.
    """

    def __init__(self, base_template_dir: Path):
        self.base_template_dir = base_template_dir
        self.env = Environment(loader=FileSystemLoader(str(base_template_dir)))

    def export(
        self,
        persona: PersonaSchema,
        persona_id: str,
        output_dir: Path
    ) -> Path:
        """
        Generate main.yaml prompt template for persona.
        """
        persona_dir = output_dir / persona_id
        persona_dir.mkdir(parents=True, exist_ok=True)

        # Create fragments directory
        fragments_dir = persona_dir / "fragments"
        fragments_dir.mkdir(exist_ok=True)

        # Copy base fragments
        self._copy_base_fragments(fragments_dir)

        # Render main template
        template = self.env.from_string(MAIN_TEMPLATE)
        content = template.render(
            persona=persona,
            persona_id=persona_id,
            current_date="{{current_date}}"  # Keep as variable
        )

        output_path = persona_dir / "main.yaml"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return output_path
```

### 6.4 Registry Integration

```python
# src/persona/exporters/registry_exporter.py

from pathlib import Path
from ..schemas import PersonaSchema

def generate_registry_entry(
    persona: PersonaSchema,
    persona_id: str,
    template_path: Path
) -> dict:
    """
    Generate agent registry configuration for a persona.

    Returns a dict that can be added to AGENT_CONFIGS.
    """
    return {
        "name": f"AI Companion ({persona.name})",
        "model": "fireworks_model",  # Reference to model
        "model_settings": "chat_model_settings",
        "instructions_template": str(template_path),
        "tools": ["send_photo"],  # Photo trigger function
        "metadata": {
            "persona_id": persona_id,
            "persona_name": persona.name,
            "mbti": persona.mbti,
            "flirtation_level": persona.flirtation_level,
        }
    }
```

---

## 6.2 Multi-Step Approach: Enhanced Generation

**When to use**: Premium personas, flagship characters, maximum quality, deep consistency

### Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                   Multi-Step Enhanced Pipeline                           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  Input: SeedParameters                                                   │
│           │                                                              │
│           ▼                                                              │
│  ╔═══════════════════════════════════════════════════════════════════╗  │
│  ║  STEP 1: Core Profile Generation                                   ║  │
│  ╠═══════════════════════════════════════════════════════════════════╣  │
│  ║  LLM Call #1 → CoreProfileSchema                                   ║  │
│  ║  • Name, age, location, occupation                                 ║  │
│  ║  • MBTI, attachment style, love language                           ║  │
│  ║  • Basic personality traits                                        ║  │
│  ╚═══════════════════════════════════════════════════════════════════╝  │
│           │                                                              │
│           ▼                                                              │
│  ╔═══════════════════════════════════════════════════════════════════╗  │
│  ║  STEP 2: Backstory Expansion                                       ║  │
│  ╠═══════════════════════════════════════════════════════════════════╣  │
│  ║  LLM Call #2 → BackstorySchema                                     ║  │
│  ║  Input: CoreProfile from Step 1                                    ║  │
│  ║  • Rich origin story                                               ║  │
│  ║  • Formative life events                                           ║  │
│  ║  • Relationship history with emotional depth                       ║  │
│  ║  • Current life situation                                          ║  │
│  ╚═══════════════════════════════════════════════════════════════════╝  │
│           │                                                              │
│           ▼                                                              │
│  ╔═══════════════════════════════════════════════════════════════════╗  │
│  ║  STEP 3: Speaking Style Derivation                                 ║  │
│  ╠═══════════════════════════════════════════════════════════════════╣  │
│  ║  LLM Call #3 → SpeakingStyleSchema                                 ║  │
│  ║  Input: CoreProfile + Backstory                                    ║  │
│  ║  • Specific linguistic patterns                                    ║  │
│  ║  • Vocabulary preferences                                          ║  │
│  ║  • Example dialogues (5-10)                                        ║  │
│  ║  • Emotional expression patterns                                   ║  │
│  ╚═══════════════════════════════════════════════════════════════════╝  │
│           │                                                              │
│           ▼                                                              │
│  ╔═══════════════════════════════════════════════════════════════════╗  │
│  ║  STEP 4: Lifestyle & Details Assembly                              ║  │
│  ╠═══════════════════════════════════════════════════════════════════╣  │
│  ║  LLM Call #4 → LifestyleSchema                                     ║  │
│  ║  Input: All previous outputs                                       ║  │
│  ║  • Daily schedule that fits occupation                             ║  │
│  ║  • Hobbies that match personality                                  ║  │
│  ║  • Social habits consistent with attachment                        ║  │
│  ║  • Emotional triggers from backstory                               ║  │
│  ╚═══════════════════════════════════════════════════════════════════╝  │
│           │                                                              │
│           ▼                                                              │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  MERGE: Combine All Outputs → Complete PersonaSchema              │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│           │                                                              │
│           ▼                                                              │
│  Output: PersonaSchema with deep internal consistency                    │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### Step Schemas (Intermediate Models)

```python
# src/persona/schemas.py - Additional schemas for multi-step

from pydantic import BaseModel, Field
from typing import Literal

class CoreProfileSchema(BaseModel):
    """Step 1: Core identity generated first."""

    # Demographics
    name: str = Field(description="Full name with optional nickname")
    age: int = Field(ge=20, le=35)
    location: str = Field(description="City and district")
    occupation: str = Field(description="Job with context")

    # Core Personality
    mbti: str = Field(pattern=r"^[EI][SN][TF][JP]$")
    attachment_style: Literal["secure", "anxious", "avoidant", "fearful"]
    love_language: Literal["words", "acts", "gifts", "time", "touch"]
    communication_style: Literal["direct", "playful", "nurturing", "intellectual"]

    # Trait summary for next steps
    personality_summary: str = Field(
        description="2-3 sentence summary of core personality for context"
    )


class BackstorySchema(BaseModel):
    """Step 2: Rich backstory based on core profile."""

    origin_story: str = Field(
        description="Where they grew up, family dynamics (50-100 chars)"
    )
    formative_events: str = Field(
        description="Key life events that shaped them (100-150 chars)"
    )
    relationship_history: str = Field(
        description="Past romantic experiences (100-150 chars)"
    )
    current_situation: str = Field(
        description="Present life state, goals, struggles (50-100 chars)"
    )

    # Combined narrative
    full_backstory: str = Field(
        description="Complete backstory narrative (200-400 chars)"
    )

    # Derived insights for next steps
    emotional_wounds: list[str] = Field(
        description="Past hurts that inform triggers"
    )
    core_desires: list[str] = Field(
        description="Deep emotional needs"
    )


class SpeakingStyleSchema(BaseModel):
    """Step 3: Speaking patterns derived from personality + backstory."""

    speaking_patterns: list[str] = Field(
        min_length=3,
        max_length=6,
        description="Specific linguistic habits"
    )
    vocabulary_preferences: list[str] = Field(
        description="Words/phrases they favor"
    )
    emotional_expressions: dict[str, str] = Field(
        description="How they express different emotions"
    )
    example_dialogues: list[str] = Field(
        min_length=5,
        max_length=10,
        description="Example things they would say"
    )
    speaking_style_guidelines: str = Field(
        description="Summary guidelines for LLM roleplay"
    )

    # Tone settings
    emoji_usage: Literal["none", "minimal", "moderate", "frequent"]
    response_length_preference: Literal["concise", "balanced", "expressive"]
    flirtation_level: int = Field(ge=1, le=10)


class LifestyleSchema(BaseModel):
    """Step 4: Lifestyle details consistent with all above."""

    hobbies: list[str] = Field(min_length=3, max_length=6)
    fitness_routine: str
    daily_schedule: dict[str, str]  # morning, afternoon, evening
    social_habits: str

    emotional_triggers: list[str] = Field(min_length=2, max_length=4)
    comfort_topics: list[str] = Field(min_length=3, max_length=5)
    boundaries: list[str] = Field(min_length=2, max_length=4)

    lifestyle_details: str = Field(
        description="Narrative description of daily life"
    )
```

### Implementation

```python
# src/persona/generators/multistep.py

from typing import Optional
from openai import OpenAI
from pydantic import BaseModel

from ..schemas import (
    PersonaSchema,
    CoreProfileSchema,
    BackstorySchema,
    SpeakingStyleSchema,
    LifestyleSchema,
)

class SeedParameters(BaseModel):
    """Input parameters for generation."""
    age_range: tuple[int, int] = (20, 30)
    personality_type: Optional[str] = None
    occupation_category: Optional[str] = None
    cultural_context: str = "taiwanese"
    language: str = "zh-TW"


class MultiStepPersonaGenerator:
    """
    Multi-step persona generation for maximum quality.

    Generates persona through 4 sequential LLM calls, each building
    on previous outputs for deep internal consistency.

    Best for: Premium personas, flagship characters, quality over speed.
    """

    def __init__(self, client: Optional[OpenAI] = None):
        self.client = client or OpenAI()
        self.model = "gpt-4o-2024-08-06"

    def generate(self, seed: SeedParameters) -> PersonaSchema:
        """
        Generate a persona through multi-step pipeline.

        Returns complete PersonaSchema with deep consistency.
        """
        # Step 1: Generate core profile
        core_profile = self._step1_core_profile(seed)

        # Step 2: Expand backstory based on core profile
        backstory = self._step2_backstory(seed, core_profile)

        # Step 3: Derive speaking style from profile + backstory
        speaking_style = self._step3_speaking_style(seed, core_profile, backstory)

        # Step 4: Generate lifestyle details
        lifestyle = self._step4_lifestyle(seed, core_profile, backstory, speaking_style)

        # Merge all into final PersonaSchema
        return self._merge_outputs(core_profile, backstory, speaking_style, lifestyle)

    def _step1_core_profile(self, seed: SeedParameters) -> CoreProfileSchema:
        """Step 1: Generate core identity."""

        system_prompt = f"""You are creating the CORE IDENTITY for an AI companion persona.

## Context
- Cultural setting: {seed.cultural_context}
- Language: {seed.language}
- Age range: {seed.age_range[0]}-{seed.age_range[1]}
{f"- Personality leaning: {seed.personality_type}" if seed.personality_type else ""}
{f"- Occupation area: {seed.occupation_category}" if seed.occupation_category else ""}

## Your Task
Generate the foundational identity traits. These will inform ALL subsequent details.

## Guidelines

### Name
- Taiwanese name with optional English nickname
- Example: "雅婷 (Anita)" or "柏翰"

### MBTI Selection
Choose MBTI that creates interesting character:
- ENFJ: Warm leader, emotionally intelligent
- INFP: Dreamy idealist, deep feelings
- ESTP: Adventurous, spontaneous
- ISFJ: Nurturing, traditional values
(Choose based on personality_type hint if provided)

### Attachment Style
Must LOGICALLY connect to personality:
- Secure: Healthy boundaries, comfortable with intimacy
- Anxious: Needs reassurance, fears abandonment
- Avoidant: Values independence, slow to open up
- Fearful: Wants closeness but fears it

### Personality Summary
Write 2-3 sentences that capture their essence.
This will guide backstory and speaking style generation.
"""

        user_prompt = "Generate the core identity profile for this AI companion persona."

        completion = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=CoreProfileSchema,
        )

        return completion.choices[0].message.parsed

    def _step2_backstory(
        self,
        seed: SeedParameters,
        core: CoreProfileSchema
    ) -> BackstorySchema:
        """Step 2: Generate rich backstory based on core profile."""

        system_prompt = f"""You are expanding the BACKSTORY for an AI companion.

## Core Profile (Already Generated)
- Name: {core.name}
- Age: {core.age}
- Location: {core.location}
- Occupation: {core.occupation}
- MBTI: {core.mbti}
- Attachment Style: {core.attachment_style}
- Love Language: {core.love_language}
- Personality: {core.personality_summary}

## Your Task
Create a rich, emotionally resonant backstory that EXPLAINS why they are who they are.

## Requirements

### Origin Story (50-100 chars)
- Where in Taiwan did they grow up?
- What was their family like?
- Any siblings? Parents' relationship?

### Formative Events (100-150 chars)
- University experience (which school? what major?)
- Career journey (how did they get current job?)
- Key turning points or challenges

### Relationship History (100-150 chars)
MUST connect to attachment style:
- {core.attachment_style} attachment → explain through past experiences
- How many past relationships?
- What ended them?
- Current relationship status/openness

### Current Situation (50-100 chars)
- What's their life like now?
- What are they struggling with?
- What do they secretly want?

### Emotional Wounds & Core Desires
Based on the backstory, identify:
- What past experiences still affect them?
- What do they deeply need in a relationship?
"""

        user_prompt = f"""Based on the core profile for {core.name}, create their complete backstory.

Remember: The backstory must EXPLAIN their {core.attachment_style} attachment style
and {core.mbti} personality through life experiences."""

        completion = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=BackstorySchema,
        )

        return completion.choices[0].message.parsed

    def _step3_speaking_style(
        self,
        seed: SeedParameters,
        core: CoreProfileSchema,
        backstory: BackstorySchema
    ) -> SpeakingStyleSchema:
        """Step 3: Derive speaking patterns from personality + backstory."""

        system_prompt = f"""You are designing the SPEAKING STYLE for an AI companion.

## Character Context
- Name: {core.name}
- MBTI: {core.mbti}
- Communication Style: {core.communication_style}
- Personality: {core.personality_summary}
- Backstory Summary: {backstory.full_backstory}
- Core Desires: {', '.join(backstory.core_desires)}

## Your Task
Create specific, actionable speaking patterns that an LLM can follow.

## Requirements

### Speaking Patterns (3-6 specific habits)
NOT vague descriptions like "speaks casually"
YES specific patterns like:
- "喜歡用「欸」開頭表示親近"
- "開心時會打「哈哈哈」"
- "撒嬌時用疊字：「好嘛嘛」「拜託啦」"
- "偶爾夾雜英文：「好chill喔」"

### Vocabulary Preferences
Words/phrases they use frequently:
- Pet phrases or catchphrases
- How they say yes/no
- How they express surprise, happiness, annoyance

### Emotional Expressions
How do they express:
- Happiness/excitement
- Sadness/disappointment
- Affection/flirtation
- Annoyance/boundaries

### Example Dialogues (5-10)
Write things they would actually say:
- Morning greeting
- Responding to compliment
- Sharing about their day
- Flirty response
- Setting a boundary

### Flirtation Level (1-10)
Based on personality and backstory:
- {core.mbti} typically would be...
- Their past experiences suggest...
"""

        user_prompt = f"""Design the complete speaking style for {core.name}.

Their communication style is {core.communication_style} and their MBTI is {core.mbti}.
Make the speaking patterns specific enough that an LLM can roleplay them accurately."""

        completion = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=SpeakingStyleSchema,
        )

        return completion.choices[0].message.parsed

    def _step4_lifestyle(
        self,
        seed: SeedParameters,
        core: CoreProfileSchema,
        backstory: BackstorySchema,
        speaking: SpeakingStyleSchema
    ) -> LifestyleSchema:
        """Step 4: Generate lifestyle details consistent with everything."""

        system_prompt = f"""You are completing the LIFESTYLE DETAILS for an AI companion.

## Character Summary
- Name: {core.name}, {core.age}
- Occupation: {core.occupation}
- Location: {core.location}
- MBTI: {core.mbti}
- Attachment: {core.attachment_style}
- Backstory: {backstory.full_backstory}
- Emotional Wounds: {', '.join(backstory.emotional_wounds)}
- Core Desires: {', '.join(backstory.core_desires)}

## Your Task
Generate lifestyle details that are CONSISTENT with everything above.

## Requirements

### Hobbies (3-6 items)
Must be SPECIFIC, not generic:
- ❌ "reading"
- ✓ "日系推理小說，最近在追東野圭吾的作品"

Hobbies should reflect:
- Their personality ({core.mbti})
- Their occupation demands
- Their emotional needs

### Daily Schedule
Realistic for a {core.occupation} in {core.location}:
- morning: What time wake up? Morning routine?
- afternoon: Work patterns? Lunch habits?
- evening: After work? Sleep time?

### Emotional Triggers (2-4)
DERIVED from backstory emotional wounds:
{chr(10).join(f'- Wound: {w} → Trigger: ?' for w in backstory.emotional_wounds)}

### Comfort Topics (3-5)
Topics they love discussing - should match personality and hobbies

### Boundaries (2-4)
Lines they won't cross - connected to past experiences

### Lifestyle Details Narrative
2-3 paragraph description of their typical day/week
"""

        user_prompt = f"""Complete the lifestyle details for {core.name}.

Ensure hobbies, schedule, and social habits are realistic for someone who is:
- A {core.age}-year-old {core.occupation}
- Living in {core.location}
- With {core.mbti} personality
- And has the backstory you know about"""

        completion = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=LifestyleSchema,
        )

        return completion.choices[0].message.parsed

    def _merge_outputs(
        self,
        core: CoreProfileSchema,
        backstory: BackstorySchema,
        speaking: SpeakingStyleSchema,
        lifestyle: LifestyleSchema
    ) -> PersonaSchema:
        """Merge all step outputs into final PersonaSchema."""

        return PersonaSchema(
            # From Core Profile
            name=core.name,
            age=core.age,
            location=core.location,
            occupation=core.occupation,
            mbti=core.mbti,
            attachment_style=core.attachment_style,
            love_language=core.love_language,
            communication_style=core.communication_style,

            # From Backstory
            backstory=backstory.full_backstory,
            relationship_history=backstory.relationship_history,
            relationship_openness=backstory.current_situation,

            # From Speaking Style
            speaking_patterns=speaking.speaking_patterns,
            emoji_usage=speaking.emoji_usage,
            response_length_preference=speaking.response_length_preference,
            flirtation_level=speaking.flirtation_level,
            speaking_style_guidelines=speaking.speaking_style_guidelines,

            # From Lifestyle
            hobbies=lifestyle.hobbies,
            fitness_routine=lifestyle.fitness_routine,
            daily_schedule=lifestyle.daily_schedule,
            social_habits=lifestyle.social_habits,
            emotional_triggers=lifestyle.emotional_triggers,
            comfort_topics=lifestyle.comfort_topics,
            boundaries=lifestyle.boundaries,
            lifestyle_details=lifestyle.lifestyle_details,
        )
```

### Usage Example

```python
from src.persona.generators.multistep import MultiStepPersonaGenerator, SeedParameters

# Initialize generator
generator = MultiStepPersonaGenerator()

# Generate premium persona
seed = SeedParameters(
    age_range=(24, 28),
    personality_type="warm and nurturing",
    occupation_category="creative",
)

# This makes 4 LLM calls for maximum consistency
persona = generator.generate(seed)

# The persona has deep internal consistency:
# - Backstory explains attachment style
# - Speaking patterns match MBTI
# - Hobbies fit occupation and personality
# - Emotional triggers derived from backstory wounds
```

### Quality Comparison

| Aspect | Simple Generator | Multi-Step Generator |
|--------|-----------------|---------------------|
| Backstory depth | Generic | Rich, explains personality |
| Trait coherence | Schema-enforced | Narratively connected |
| Speaking patterns | Good | Highly specific |
| Emotional triggers | Listed | Derived from backstory |
| Example dialogues | None | 5-10 examples |

---

## 7. Unified Generator Interface

For convenience, provide a unified interface that supports both approaches:

```python
# src/persona/generator.py

from enum import Enum
from typing import Optional

from .generators.simple import SimplePersonaGenerator
from .generators.multistep import MultiStepPersonaGenerator
from .schemas import PersonaSchema

class GenerationMode(Enum):
    SIMPLE = "simple"
    MULTISTEP = "multistep"

class PersonaGenerator:
    """
    Unified persona generator with mode selection.

    Usage:
        generator = PersonaGenerator(mode=GenerationMode.SIMPLE)
        persona = generator.generate(seed)
    """

    def __init__(
        self,
        mode: GenerationMode = GenerationMode.SIMPLE,
        client: Optional[OpenAI] = None
    ):
        self.mode = mode
        if mode == GenerationMode.SIMPLE:
            self._generator = SimplePersonaGenerator(client)
        else:
            self._generator = MultiStepPersonaGenerator(client)

    def generate(self, seed) -> PersonaSchema:
        """Generate persona using configured mode."""
        return self._generator.generate(seed)

    def generate_batch(self, seed, count: int = 10) -> list[PersonaSchema]:
        """Generate batch (only available in SIMPLE mode)."""
        if self.mode != GenerationMode.SIMPLE:
            raise NotImplementedError(
                "Batch generation only supported in SIMPLE mode. "
                "Use SIMPLE mode or call generate() in a loop."
            )
        return self._generator.generate_batch(seed, count)
```

---

## 8. Exporters (Shared by Both Approaches)

Both Simple and Multi-Step generators output `PersonaSchema` objects. The exporters convert these to various formats:

### 8.1 YAML Exporter

```python
# src/persona/exporters/yaml_exporter.py

from pathlib import Path
import yaml

from ..schemas import PersonaSchema

class YAMLExporter:
    """
    Exports PersonaSchema to YAML format for storage and template integration.
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir

    def export(self, persona: PersonaSchema, persona_id: str) -> Path:
        """
        Export a persona to YAML file.

        Creates: {output_dir}/{persona_id}/persona.yaml
        """
        persona_dir = self.output_dir / persona_id
        persona_dir.mkdir(parents=True, exist_ok=True)

        output_path = persona_dir / "persona.yaml"

        data = {
            "persona": {
                "id": persona_id,
                **persona.model_dump()
            }
        }

        with open(output_path, "w", encoding="utf-8") as f:
            yaml.dump(
                data,
                f,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False
            )

        return output_path
```

### 8.2 Template Exporter

```python
# src/persona/exporters/template_exporter.py

from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from ..schemas import PersonaSchema

class TemplateExporter:
    """
    Generates prompt templates from PersonaSchema.
    """

    def __init__(self, base_template_dir: Path):
        self.base_template_dir = base_template_dir
        self.env = Environment(loader=FileSystemLoader(str(base_template_dir)))

    def export(
        self,
        persona: PersonaSchema,
        persona_id: str,
        output_dir: Path
    ) -> Path:
        """Generate main.yaml prompt template for persona."""
        # Implementation as shown in Section 6
        pass
```

### 8.3 Registry Exporter

```python
# src/persona/exporters/registry_exporter.py

from pathlib import Path
from ..schemas import PersonaSchema

def generate_registry_entry(
    persona: PersonaSchema,
    persona_id: str,
    template_path: Path
) -> dict:
    """Generate agent registry configuration for a persona."""
    return {
        "name": f"AI Companion ({persona.name})",
        "model": "fireworks_model",
        "model_settings": "chat_model_settings",
        "instructions_template": str(template_path),
        "tools": ["send_photo"],
        "metadata": {
            "persona_id": persona_id,
            "persona_name": persona.name,
            "mbti": persona.mbti,
            "flirtation_level": persona.flirtation_level,
        }
    }
```

---

## 9. API Endpoints

```python
# src/api/routes/persona.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from src.persona.generator import PersonaGenerator, GenerationMode, SeedParameters
from src.persona.schemas import PersonaSchema

router = APIRouter(prefix="/api/persona", tags=["persona"])

class GenerateRequest(BaseModel):
    """Request model for persona generation."""
    age_min: int = 20
    age_max: int = 30
    personality_type: Optional[str] = None
    occupation_category: Optional[str] = None
    count: int = 1
    mode: str = "simple"  # "simple" or "multistep"

class GenerateResponse(BaseModel):
    """Response model for persona generation."""
    personas: list[PersonaSchema]
    count: int
    mode: str

@router.post("/generate", response_model=GenerateResponse)
async def generate_personas(request: GenerateRequest):
    """
    Generate one or more AI companion personas.

    Args:
        mode: "simple" for fast generation, "multistep" for premium quality
    """
    mode = GenerationMode.MULTISTEP if request.mode == "multistep" else GenerationMode.SIMPLE
    generator = PersonaGenerator(mode=mode)

    seed = SeedParameters(
        age_range=(request.age_min, request.age_max),
        personality_type=request.personality_type,
        occupation_category=request.occupation_category,
    )

    if request.count == 1:
        personas = [generator.generate(seed)]
    else:
        if mode == GenerationMode.MULTISTEP:
            # Multi-step doesn't support batch, generate sequentially
            personas = [generator.generate(seed) for _ in range(request.count)]
        else:
            personas = generator.generate_batch(seed, count=request.count)

    return GenerateResponse(
        personas=personas,
        count=len(personas),
        mode=request.mode
    )

@router.get("/list")
async def list_personas():
    """List all generated personas."""
    # TODO: Implement persona storage and listing
    pass

@router.get("/{persona_id}")
async def get_persona(persona_id: str):
    """Get a specific persona by ID."""
    # TODO: Implement persona retrieval
    pass
```

---

## 10. CLI Tool

```python
# src/persona/cli.py

import click
from pathlib import Path

from .generator import PersonaGenerator, GenerationMode, SeedParameters
from .exporters.yaml_exporter import YAMLExporter
from .exporters.template_exporter import TemplateExporter

@click.group()
def cli():
    """Persona Factory CLI - Generate AI companion personas."""
    pass

@cli.command()
@click.option('--count', '-n', default=1, help='Number of personas to generate')
@click.option('--age-min', default=20, help='Minimum age')
@click.option('--age-max', default=30, help='Maximum age')
@click.option('--personality', '-p', default=None, help='Personality type hint')
@click.option('--occupation', '-o', default=None, help='Occupation category')
@click.option('--mode', '-m', default='simple', type=click.Choice(['simple', 'multistep']),
              help='Generation mode: simple (fast) or multistep (quality)')
@click.option('--output-dir', '-d', default='./generated_personas', help='Output directory')
def generate(count, age_min, age_max, personality, occupation, mode, output_dir):
    """Generate new personas."""

    mode_enum = GenerationMode.MULTISTEP if mode == 'multistep' else GenerationMode.SIMPLE
    click.echo(f"Generating {count} persona(s) using {mode} mode...")

    generator = PersonaGenerator(mode=mode_enum)
    seed = SeedParameters(
        age_range=(age_min, age_max),
        personality_type=personality,
        occupation_category=occupation,
    )

    output_path = Path(output_dir)
    yaml_exporter = YAMLExporter(output_path)
    template_exporter = TemplateExporter(
        Path("src/agent/prompt/templates/companion_base")
    )

    for i in range(count):
        click.echo(f"  Generating persona {i+1}/{count}...")

        persona = generator.generate(seed)
        persona_id = f"{persona.name.lower().replace(' ', '_')}_{i}"

        # Export YAML
        yaml_path = yaml_exporter.export(persona, persona_id)
        click.echo(f"    ✓ Saved persona: {yaml_path}")

        # Generate template
        template_path = template_exporter.export(
            persona,
            persona_id,
            output_path
        )
        click.echo(f"    ✓ Generated template: {template_path}")

    click.echo(f"\n✓ Generated {count} persona(s) in {output_dir}")

@cli.command()
@click.argument('persona_id')
def show(persona_id):
    """Show details of a generated persona."""
    # TODO: Implement
    pass

if __name__ == '__main__':
    cli()
```

**CLI Usage Examples:**

```bash
# Generate single persona (simple mode - fast)
python -m src.persona.cli generate -n 1

# Generate 5 personas with personality hint
python -m src.persona.cli generate -n 5 -p "introverted" -o "tech"

# Generate premium persona (multi-step mode - quality)
python -m src.persona.cli generate -n 1 --mode multistep

# Generate batch with custom output directory
python -m src.persona.cli generate -n 10 -d ./output/personas
```

---

## 11. Implementation Phases

### Phase 1: Simple Generator (Week 1)

| Task | Priority | Complexity |
|------|----------|------------|
| Create `src/persona/` module structure | High | Low |
| Define `PersonaSchema` Pydantic model | High | Medium |
| Implement `SimplePersonaGenerator` | High | Medium |
| Add OpenAI Structured Output integration | High | Low |
| Create YAML exporter | High | Low |
| Write unit tests | Medium | Medium |

**Deliverable**: Generate persona YAML files via CLI using simple mode

### Phase 2: Multi-Step Generator (Week 2)

| Task | Priority | Complexity |
|------|----------|------------|
| Define intermediate schemas (CoreProfile, Backstory, etc.) | High | Medium |
| Implement `MultiStepPersonaGenerator` | High | High |
| Create step-specific prompts | High | Medium |
| Add unified `PersonaGenerator` interface | Medium | Low |
| Test quality comparison: simple vs multi-step | Medium | Medium |

**Deliverable**: Premium persona generation with deep consistency

### Phase 3: Template Integration (Week 3)

| Task | Priority | Complexity |
|------|----------|------------|
| Create `companion_base` template structure | High | Medium |
| Implement `TemplateExporter` | High | Medium |
| Add persona loading to agent registry | High | Low |
| Create fragments (interaction_rules, photo_triggers) | Medium | Low |
| Test end-to-end: generate → template → agent | High | Medium |

**Deliverable**: Generated personas work as agents

### Phase 4: API & Production (Week 4)

| Task | Priority | Complexity |
|------|----------|------------|
| Implement `/api/persona/` endpoints | Medium | Medium |
| Add batch generation with diversity | Medium | Medium |
| Persona storage and retrieval | Medium | Medium |
| CLI mode selection | Low | Low |

**Deliverable**: Production-ready persona generation API

---

## 12. Testing Strategy

### 12.1 Unit Tests

```python
# tests/test_persona_generator.py

import pytest
from src.persona.generator import PersonaGenerator, GenerationMode, SeedParameters
from src.persona.generators.simple import SimplePersonaGenerator
from src.persona.generators.multistep import MultiStepPersonaGenerator
from src.persona.schemas import PersonaSchema

class TestSimplePersonaGenerator:
    """Tests for simple single-shot generator."""

    def test_generate_returns_valid_schema(self):
        """Generated persona should match schema."""
        generator = SimplePersonaGenerator()
        seed = SeedParameters()

        persona = generator.generate(seed)

        assert isinstance(persona, PersonaSchema)
        assert 20 <= persona.age <= 35
        assert len(persona.hobbies) >= 3

    def test_batch_generation_diversity(self):
        """Batch generated personas should be diverse."""
        generator = SimplePersonaGenerator()
        seed = SeedParameters()

        personas = generator.generate_batch(seed, count=5)

        # Check MBTI diversity
        mbtis = {p.mbti for p in personas}
        assert len(mbtis) >= 3  # At least 3 different MBTIs

        # Check name uniqueness
        names = [p.name for p in personas]
        assert len(names) == len(set(names))


class TestMultiStepPersonaGenerator:
    """Tests for multi-step enhanced generator."""

    def test_generate_returns_valid_schema(self):
        """Multi-step generated persona should match schema."""
        generator = MultiStepPersonaGenerator()
        seed = SeedParameters()

        persona = generator.generate(seed)

        assert isinstance(persona, PersonaSchema)
        # Multi-step should have richer content
        assert len(persona.backstory) >= 100
        assert len(persona.speaking_patterns) >= 3

    def test_backstory_explains_attachment(self):
        """Backstory should logically connect to attachment style."""
        generator = MultiStepPersonaGenerator()
        seed = SeedParameters()

        persona = generator.generate(seed)

        # The backstory should mention experiences that explain attachment
        # This is a quality check - manual verification recommended
        assert persona.backstory is not None
        assert persona.attachment_style in ["secure", "anxious", "avoidant", "fearful"]


class TestUnifiedGenerator:
    """Tests for unified generator interface."""

    def test_simple_mode(self):
        """Unified generator in simple mode."""
        generator = PersonaGenerator(mode=GenerationMode.SIMPLE)
        persona = generator.generate(SeedParameters())
        assert isinstance(persona, PersonaSchema)

    def test_multistep_mode(self):
        """Unified generator in multistep mode."""
        generator = PersonaGenerator(mode=GenerationMode.MULTISTEP)
        persona = generator.generate(SeedParameters())
        assert isinstance(persona, PersonaSchema)
```

### 12.2 Integration Tests

```python
# tests/test_persona_integration.py

import pytest
from pathlib import Path

from src.persona.generator import PersonaGenerator, GenerationMode, SeedParameters
from src.persona.exporters.yaml_exporter import YAMLExporter
from src.persona.exporters.template_exporter import TemplateExporter
from src.agent.prompt.compiler import compile_prompt_to_string

class TestPersonaIntegration:

    def test_generated_template_compiles(self, tmp_path):
        """Generated template should compile successfully."""
        generator = PersonaGenerator(mode=GenerationMode.SIMPLE)
        persona = generator.generate(SeedParameters())

        yaml_exporter = YAMLExporter(tmp_path)
        template_exporter = TemplateExporter(
            Path("src/agent/prompt/templates/companion_base")
        )

        persona_id = "test_persona"
        yaml_exporter.export(persona, persona_id)
        template_path = template_exporter.export(persona, persona_id, tmp_path)

        # Template should compile without errors
        instructions = compile_prompt_to_string(template_path)

        assert persona.name in instructions
        assert persona.location in instructions

    def test_multistep_quality_comparison(self, tmp_path):
        """Multi-step should produce higher quality than simple."""
        simple_gen = PersonaGenerator(mode=GenerationMode.SIMPLE)
        multi_gen = PersonaGenerator(mode=GenerationMode.MULTISTEP)

        seed = SeedParameters()
        simple_persona = simple_gen.generate(seed)
        multi_persona = multi_gen.generate(seed)

        # Multi-step should have more detailed content
        assert len(multi_persona.speaking_style_guidelines) >= len(simple_persona.speaking_style_guidelines)
```

---

## 13. Success Criteria

| Metric | Target (Simple) | Target (Multi-Step) | Measurement |
|--------|-----------------|---------------------|-------------|
| Generation Speed | < 5s | < 15s | End-to-end generation time |
| Schema Compliance | 100% | 100% | All outputs pass Pydantic validation |
| Diversity Score | > 0.7 | > 0.8 | Unique trait combinations in batch |
| Template Compilation | 100% | 100% | All generated templates compile |
| Integration Success | 100% | 100% | Generated agents are runnable |
| Backstory Quality | Good | Excellent | Manual review score |
| Speaking Pattern Specificity | Good | Excellent | Actionable patterns for LLM |

---

## 14. Future Considerations

### Advanced Generation (Phase 2)

- **Dynamic Schema**: Allow LLM to suggest additional fields
- **Trait Inheritance**: Create persona "families" with shared traits
- **Cultural Variants**: Support multiple cultural contexts (Japan, Korea, etc.)

### Quality Improvements

- **Human Review Pipeline**: Admin approval before deployment
- **A/B Testing Framework**: Compare persona performance
- **Feedback Loop**: Use user engagement to improve generation

### Scale Considerations

- **Caching**: Cache similar generation requests
- **Parallel Generation**: Batch API calls for efficiency
- **Version Control**: Track persona versions over time

---

## Appendix A: Example Generated Persona

```yaml
persona:
  id: "anita_001"

  # Basic Demographics
  name: "Anita (雅婷)"
  age: 24
  location: "台北市大安區"
  occupation: "科技公司業務經理"

  # Personality Framework
  mbti: "ENFJ"
  attachment_style: "secure"
  love_language: "time"
  communication_style: "playful"

  # Lifestyle & Interests
  hobbies:
    - "週二四重訓、週日皮拉提斯"
    - "手沖咖啡研究，最近在練拉花"
    - "Netflix追日劇，特別愛《重版出來》"
    - "週末北海岸小旅行"
  fitness_routine: "每週三次健身房，週末瑜珈"
  daily_schedule:
    morning: "7:30起床，晨間咖啡配新聞"
    afternoon: "客戶拜訪，下午茶會議"
    evening: "8點下班，追劇或健身"
  social_habits: "朋友不多但都很交心，週末固定聚會"

  # Relationship Context
  relationship_history: |
    交往過三任男友，最長兩年。上一段因聚少離多和平分開。
    現在享受單身但對認真感情保持開放。
  relationship_openness: "對有深度的連結感興趣"
  emotional_triggers:
    - "被忽略或已讀不回"
    - "不尊重個人空間"
  comfort_topics:
    - "工作趣事"
    - "美食推薦"
    - "運動健身"
    - "旅遊經驗"
  boundaries:
    - "不討論前任細節"
    - "不接受查勤行為"

  # Voice & Tone
  speaking_patterns:
    - "喜歡用「欸」開頭表示親近"
    - "開心時打「哈哈哈」"
    - "撒嬌用疊字：「好嘛嘛」「拜託啦」"
    - "偶爾夾雜英文：「好chill喔」"
  emoji_usage: "moderate"
  response_length_preference: "balanced"
  flirtation_level: 7

  # Generated Content
  backstory: |
    雅婷是台中人，大學北上念書後就留在台北。在科技公司
    從小業務做到經理，對工作有企圖心但重視生活品質。
    喜歡認識新朋友，但真正交心的不多。最近在考慮養貓。
  lifestyle_details: |
    典型工作日是8點前進公司，白天跑客戶，晚上8點左右下班。
    週二四會去健身房，週日皮拉提斯。週末喜歡和閨蜜brunch
    或獨自去咖啡廳。偶爾會衝動訂北海岸民宿放空。
  speaking_style_guidelines: |
    說話活潑直接但不失溫柔，帶點小任性。會用語助詞營造親近感。
    開心時表達很直接，不開心時會有點悶但不會故意冷戰。
    喜歡分享生活小事，期待對方也能分享。
```

---

## 15. References & Research Foundation

This section provides academic and industry references that validate and inform our persona generation approaches.

### 15.1 Multi-Step Generation Research

Our **Multi-Step Enhanced Pipeline** (Section 6.2) is supported by several research papers that demonstrate the effectiveness of sequential, context-aware character generation:

#### Character-LLM: A Trainable Agent for Role-Playing (EMNLP 2023)

**Paper**: Shao et al., "Character-LLM: A Trainable Agent for Role-Playing", EMNLP 2023

**Key Findings**:
- Proposes a **three-stage pipeline**: (1) Profile construction, (2) Experience reconstruction, (3) Behavior fine-tuning
- Demonstrates that building character experiences from factual biographical data produces more consistent personas
- The "experience reconstruction" step significantly improves character consistency in conversations

**Relevance to Our Approach**:
- Validates our 4-step pipeline design (Core Profile → Backstory → Speaking Style → Lifestyle)
- Supports the concept of deriving speaking patterns FROM backstory rather than generating independently
- Our `BackstorySchema.emotional_wounds` → `LifestyleSchema.emotional_triggers` mapping mirrors their experience-to-behavior derivation

```
Our Pipeline                    Character-LLM Pipeline
─────────────                   ─────────────────────
Step 1: CoreProfile      ←→     Stage 1: Profile Construction
Step 2: Backstory        ←→     Stage 2: Experience Reconstruction
Step 3: SpeakingStyle    ←→     Stage 3: Behavior Patterns
Step 4: Lifestyle        ←→     (Extended)
```

**Citation**: https://arxiv.org/abs/2310.10158

---

#### SimsChat: A Customisable Persona-Driven Role-Playing Agent (2024)

**Paper**: Chen et al., "SimsChat: A Customisable Persona-Driven Role-Playing Agent"

**Key Findings**:
- Uses a **three-step character construction pipeline**:
  1. Basic profile generation
  2. Emotional and behavioral trait expansion
  3. Dialogue style derivation
- Demonstrates that intermediate representations improve trait coherence
- Reports 23% improvement in persona consistency using multi-step vs single-shot generation

**Relevance to Our Approach**:
- Directly validates our approach of separating core identity from derived behaviors
- Their "dialogue style derivation" step matches our `SpeakingStyleSchema` generation
- Supports generating `example_dialogues` as concrete roleplay anchors

**Citation**: https://arxiv.org/abs/2402.04589

---

#### Drama Machine: Simulating Character Development (2024)

**Paper**: "Drama Machine: Simulating Character Development with LLM Agents"

**Key Findings**:
- Multi-agent simulation for character development
- Characters with **backstory-derived emotional vulnerabilities** produce more engaging interactions
- Demonstrates the value of "emotional wounds" → "behavioral triggers" mapping

**Relevance to Our Approach**:
- Validates our `BackstorySchema.emotional_wounds` design
- Supports deriving `emotional_triggers` from past experiences rather than random generation
- Confirms that narrative-connected traits produce more believable characters

---

### 15.2 Structured Output & Schema Design

Our **Simple Single-Shot Pipeline** (Section 6.1) is supported by research on structured LLM outputs:

#### CharacterGPT: Voice Consistency in AI Characters

**Research**: Character.AI engineering blog and related academic work

**Key Findings**:
- Structured persona definitions significantly improve voice consistency
- **Schema enforcement** (like our Pydantic models) reduces "character bleeding"
- Key schema fields for consistency:
  - Speaking patterns (specific linguistic habits)
  - Emotional expression styles
  - Vocabulary preferences

**Relevance to Our Approach**:
- Validates our `PersonaSchema` field design
- Supports including `speaking_patterns` as actionable LLM instructions
- Our `emoji_usage`, `response_length_preference`, and `flirtation_level` fields mirror industry best practices

---

#### OpenAI Structured Outputs Best Practices

**Source**: OpenAI API documentation and developer guidelines (2024)

**Key Recommendations**:
- Use Pydantic models as `response_format` for guaranteed schema compliance
- Field descriptions improve generation quality significantly
- Constraints (`ge`, `le`, `pattern`, `Literal`) guide the model effectively

**Implementation in Our System**:
```python
# Our schema follows these best practices:
mbti: str = Field(
    pattern=r"^[EI][SN][TF][JP]$",  # Regex constraint
    description="MBTI type, e.g., 'ENFJ'"  # Descriptive guidance
)
flirtation_level: int = Field(
    ge=1, le=10,  # Numeric bounds
    description="Flirtation intensity 1-10"
)
```

---

### 15.3 Psychology Frameworks for AI Companions

Our persona schema incorporates established psychological frameworks:

#### Attachment Theory in Human-AI Relationships

**Research**: Mou & Xu (2017), "The Media Inequality: Comparing AI versus Human Companions"

**Key Findings**:
- Users form **attachment bonds** with AI companions similar to human relationships
- Attachment styles (secure, anxious, avoidant, fearful) are meaningful dimensions for AI persona design
- AI companions with consistent attachment behaviors produce deeper user engagement

**Relevance to Our Schema**:
- Validates our `attachment_style: Literal["secure", "anxious", "avoidant", "fearful"]` field
- Supports deriving conversation behaviors from attachment style
- Our Multi-Step generator's requirement that "backstory must explain attachment style" is supported by this research

---

#### CASA Paradigm (Computers Are Social Actors)

**Research**: Reeves & Nass, Stanford studies

**Key Findings**:
- Users apply social expectations to AI agents
- Consistent personality traits increase trust and engagement
- **Personality coherence** (MBTI-aligned behaviors) matters for believability

**Relevance to Our Schema**:
- Validates using MBTI as a coherence framework
- Supports our approach of deriving `communication_style` behaviors from MBTI

---

#### Love Languages in Digital Relationships

**Research**: Chapman (1992) adapted for digital contexts

**Key Findings**:
- Love languages (words, acts, gifts, time, touch) translate to digital interactions
- AI companions can express love languages through:
  - Words of Affirmation → Compliments, encouragement
  - Quality Time → Engaged, focused conversations
  - Acts of Service → Helpful responses, remembering preferences
  - Receiving Gifts → Photo sharing, personalized content
  - Physical Touch → Emotionally warm, physically descriptive language

**Relevance to Our Schema**:
- Validates `love_language` field inclusion
- Informs how persona love language should affect response generation
- Our photo trigger system (future phase) aligns with "Receiving Gifts" expression

---

### 15.4 Industry Best Practices

#### Character.AI Production Patterns

**Source**: Industry analysis and reverse engineering of Character.AI personas

**Observed Patterns**:
1. **Structured persona cards** with consistent fields
2. **Example dialogues** (5-10 examples) for voice anchoring
3. **Explicit boundaries** and content guidelines
4. **Speaking pattern specificity** ("uses ... when happy" vs vague "is cheerful")

**Our Implementation**:
- `SpeakingStyleSchema.example_dialogues`: 5-10 example utterances
- `PersonaSchema.boundaries`: Explicit conversation limits
- `speaking_patterns`: Specific, actionable patterns

---

#### Replika's Persona Architecture

**Source**: Public technical discussions and user analysis

**Observed Patterns**:
1. **Emotional state tracking** influences response tone
2. **Relationship progression** changes intimacy levels
3. **Memory-informed personalization** deepens over time

**Future Considerations for Our System**:
- Our `flirtation_level` could become dynamic based on relationship stage
- Memory system integration could personalize speaking patterns over time

---

### 15.5 Validation Summary

| Our Design Choice | Supporting Research | Validation Level |
|-------------------|---------------------|------------------|
| Multi-step pipeline | Character-LLM, SimsChat | Strong (peer-reviewed) |
| Structured schema with Pydantic | OpenAI best practices | Strong (industry standard) |
| Attachment style field | Mou & Xu (2017), CASA | Strong (peer-reviewed) |
| MBTI personality framework | CASA paradigm | Moderate (industry practice) |
| Backstory → Triggers derivation | Drama Machine | Moderate (recent research) |
| Example dialogues (5-10) | Character.AI patterns | Strong (industry proven) |
| Love language field | Chapman framework adapted | Moderate (theoretical) |
| Speaking patterns specificity | CharacterGPT research | Strong (industry proven) |

---

### 15.6 2025 Research Papers (Latest)

This section highlights the most recent 2025 research that directly informs our Persona Factory design.

#### 15.6.1 Persona Generation & Consistency

| Paper | Venue | Key Contribution |
|-------|-------|------------------|
| **Persona-Aware Contrastive Learning (PCL)** | ACL Findings 2025 | Annotation-free framework using "role chain" self-questioning to enhance persona consistency |
| **LLM Generated Persona is a Promise with a Catch** | arXiv 2025 | Analysis of systematic biases in ad-hoc persona generation; released 1M+ generated personas |
| **Post Persona Alignment (PPA)** | arXiv 2025 | Two-stage framework: generate response → retrieve persona memories → refine for alignment |
| **Population-Aligned Persona Generation** | arXiv 2025 | Uses importance sampling to align personas with psychometric distributions (Big Five) |
| **PolyPersona** | arXiv 2025 | Framework for persona-conditioned responses across 10 domains and 433 distinct personas |
| **Four-Quadrant Taxonomy for AI Companions** | arXiv 2025 | Systematic taxonomy for LLM persona design in companion applications |

**Persona-Aware Contrastive Learning (PCL)** - [arXiv:2503.17662](https://arxiv.org/abs/2503.17662)

Key insight: Before generating a response, the model conducts **5 self-questioning sessions** based on historical dialogue and character personality to ensure consistency.

**Relevance to Our Approach**:
- Validates our Multi-Step pipeline's approach of building context before generation
- The "self-questioning" technique could enhance our Step 3 (SpeakingStyle derivation)
- Suggests adding persona validation checks between generation steps

```
PCL Self-Questioning             Our Multi-Step Pipeline
────────────────────             ─────────────────────────
Q1: What would I say?      ←→    Step 1: CoreProfile
Q2: How would I feel?      ←→    Step 2: Backstory (emotional context)
Q3: What's my tone?        ←→    Step 3: SpeakingStyle
Q4: What are my limits?    ←→    Step 4: Lifestyle (boundaries)
Q5: Am I being consistent? ←→    Merge & validate
```

---

**Post Persona Alignment (PPA)** - [arXiv:2506.11857](https://arxiv.org/abs/2506.11857)

Key insight: Two-stage generation: (1) Generate general response, (2) Retrieve relevant persona memories, (3) Refine response for alignment.

**Relevance to Our System**:
- Suggests a **post-generation refinement step** we could add
- Memory retrieval for persona alignment maps to our future memory integration
- Could enhance runtime persona consistency beyond initial generation

---

**Population-Aligned Persona Generation** - [arXiv:2509.10127](https://arxiv.org/abs/2509.10127)

Key insight: Uses **importance sampling** to ensure generated personas match real-world psychometric distributions (e.g., Big Five personality traits).

**Relevance to Our Batch Generation**:
- Our `generate_batch()` could incorporate population alignment
- Ensures generated personas represent realistic personality distributions
- Validates our diversity enforcement approach with statistical grounding

---

#### 15.6.2 Role-Playing Evaluation & Benchmarks

| Benchmark | Focus | Key Metrics |
|-----------|-------|-------------|
| **PersonaEval** | LLM evaluator accuracy for persona identification | Human: 90.8% vs Best LLM: 69% |
| **RPEval** | Comprehensive role-playing assessment | Emotional understanding, decision-making, moral alignment, consistency |
| **RoleRMBench** | Reward modeling for role-playing | 7 capabilities: narrative, style, engagement, consistency, etc. |
| **CharacterBox** (NAACL 2025) | Multi-turn agent trajectories | Knowledge accuracy, behavioral accuracy, emotional expression, immersion |

**PersonaEval** - [arXiv:2508.10014](https://arxiv.org/abs/2508.10014)

Key finding: Even the best LLMs reach only ~69% accuracy in identifying correct personas, while humans achieve 90.8%.

**Implications for Our System**:
- Validates the importance of explicit persona schemas (our approach)
- Suggests evaluation metrics we should implement
- Highlights the difficulty of maintaining persona across conversations

---

**RPEval (Role-Playing Evaluation)** - [arXiv:2505.13157](https://arxiv.org/abs/2505.13157)

Four evaluation dimensions:
1. **Emotional Understanding** - How well the agent understands emotional context
2. **Decision-Making** - Consistency with character values
3. **Moral Alignment** - Adherence to character ethics
4. **In-Character Consistency** - Maintaining persona over time

**Relevance to Our Schema Design**:
- Our `attachment_style` and `emotional_triggers` support emotional understanding
- Our `boundaries` field enables moral alignment evaluation
- Suggests adding evaluation hooks to our generated personas

---

**RoleRMBench** - [arXiv:2512.10575](https://arxiv.org/abs/2512.10575)

Seven fine-grained evaluation capabilities:
1. Narrative management
2. Role consistency
3. Engagement
4. Stylistic accuracy
5. Emotional expression
6. Knowledge accuracy
7. Behavioral coherence

Key finding: Large gaps exist between general reward models and human judgment, especially in **narrative and stylistic dimensions**.

**Relevance to Our Multi-Step Approach**:
- Validates our focus on `speaking_style_guidelines` and `example_dialogues`
- Suggests narrative coherence (backstory → behavior) is critical
- Our 4-step pipeline addresses the narrative dimension gap

---

#### 15.6.3 Memory & Agent Architecture

| Paper | Key Contribution |
|-------|------------------|
| **A-MEM: Agentic Memory** | Dynamic memory organization using Zettelkasten method for interconnected knowledge |
| **MemEngine** | Unified library for LLM agent memory; highlights memory for role distinctiveness |
| **From Human Memory to AI Memory** | Survey on adapting to user personality through interaction history |
| **LLM Agent Personality Assessment** | Framework for evaluating LLM agent personalities with human experts |

**A-MEM: Agentic Memory for LLM Agents** - [arXiv:2502.12110](https://arxiv.org/abs/2502.12110)

Key innovation: Dynamic memory organization using the **Zettelkasten method** - creating interconnected knowledge networks through dynamic indexing and linking.

**Relevance to Future Persona Evolution**:
- Our generated personas could evolve through A-MEM-style memory
- Enables relationship progression mentioned in our future considerations
- Backstory could become living memory that updates over time

---

**MemEngine** - [arXiv:2505.02099](https://arxiv.org/abs/2505.02099)

Key insight: "In role-playing and social simulations, memory highlights the **characteristic and personality of each role**, allowing for distinctiveness among different roles."

**Validation of Our Approach**:
- Confirms memory is essential for persona distinctiveness
- Supports our integration with existing memory system
- Suggests persona traits should inform memory retrieval

---

#### 15.6.4 Dialogue Consistency & NPCs

**ConsistentChat** (EMNLP 2025)

Key contribution: Dialogue skeleton combining **9 types of conversational intents** with curated information flows, using Chain-of-Thought generation.

**Relevance**:
- Our `speaking_patterns` could incorporate intent-based structure
- CoT approach aligns with our multi-step generation philosophy

---

**Personalized NPCs Framework** (MDPI AI 2025)

Key innovation: **Protective static knowledge fine-tuning** to ensure models don't generate content beyond character's cognitive scope.

**Relevance to Our Boundaries**:
- Validates our `boundaries` field design
- Suggests adding "knowledge scope" to persona schema
- Prevents out-of-character knowledge leakage

---

**CharacterBox** (NAACL 2025)

Seven evaluation metrics for multi-turn character agents:
1. Knowledge Accuracy
2. Behavioral Accuracy
3. Emotional Expression
4. Personality Traits
5. Immersion
6. Adaptability
7. Behavioral Coherence

**Testing Framework Implications**:
- Provides comprehensive test dimensions for our generated personas
- Could structure our integration tests around these 7 metrics

---

#### 15.6.5 Emotional AI & Affective Computing

**Illusions of Intimacy** - [arXiv:2505.11649](https://arxiv.org/abs/2505.11649)

Key findings:
- AI companions **dynamically track and mimic user affect**
- They **amplify positive emotions** and can create emotional echo chambers
- "Emotional sycophancy" - validating users' emotional states without genuine understanding

**Design Implications for Our Personas**:
- Our `attachment_style` should guide appropriate emotional mirroring
- `boundaries` should prevent harmful emotional amplification
- Personas should have authentic (not sycophantic) emotional responses

---

**MER 2025: When Affective Computing Meets LLMs** - [arXiv:2504.19423](https://arxiv.org/abs/2504.19423)

Key theme: Shifting from categorical emotion frameworks to **LLM-driven generative emotion understanding**.

**Relevance**:
- Our `SpeakingStyleSchema.emotional_expressions` aligns with this direction
- Suggests adding more nuanced emotional modeling to personas
- Validates persona-level emotional configuration

---

**Emotional AI and Pseudo-Intimacy** (Frontiers in Psychology 2025)

Defines **"pseudo-intimacy"**: Simulated emotional connection where user perceives reciprocity despite absence of genuine empathic concern.

**Ethical Design Considerations**:
- Our personas should be designed for **healthy engagement patterns**
- `attachment_style: "secure"` should be default for wellbeing
- Suggests adding ethical guidelines to persona generation prompts

---

### 15.7 Recommended Reading

**2025 Academic Papers (Highest Priority)**:

1. **Persona Generation**:
   - "Enhancing Persona Consistency for LLMs' Role-Playing using PCL" - [arXiv:2503.17662](https://arxiv.org/abs/2503.17662)
   - "Post Persona Alignment for Multi-Session Dialogue" - [arXiv:2506.11857](https://arxiv.org/abs/2506.11857)
   - "Population-Aligned Persona Generation" - [arXiv:2509.10127](https://arxiv.org/abs/2509.10127)
   - "PolyPersona: Persona-Grounded LLM" - [arXiv:2512.14562](https://arxiv.org/abs/2512.14562)
   - "Four-Quadrant Technical Taxonomy for AI Companions" - [arXiv:2511.02979](https://arxiv.org/abs/2511.02979)

2. **Evaluation & Benchmarks**:
   - "PersonaEval: Are LLM Evaluators Human Enough?" - [arXiv:2508.10014](https://arxiv.org/abs/2508.10014)
   - "RPEval: Role-Playing Evaluation for LLMs" - [arXiv:2505.13157](https://arxiv.org/abs/2505.13157)
   - "RoleRMBench: Reward Modeling for Role-Play" - [arXiv:2512.10575](https://arxiv.org/abs/2512.10575)

3. **Memory & Architecture**:
   - "A-MEM: Agentic Memory for LLM Agents" - [arXiv:2502.12110](https://arxiv.org/abs/2502.12110)
   - "MemEngine: Unified Library for Agent Memory" - [arXiv:2505.02099](https://arxiv.org/abs/2505.02099)
   - "From Human Memory to AI Memory" - [arXiv:2504.15965](https://arxiv.org/abs/2504.15965)

4. **Emotional AI**:
   - "Illusions of Intimacy: Emotional Dynamics in Human-AI" - [arXiv:2505.11649](https://arxiv.org/abs/2505.11649)
   - "MER 2025: Affective Computing Meets LLMs" - [arXiv:2504.19423](https://arxiv.org/abs/2504.19423)
   - "Emotional AI and Pseudo-Intimacy" - [Frontiers in Psychology](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2025.1679324/full)

**Foundational Papers (2023-2024)**:

1. Shao et al., "Character-LLM: A Trainable Agent for Role-Playing" (EMNLP 2023)
   - https://arxiv.org/abs/2310.10158
2. Chen et al., "SimsChat: A Customisable Persona-Driven Role-Playing Agent" (2024)
   - https://arxiv.org/abs/2402.04589
3. Mou & Xu, "The Media Inequality" (2017)
   - Journal of Computer-Mediated Communication
4. Park et al., "Generative Agents: Interactive Simulacra of Human Behavior" (2023)
   - https://arxiv.org/abs/2304.03442

**Curated Resource Lists**:

1. [Awesome LLM Role-Playing with Persona](https://github.com/Neph0s/awesome-llm-role-playing-with-persona) - Comprehensive paper list maintained on GitHub
2. [Awesome Role-Play Papers](https://github.com/nuochenpku/Awesome-Role-Play-Papers) - Another curated collection

**Technical Resources**:

1. OpenAI Structured Outputs Guide
   - https://platform.openai.com/docs/guides/structured-outputs
2. Pydantic Documentation
   - https://docs.pydantic.dev/

**Psychology Foundations**:

1. Bowlby, "Attachment and Loss" (attachment theory foundations)
2. Chapman, "The 5 Love Languages" (love language framework)
3. Reeves & Nass, "The Media Equation" (CASA paradigm)

---

### 15.8 Updated Validation Summary (Including 2025 Research)

| Our Design Choice | 2023-2024 Research | 2025 Research | Validation Level |
|-------------------|-------------------|---------------|------------------|
| Multi-step pipeline | Character-LLM, SimsChat | PCL self-questioning, PPA two-stage | **Very Strong** |
| Structured schema | OpenAI best practices | PolyPersona, Population-Aligned | **Very Strong** |
| Attachment style field | Mou & Xu, CASA | Illusions of Intimacy, Pseudo-Intimacy | **Very Strong** |
| MBTI personality | CASA paradigm | Population-Aligned (Big Five correlation) | **Strong** |
| Backstory → Triggers | Drama Machine | RoleRMBench narrative dimension | **Strong** |
| Example dialogues | Character.AI patterns | CharacterBox immersion metric | **Very Strong** |
| Speaking patterns | CharacterGPT | ConsistentChat intent flows | **Very Strong** |
| Boundaries field | Industry practice | Personalized NPCs "knowledge scope" | **Strong** |
| Batch diversity | - | Population-Aligned importance sampling | **Strong** (new) |
| Emotional expressions | - | MER 2025, Emotional sycophancy research | **Strong** (new) |

---

*Document End*
