# Domain-Based Agent Integration Guide

**Date**: 2025-01-01  
**Last Updated**: 2025-01-01  
**Purpose**: Step-by-step guide for integrating new domain-based agents with tools and prompt templates  
**Status**: ✅ Active

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Step-by-Step Integration Procedure](#step-by-step-integration-procedure)
4. [Detailed Implementation Steps](#detailed-implementation-steps)
5. [Prompt Template Integration](#prompt-template-integration)
6. [Testing Checklist](#testing-checklist)
7. [Troubleshooting](#troubleshooting)
8. [Best Practices](#best-practices)

---

## Overview

This guide follows the **Domain-Driven Architecture** pattern documented in `SCALABLE_ARCHITECTURE_DECISION.md`. Each domain is self-contained with:

- **Core business logic** (protocol-agnostic)
- **OpenAI Agent SDK wrappers** (function tools)
- **MCP integration** (MCP tool definitions)
- **Prompt templates** (YAML-based with fragments)

### Architecture Pattern

```
src/domains/{domain_name}/
├── core/                    # Business logic (protocol-agnostic)
│   ├── config.py           # Domain-specific configuration
│   ├── http_client.py      # HTTP client for API requests
│   ├── implementations.py  # Core function implementations
│   └── schemas.py          # Pydantic schemas for parameters
├── openai/                  # OpenAI Agent SDK integration
│   └── tools.py            # @function_tool wrappers
├── mcp/                     # MCP integration
│   └── tools.py            # MCP tool definitions
└── templates/               # Prompt templates
    ├── main.yaml           # Main prompt template
    └── fragments/           # Reusable template fragments
        ├── schema_definitions.yaml
        ├── troubleshooting.yaml
        └── additional_tools_guideline.yaml
```

---

## Prerequisites

Before starting, ensure you have:

1. ✅ YAML definitions for all tools/functions with:
   - Function names
   - API endpoints (URLs)
   - Request/response schemas
   - Parameter descriptions
   - Trigger conditions

2. ✅ Prompt template content including:
   - Bot introduction
   - Customer introduction
   - Schema definitions ($defs)
   - Scenario definitions
   - Tool selection guidelines

3. ✅ API credentials and base URLs:
   - Base URL for the domain API
   - API key environment variable name
   - Authentication method (X-API-Key or Bearer token)

---

## Step-by-Step Integration Procedure

### Phase 1: Core Domain Structure (Business Logic)

1. **Create domain directory structure**
2. **Implement core configuration**
3. **Create HTTP client**
4. **Define Pydantic schemas**
5. **Implement core business logic functions**

### Phase 2: Protocol Integration (OpenAI & MCP)

6. **Create OpenAI Agent SDK wrappers**
7. **Create MCP tool definitions**

### Phase 3: Prompt Template Integration

8. **Create template directory structure**
9. **Create schema definitions fragment**
10. **Create troubleshooting scenarios fragment**
11. **Create additional tools guideline fragment**
12. **Create main prompt template**

### Phase 4: Registration & Testing

13. **Create prompt loading function** (`openai/prompts.py`)
14. **Register agent in agent registry** (`src/agent/registry.py`)
15. **Register MCP server configuration** (if using MCP)
16. **Test end-to-end functionality**

---

## Detailed Implementation Steps

### Step 1: Create Domain Directory Structure

```bash
mkdir -p src/domains/{domain_name}/core
mkdir -p src/domains/{domain_name}/openai
mkdir -p src/domains/{domain_name}/mcp
mkdir -p src/domains/{domain_name}/templates/fragments
```

Create empty `__init__.py` files:
```bash
touch src/domains/{domain_name}/__init__.py
touch src/domains/{domain_name}/core/__init__.py
touch src/domains/{domain_name}/openai/__init__.py
touch src/domains/{domain_name}/mcp/__init__.py
```

**Example**: `checkinn_multi` domain

---

### Step 2: Create Core Configuration (`core/config.py`)

Define domain-specific configuration:

```python
import os

# Domain API Configuration
DOMAIN_BASE_URL = os.getenv(
    "DOMAIN_BASE_URL",
    "https://api.example.com/v1/tools/domain"
)
DOMAIN_API_KEY_ENV = "DOMAIN_API_KEY"

# If using multiple APIs (e.g., Google Places + CheckINN)
GOOGLE_PLACES_BASE_URL = os.getenv(
    "GOOGLE_PLACES_BASE_URL",
    "https://api.google.com/v3/places"
)
GOOGLE_PLACES_API_KEY_ENV = "GOOGLE_PLACES_API_KEY"


def get_domain_url(endpoint: str) -> str:
    """Build full domain API URL from base URL and endpoint."""
    endpoint = endpoint.lstrip('/')
    base = DOMAIN_BASE_URL.rstrip('/')
    return f"{base}/{endpoint}"


def get_google_places_url(endpoint: str) -> str:
    """Build full Google Places API URL (if needed)."""
    endpoint = endpoint.lstrip('/')
    base = GOOGLE_PLACES_BASE_URL.rstrip('/')
    return f"{base}/{endpoint}"
```

**Key Points**:
- Use environment variables for configuration
- Provide sensible defaults
- Support multiple APIs if needed (like Google Places)
- Create URL builder functions for each API

---

### Step 3: Create HTTP Client (`core/http_client.py`)

Implement HTTP client with proper authentication:

```python
"""
Domain HTTP Client

HTTP client specifically for Domain API interactions.
"""

import os
import httpx
from src.domains.shared.http_utils import make_api_request, prepare_query_params
from .config import (
    get_domain_url,
    DOMAIN_API_KEY_ENV,
    get_google_places_url,  # If needed
    GOOGLE_PLACES_API_KEY_ENV,  # If needed
)


async def make_domain_request(
    endpoint: str,
    method: str = "GET",
    params: dict | None = None,
    json_data: dict | None = None,
) -> str:
    """Make HTTP request to Domain API.
    
    Uses X-API-Key authentication.
    
    Args:
        endpoint: API endpoint (e.g., "/hotel/details", "/hotels")
        method: HTTP method (GET, POST, etc.)
        params: Query parameters for GET requests
        json_data: JSON body for POST requests
    
    Returns:
        API response as string
    """
    url = get_domain_url(endpoint)
    
    return await make_api_request(
        url=url,
        method=method,
        params=params,
        json_data=json_data,
        api_key_env_var=DOMAIN_API_KEY_ENV
    )


# If using Bearer token authentication (e.g., Google Places API)
async def make_google_places_request(
    endpoint: str,
    method: str = "POST",
    json_data: dict | None = None,
) -> str:
    """Make HTTP request to Google Places API.
    
    Uses Bearer token authentication instead of X-API-Key.
    """
    url = get_google_places_url(endpoint)
    
    # Build headers
    request_headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    # Add Bearer token from environment
    api_key = os.getenv(GOOGLE_PLACES_API_KEY_ENV)
    if api_key:
        request_headers["Authorization"] = f"Bearer {api_key}"
    else:
        raise ValueError(f"API key not found in environment variable: {GOOGLE_PLACES_API_KEY_ENV}")
    
    # Clean JSON data
    cleaned_json = prepare_query_params(json_data) if json_data else None
    
    # Make the request
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method=method,
            url=url,
            headers=request_headers,
            json=cleaned_json
        )
        response.raise_for_status()
        return response.text
```

**Key Points**:
- Use `make_api_request` from shared utils for X-API-Key auth
- Implement custom Bearer token auth if needed
- Handle both GET (params) and POST (json_data) requests
- Clean parameters using `prepare_query_params`

---

### Step 4: Define Pydantic Schemas (`core/schemas.py`)

Map YAML function definitions to Pydantic models:

```python
"""
Pydantic schemas for Domain tools.

These models define the input parameters for various Domain API tools,
providing validation and documentation for the OpenAI Agent SDK.
"""

from typing import Optional, Literal
from pydantic import BaseModel, Field


# Nested models for complex structures (if needed)
class RoomExtra(BaseModel):
    """Extra items for a room (beds/guests)."""
    code: Literal["guests", "beds"] = Field(...)
    date: str = Field(...)
    quantity: int = Field(...)


# Function parameter schemas
class GetHotelInfoParams(BaseModel):
    """Parameters for getting hotel information."""
    
    hotel_name: str = Field(
        description="Hotel name format defined in $defs/HotelNameConstants."
    )


class SearchHotelParams(BaseModel):
    """Parameters for searching hotels across multiple locations."""
    
    hotel_group_types: Literal["BASIC", "SPA", "CHECKINN"] = Field(
        description="The hotel group type."
    )
    
    adults: int = Field(
        description="The number of adults. Pass 1 if the user not mentioned or not needed."
    )
    
    # ... more fields
    
    # Optional fields with defaults
    highest_price: Optional[int] = Field(
        default=None,
        description="The highest price. Pass null if the user not mentioned or not needed."
    )
```

**Key Points**:
- Use `Literal` types for enums (not `enum=` in Field)
- Provide clear descriptions from YAML definitions
- Mark optional fields with `Optional` and `default=None`
- Use nested models for complex structures
- Follow YAML parameter definitions exactly

**Common Patterns**:
- Required fields: No default value
- Optional fields: `Optional[Type] = Field(default=None, ...)`
- Enums: `Literal["value1", "value2"]`
- Lists: `Optional[list[str]] = Field(default=None, ...)`

---

### Step 5: Implement Core Business Logic (`core/implementations.py`)

Create protocol-agnostic implementation functions:

```python
"""
Domain - Core Implementations

Pure business logic without protocol-specific decorators.
These functions can be called from OpenAI, MCP, REST API, or any other protocol.
"""

from .http_client import make_domain_request, make_google_places_request
from .schemas import (
    GetHotelInfoParams,
    SearchHotelParams,
    # ... all parameter schemas
)


async def get_hotel_info_impl(params: GetHotelInfoParams) -> str:
    """查詢旅館的基本資訊。

    使用時機:
    - 查詢旅館設施
    - 查詢入住退房規定
    - 查詢房型資訊
    
    Args:
        params: Parameters containing hotel_name.
    """
    query_params = params.model_dump()
    return await make_domain_request(
        "/hotel/details",
        method="GET",
        params=query_params
    )


async def search_hotel_impl(params: SearchHotelParams) -> str:
    """搜尋CheckINN旅館資訊和基本資料 - 專用於旅館發現和資訊查詢.
    
    Args:
        params: Parameters for searching hotels across multiple locations.
    """
    query_params = params.model_dump()
    return await make_domain_request(
        "/hotels",
        method="GET",
        params=query_params
    )


# For POST requests with JSON body
async def create_booking_impl(params: CreateBookingParams) -> str:
    """建立新訂單.
    
    Args:
        params: Parameters for creating a new booking.
    """
    body_params = params.model_dump()
    return await make_domain_request(
        "/booking",
        method="POST",
        json_data=body_params
    )


# For external APIs (e.g., Google Places)
async def nearby_search_with_query_impl(params: NearbySearchWithQueryParams) -> str:
    """Search for nearby places using Google Places API.
    
    Args:
        params: Parameters for searching nearby places.
    """
    body_params = params.model_dump()
    return await make_google_places_request(
        "/nearby_search_with_query",
        method="POST",
        json_data=body_params
    )
```

**Key Points**:
- Functions are pure implementations (no decorators)
- Use `params.model_dump()` to convert Pydantic models to dicts
- GET requests use `params`, POST requests use `json_data`
- Include comprehensive docstrings from YAML descriptions
- Use appropriate HTTP client function for each API

---

### Step 6: Create OpenAI Agent SDK Wrappers (`openai/tools.py`)

Wrap core implementations with `@function_tool` decorators:

```python
"""
Domain - OpenAI Agent SDK Tools

OpenAI Agent SDK wrappers that call core business logic implementations.
"""

from agents import function_tool
from ..core.implementations import (
    get_hotel_info_impl,
    search_hotel_impl,
    # ... all implementations
)
from ..core.schemas import (
    GetHotelInfoParams,
    SearchHotelParams,
    # ... all parameter schemas
)


@function_tool
async def get_hotel_info(params: GetHotelInfoParams) -> str:
    """查詢旅館的基本資訊。

    使用時機:
    - 查詢旅館設施
    - 查詢入住退房規定
    - 查詢房型資訊
    
    Args:
        params: Parameters containing hotel_name.
    """
    return await get_hotel_info_impl(params)


@function_tool
async def search_hotel(params: SearchHotelParams) -> str:
    """搜尋CheckINN旅館資訊和基本資料 - 專用於旅館發現和資訊查詢.
    
    Args:
        params: Parameters for searching hotels across multiple locations.
    """
    return await search_hotel_impl(params)


# Export all tools as a list for easy import
domain_tools = [
    get_hotel_info,
    search_hotel,
    # ... all tools
]
```

**Key Points**:
- Use `@function_tool` decorator for each function
- Keep docstrings identical to core implementations
- Simply call the core implementation function
- Export all tools as a list for agent registry

---

### Step 7: Create MCP Tool Definitions (`mcp/tools.py`)

Define MCP tools using `@mcp.tool()` decorators:

```python
"""
Domain - MCP Tools

MCP tool definitions for Domain system.
These wrap the core business logic implementations for MCP protocol.
"""

from fastmcp import FastMCP
from ..core.implementations import (
    get_hotel_info_impl,
    search_hotel_impl,
    # ... all implementations
)
from ..core.schemas import (
    GetHotelInfoParams,
    SearchHotelParams,
    # ... all parameter schemas
)


def register_tools(mcp: FastMCP):
    """Register all Domain tools with the MCP server"""
    
    @mcp.tool()
    async def domain_get_hotel_info(hotel_name: str) -> str:
        """查詢旅館的基本資訊 (Get hotel basic information)
        
        Use cases:
        - Query hotel facilities
        - Check check-in/check-out policies
        - Get room type information
        
        Args:
            hotel_name: Hotel name format defined in $defs/HotelNameConstants
        
        Returns:
            JSON string with hotel details
        """
        params = GetHotelInfoParams(hotel_name=hotel_name)
        return await get_hotel_info_impl(params)
    
    @mcp.tool()
    async def domain_search_hotel(
        hotel_group_types: str,
        adults: int,
        children: int = 0,
        # ... other parameters with defaults
    ) -> str:
        """搜尋CheckINN旅館資訊和基本資料 (Search CheckINN hotels)
        
        Args:
            hotel_group_types: Hotel group type (BASIC, SPA, CHECKINN, ...)
            adults: Number of adults (minimum 1)
            children: Number of children (default: 0)
            # ... other parameters
        
        Returns:
            JSON string with hotel search results
        """
        params = SearchHotelParams(
            hotel_group_types=hotel_group_types,
            adults=adults,
            children=children,
            # ... map all parameters
        )
        return await search_hotel_impl(params)
```

**Key Points**:
- Use `@mcp.tool()` decorator inside `register_tools()` function
- Flatten Pydantic models into individual function parameters
- Provide default values for optional parameters
- Use descriptive names: `domain_{function_name}`
- Include bilingual docstrings (Chinese + English)
- Convert individual parameters to Pydantic models before calling implementations

---

## Prompt Template Integration

### Step 8: Create Template Directory Structure

```
templates/
├── main.yaml              # Main prompt template
└── fragments/            # Reusable fragments
    ├── schema_definitions.yaml
    ├── troubleshooting.yaml
    └── additional_tools_guideline.yaml
```

---

### Step 9: Create Schema Definitions Fragment (`templates/fragments/schema_definitions.yaml`)

Extract schema definitions from YAML prompt:

```yaml
$defs:
  HotelNameConstants:
    type: "object"
    description: "Hotel name format defined in $defs/HotelNameConstants."

  CountryConstants:
    type: "object"
    description: "The country names list to filter the hotels."
    examples:
      - "台灣"
      - "日本"

  HotelFacilitiesConstants:
    type: "object"
    description: |
      The hotel facility names list to filter the hotel room vacancies.
      This parameter should include only facilities or services provided by the hotel...
    enum:
      - "24小時接待入住"
      - "健身房"
      - "溫泉"
      # ... all enum values

  RoomTypeConstants:
    type: "object"
    constants:
      SINGLE_BED: "一小床"
      KING_BED: "一大床"
      # ... all constants

  RoomsStructureConstants:
    type: "object"
    description: "Standard structure for rooms array in booking APIs..."
    structure:
      room_type_name:
        description: "Exact hotel room name..."
        type: "string"
        required: true
      # ... nested structure definitions

  DateInterpretationGuidelines:
    type: "object"
    description: "Clear guidelines for interpreting and handling date ranges..."
    date_field_definitions:
      check_in: "The arrival date when guest arrives at hotel..."
      check_out: "The departure date when guest leaves hotel..."
    interpretation_rules:
      stay_duration_calculation:
        rule: "Number of nights = check_out date - check_in date"
        example: "check_in: 2025-05-01, check_out: 2025-05-05 = 4 nights stay"
```

**Key Points**:
- Copy all `$defs` sections from YAML prompt
- Maintain exact structure and formatting
- Include all enum values, constants, and examples
- Use proper YAML formatting (lists, nested objects)

---

### Step 10: Create Troubleshooting Scenarios Fragment (`templates/fragments/troubleshooting.yaml`)

Extract scenario definitions from YAML prompt:

```yaml
### 1. Customer Service Transfer
- name: "轉接真人客服"
  scenario_type: "simple"
  triggers:
    - "線上客服/轉線上客服"
    - "轉真人/找真人"
  conditions:
    - "Direct transfer request"
  actions:
    - "Acknowledge situation"
    - "Respond with transfer message..."

### 2. Hotel Discovery & Information
### 2a. Location-Based Search
- name: "地區分館查詢"
  scenario_type: "with_tool"
  triggers:
    - "你們在.*有分館嗎"
    - ".*有.*分店嗎"
  required_info_format: "basic"
  required_info:
    location:
      name: "location"
      description: "查詢地區 (縣市、鄉鎮區)"
      info_type: "string"
      is_required: true
  api_sequence:
    - name: "search_hotel"
      order: 1
      description: "使用地區參數查詢該地區是否有CheckINN旅館，不需要入住日期"
  response_rules:
    - "IMPORTANT: Always use search_hotel API for location queries"
    - "Extract location from user query automatically"
    - "If hotels found: List hotel names, addresses, and basic information"
    # ... more rules

### 3. Room Availability & Recommendations
# ... more scenarios
```

**Key Points**:
- Copy all scenario definitions from YAML prompt
- Maintain exact structure (name, triggers, api_sequence, response_rules)
- Keep all response rules and guidelines
- Use proper YAML list formatting

---

### Step 11: Create Additional Tools Guideline Fragment (`templates/fragments/additional_tools_guideline.yaml`)

Extract tool selection guidelines:

```yaml
## Tool Selection & Business Logic Guidelines

### General Principles
- Today's date is {{current_date}}
- Keep responses focused and concise
- For all required API parameters, if not explicitly mentioned by the user, set to null. Never assume or guess.
- Remember user preferences: Don't re-suggest hotels/rooms they've rejected or that were unavailable
- Follow quality control guidelines from self_review_guideline for all tool usage

### Out-of-Scope Query Guidelines
**CRITICAL: Consistent handling for queries outside Domain system capabilities**

#### Recognition Patterns
- Non-hotel/accommodation queries (general travel, transportation, attractions)
- External information source queries (social media, official website announcements...)

#### Unified Response Framework
**Step 1: Acknowledge & Clarify Scope**
- "我是Domain - 專屬客服助理"

# ... rest of guidelines
```

**Key Points**:
- Copy all tool selection guidelines from YAML prompt
- Use `{{current_date}}` template variable for dynamic dates
- Maintain all decision trees and logic flows
- Include all parameter handling guidelines

---

### Step 12: Create Main Prompt Template (`templates/main.yaml`)

Create main template that includes fragments:

```yaml
name: domain_prompt
provider: jtcg
creator: admin
metadata:
  version: "1.0.0"
  description: "Domain booking assistant prompt"
prompt_template: |
  ## Role
  {{bot_intro}}

  ## Represent {{customer_name}}'s Values:
  {{customer_intro}}

  {{scope_of_conversation}}

  {{language_adaptation}}

  {{communication_style}}

  {{personality}}

  {% include 'schema_definitions.yaml' %}

  ## Core Functions & Scenarios
      {% include 'troubleshooting.yaml' %}

  {{faq_guideline}}

  {{context_management_guideline}}

  {% include 'additional_tools_guideline.yaml' %}

  {{self_review_guideline}}

  ## Reply in {{force_language}}

prompt_variable_names:
  - customer_name
  - customer_intro
  - bot_intro
  - scope_of_conversation
  - language_adaptation
  - communication_style
  - personality
  - faq_guideline
  - context_management_guideline
  - self_review_guideline
  - force_language
  - current_date

default_prompt_elements:
  customer_name: "Domain Name"
  bot_intro: "You are a booking assistant for the Domain Group..."
  customer_intro: |-
    - Emphasize the use of smart technology...
    - Highlight the group's role...
  scope_of_conversation: |-
    ## Scope of conversation:
    - Primary focus on topics related to Domain services...
    - Maintain strict role as Domain's customer service assistant...
  language_adaptation: ""
  communication_style: |-
    ## Communication Style:
      - Keep responses concise yet professional...
      - Use emojis abundantly...
  personality: |-
    ## Personality:
      - Project a trustworthy and comfortable presence...
  faq_guideline: ""
  context_management_guideline: ""
  self_review_guideline: |-
    ## Response Quality Control & Completion
    ### Completion Criteria
    - A task is COMPLETE when you have called the appropriate tool(s)...
    # ... rest of guidelines
  force_language: "zh-TW"
  current_date: "2025-01-01"
```

**Key Points**:
- Use Jinja2 template syntax (`{{variable}}` and `{% include %}`)
- Include fragments using `{% include 'filename.yaml' %}`
- Define all prompt variables in `prompt_variable_names`
- Provide sensible defaults in `default_prompt_elements`
- Match structure from existing domains (e.g., `checkinn`)

---

### Step 13: Create Prompt Loading Function (`openai/prompts.py`)

Create a function to load and compile your prompt template:

```python
"""
Domain - OpenAI Prompts

Prompt configurations for Domain OpenAI agents.
"""

from pathlib import Path
from datetime import datetime
from src.agent.prompt.compiler import compile_prompt_to_string

# Get the Domain templates directory
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def get_domain_instructions(
    customer_name: str = "Domain Name",
    force_language: str = "zh-TW",
    **kwargs
) -> str:
    """
    Generate Domain agent instructions.
    
    Args:
        customer_name: Name of the customer/brand
        force_language: Language for responses (default: zh-TW)
        **kwargs: Additional variable overrides
        
    Returns:
        Compiled instruction string
    """
    overrides = {
        "customer_name": customer_name,
        "force_language": force_language,
        "current_date": datetime.now().strftime("%Y-%m-%d"),
        **kwargs
    }
    return compile_prompt_to_string(
        TEMPLATES_DIR / "main.yaml",
        overrides=overrides
    )


# Default Domain instructions
DOMAIN_INSTRUCTIONS = get_domain_instructions()
```

**Key Points**:
- Use `compile_prompt_to_string` from the prompt compiler
- Set `current_date` dynamically using `datetime.now()`
- Provide sensible defaults for customer_name and language
- Export a default constant for easy import in registry
- Allow customization via `**kwargs`

---

### Step 14: Register Agent in Agent Registry (`src/agent/registry.py`)

Add your domain agent configuration to the agent registry:

```python
# 1. Import your domain tools and instructions
from src.domains.{domain_name}.openai.tools import {domain_name}_tools
from src.domains.{domain_name}.openai.prompts import {DOMAIN_NAME}_INSTRUCTIONS

# 2. Add to AGENT_CONFIGS dictionary
AGENT_CONFIGS = {
    # ... existing agents ...
    
    "{domain_name}": {
        "name": "Agent ({Domain Name} - Function Tools)",
        "model": fireworks_model,  # or openai_model
        "model_settings": reasoning_model_settings,  # or chat_model_settings
        "instructions": {DOMAIN_NAME}_INSTRUCTIONS,
        "tools": {domain_name}_tools,
    },
    
    "{domain_name}_mcp": {
        "name": "Agent ({Domain Name} - MCP)",
        "model": fireworks_model,
        "model_settings": reasoning_model_settings,
        "instructions": {DOMAIN_NAME}_INSTRUCTIONS,
        "tools": [],  # No function tools - use MCP instead
        "mcp_servers": ["{domain_name}"],  # MCP server domain name
    }
}
```

**Example (CheckINN Multi-Hotel)**:
```python
from src.domains.checkinn_multi.openai.tools import checkinn_multi_tools
from src.domains.checkinn_multi.openai.prompts import CHECKINN_MULTI_INSTRUCTIONS

AGENT_CONFIGS = {
    # ... existing agents ...
    
    "checkinn_multi": {
        "name": "Agent (CheckINN Multi-Hotel - Function Tools)",
        "model": fireworks_model,
        "model_settings": reasoning_model_settings,
        "instructions": CHECKINN_MULTI_INSTRUCTIONS,
        "tools": checkinn_multi_tools,
    },
    
    "checkinn_multi_mcp": {
        "name": "Agent (CheckINN Multi-Hotel - MCP)",
        "model": fireworks_model,
        "model_settings": reasoning_model_settings,
        "instructions": CHECKINN_MULTI_INSTRUCTIONS,
        "tools": [],
        "mcp_servers": ["checkinn_multi"],
    }
}
```

**Key Points**:
- **Function Tools Version**: Include tools list, use domain instructions
- **MCP Version**: Empty tools list, specify MCP server name
- Use descriptive agent names
- Choose appropriate model and settings for your use case
- MCP servers are auto-discovered by `DomainRegistry` - no manual registration needed

---

### Step 15: Register MCP Server Configuration (Optional - if using MCP)

If you want to use your domain as an MCP server client (connecting to external MCP server), add configuration:

**File**: `src/agent/mcp_registry.py`

```python
def _load_server_configs(self) -> Dict[str, dict]:
    """Load MCP server configurations from environment."""
    configs = {}
    
    # ... existing configs ...
    
    # Your domain MCP server
    domain_url = os.getenv("MCP_{DOMAIN_NAME_UPPER}_URL", "http://localhost:8080/mcp")
    configs["{domain_name}"] = {
        "name": "{Domain Name} MCP Server",
        "url": domain_url,
        "timeout": int(os.getenv("MCP_{DOMAIN_NAME_UPPER}_TIMEOUT", "10")),
        "cache_tools_list": True,
        "max_retry_attempts": 3,
    }
    
    return configs
```

**Example (CheckINN Multi-Hotel)**:
```python
# CheckINN Multi-Hotel domain
checkinn_multi_url = os.getenv("MCP_CHECKINN_MULTI_URL", "http://localhost:8080/mcp")
configs["checkinn_multi"] = {
    "name": "CheckINN Multi-Hotel MCP Server",
    "url": checkinn_multi_url,
    "timeout": int(os.getenv("MCP_CHECKINN_MULTI_TIMEOUT", "10")),
    "cache_tools_list": True,
    "max_retry_attempts": 3,
}
```

**Key Points**:
- This step is **only needed** if you want to connect to an external MCP server
- If your domain is part of the unified MCP server, it's auto-discovered
- Use environment variables for configuration
- Provide sensible defaults

---

### Step 16: Testing Your Integration

After registration, test that your agent can be created:

```python
from src.agent.registry import create_agent, get_available_agents

# Check that your agent is available
available = get_available_agents()
assert "{domain_name}" in available
assert "{domain_name}_mcp" in available  # if you added MCP version

# Test creating the agent
agent = await create_agent("{domain_name}")
assert agent is not None
assert len(agent.tools) > 0  # Should have your tools

# Test MCP version (if configured)
if "{domain_name}_mcp" in available:
    mcp_agent = await create_agent("{domain_name}_mcp")
    assert mcp_agent is not None
```

**Key Points**:
- Verify agent appears in available agents list
- Test agent creation succeeds
- Verify tools are loaded correctly
- Test MCP version if configured

---

## Testing Checklist

### Core Functionality
- [ ] All core implementations import correctly
- [ ] HTTP client handles GET requests correctly
- [ ] HTTP client handles POST requests correctly
- [ ] Authentication works (X-API-Key or Bearer token)
- [ ] Error handling works correctly

### Schema Validation
- [ ] Required parameters are enforced
- [ ] Optional parameters default to None/null correctly
- [ ] Enum/Literal types validate correctly
- [ ] Nested models serialize/deserialize correctly

### OpenAI Integration
- [ ] All tools are exported in `domain_tools` list
- [ ] Tools can be imported by agent registry
- [ ] Function signatures match OpenAI Agent SDK expectations
- [ ] Docstrings are comprehensive and accurate

### MCP Integration
- [ ] `register_tools()` function works correctly
- [ ] All tools are registered with MCP server
- [ ] Parameter mapping (Pydantic → MCP) works correctly
- [ ] Default values are set correctly

### Prompt Templates
- [ ] Template compiles without errors
- [ ] All fragments are included correctly
- [ ] Template variables are substituted correctly
- [ ] Schema definitions are complete
- [ ] Scenarios match tool implementations

### End-to-End Testing
- [ ] Agent can be created with domain tools
- [ ] Tools can be called successfully
- [ ] Responses are formatted correctly
- [ ] Error responses are handled gracefully
- [ ] Agent can be created from registry using agent key
- [ ] MCP agent works correctly (if configured)
- [ ] Prompt instructions are loaded correctly from templates

---

## Troubleshooting

### Common Issues

#### Issue: Import Errors
**Problem**: `ModuleNotFoundError` when importing domain modules

**Solution**:
- Ensure all `__init__.py` files exist
- Check import paths are correct (use absolute imports: `from src.domains.domain.core...`)
- Verify Python path includes project root

#### Issue: Schema Validation Errors
**Problem**: Pydantic validation errors when calling tools

**Solution**:
- Check that all required fields are provided
- Verify enum values match exactly (case-sensitive)
- Ensure Optional fields use `None` not empty strings
- Check nested model structure matches API expectations

#### Issue: HTTP Request Failures
**Problem**: API requests fail with authentication or connection errors

**Solution**:
- Verify environment variables are set correctly
- Check base URL format (no trailing slashes)
- Ensure API key is valid and has correct permissions
- Verify authentication method (X-API-Key vs Bearer token)

#### Issue: Template Compilation Errors
**Problem**: Jinja2 template errors when compiling prompt

**Solution**:
- Check fragment file paths are correct
- Verify YAML syntax is valid (indentation, quotes)
- Ensure all template variables are defined
- Check fragment includes use correct filenames

#### Issue: MCP Tool Registration Fails
**Problem**: MCP tools not appearing in server

**Solution**:
- Verify `register_tools()` function is called
- Check FastMCP instance is passed correctly
- Ensure tool decorators are inside `register_tools()` function
- Verify no naming conflicts with other domains

---

## Best Practices

### Code Organization

1. **Separation of Concerns**
   - Keep core logic protocol-agnostic
   - Isolate HTTP client logic
   - Separate schemas from implementations

2. **Consistency**
   - Follow naming conventions (e.g., `{function}_impl` for core, `{function}` for wrappers)
   - Use consistent error handling patterns
   - Maintain consistent docstring formats

3. **Reusability**
   - Use shared HTTP utilities (`src/domains/shared/http_utils.py`)
   - Reuse common patterns from existing domains
   - Extract common logic into shared modules

### Schema Design

1. **Clear Descriptions**
   - Copy descriptions directly from YAML definitions
   - Include usage examples in descriptions
   - Document parameter constraints clearly

2. **Type Safety**
   - Use `Literal` types for enums (not strings)
   - Mark optional fields explicitly with `Optional`
   - Use nested models for complex structures

3. **Validation**
   - Set appropriate defaults for optional fields
   - Use Pydantic validators for complex rules
   - Ensure schemas match API expectations exactly

### Template Design

1. **Fragmentation**
   - Break large templates into logical fragments
   - Keep fragments focused and reusable
   - Use descriptive fragment filenames

2. **Variables**
   - Define all template variables explicitly
   - Provide sensible defaults
   - Document variable usage

3. **Maintainability**
   - Keep templates DRY (Don't Repeat Yourself)
   - Use includes for shared content
   - Version templates appropriately

### Testing

1. **Unit Tests**
   - Test core implementations independently
   - Test schema validation
   - Test HTTP client error handling

2. **Integration Tests**
   - Test OpenAI wrapper integration
   - Test MCP tool registration
   - Test prompt template compilation

3. **End-to-End Tests**
   - Test complete agent workflows
   - Test error scenarios
   - Test multi-step interactions

---

## Example: Complete Domain Structure

See `src/domains/checkinn_multi/` for a complete reference implementation:

```
checkinn_multi/
├── core/
│   ├── __init__.py
│   ├── config.py                    # Multi-API configuration
│   ├── http_client.py               # HTTP clients (CheckINN + Google Places)
│   ├── implementations.py           # 13 core implementations
│   └── schemas.py                   # 13 Pydantic schemas
├── openai/
│   ├── __init__.py
│   └── tools.py                     # 13 OpenAI wrappers
├── mcp/
│   ├── __init__.py
│   └── tools.py                     # 13 MCP tool definitions
└── templates/
    ├── main.yaml                    # Main prompt template
    └── fragments/
        ├── schema_definitions.yaml  # All $defs sections
        ├── troubleshooting.yaml     # All scenario definitions
        └── additional_tools_guideline.yaml  # Tool selection guidelines
```

---

## Quick Reference Checklist

**Phase 1: Core Domain Structure**
- [ ] Create directory structure
- [ ] Implement `core/config.py`
- [ ] Implement `core/http_client.py`
- [ ] Implement `core/schemas.py` (all functions)
- [ ] Implement `core/implementations.py` (all functions)

**Phase 2: Protocol Integration**
- [ ] Implement `openai/tools.py` (all wrappers)
- [ ] Implement `mcp/tools.py` (all MCP tools)
- [ ] Export tools list (`domain_tools`)

**Phase 3: Prompt Templates**
- [ ] Create `templates/fragments/schema_definitions.yaml`
- [ ] Create `templates/fragments/troubleshooting.yaml`
- [ ] Create `templates/fragments/additional_tools_guideline.yaml`
- [ ] Create `templates/main.yaml`

**Phase 4: Registration & Testing**
- [ ] Create `openai/prompts.py` (prompt loading function)
- [ ] Register agent in `src/agent/registry.py` (function tools version)
- [ ] Register agent in `src/agent/registry.py` (MCP version, if using MCP)
- [ ] Add MCP server config to `src/agent/mcp_registry.py` (if using MCP)
- [ ] Test core implementations
- [ ] Test OpenAI wrappers
- [ ] Test MCP tool registration (if using MCP)
- [ ] Test prompt template compilation
- [ ] Test agent creation from registry
- [ ] Test end-to-end agent functionality

---

## Summary

This guide provides a complete procedure for integrating new domain-based agents following the Domain-Driven Architecture pattern. By following these steps:

1. ✅ **Clear separation** between core logic and protocol integration
2. ✅ **Consistent structure** across all domains
3. ✅ **Reusable patterns** from existing implementations
4. ✅ **Maintainable templates** using fragments
5. ✅ **Comprehensive testing** at each phase

The result is a scalable, maintainable domain that can be easily extended and tested independently.

For questions or issues, refer to existing domain implementations (`checkinn`, `checkinn_multi`) as reference examples.

