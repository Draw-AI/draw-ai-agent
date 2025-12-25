# YAML to OpenAI Agent SDK Migration Guide

## Overview

This guide documents the proven methodology for migrating YAML-defined API tools to OpenAI Agent SDK function tools. This pattern has been successfully used to migrate 10 CheckINN hotel booking tools.

## Architecture

### File Structure
```
src/agent/tools/
├── config.py           # Base URL and API key configuration
├── http_utils.py       # HTTP request utilities
├── schemas.py          # Pydantic models for tool parameters
├── checkinn_single.py  # Tool function implementations
└── __init__.py
```

## Core Principles

### 1. Two-File Update Pattern
**ONLY update these two files for migrations:**
- `schemas.py` - Add Pydantic parameter models
- `checkinn_single.py` - Add tool function implementations

### 2. Preserve $defs Pattern
When YAML schemas reference `$defs` (e.g., `$defs/RoomTypeConstants`, `$defs/HotelSupplyConstants`):
- **DO**: Keep as string references in Pydantic Field descriptions
- **DON'T**: Convert to Python enums or hardcode values

```python
# ✅ CORRECT
room_types: Optional[list[str]] = Field(
    default=None,
    description=(
        "Use constants from $defs/RoomTypeConstants. "
        'Example: ["DOUBLE_KING_BED", "DOUBLE_BED"]'
    )
)

# ❌ WRONG - Don't enumerate values
room_types: Optional[list[str]] = Field(
    default=None,
    description=(
        "SINGLE_BED, QUEEN_BED, KING_BED, DOUBLE_BED..."  # Don't do this
    )
)
```

## Migration Steps

### Step 1: Create Pydantic Schema (schemas.py)

#### Basic Structure
```python
from typing import Optional
from pydantic import BaseModel, Field

class YourToolParams(BaseModel):
    """Brief description of what this tool does."""
    
    # Required fields (no default)
    field_name: str = Field(
        description="Field description from YAML"
    )
    
    # Optional fields (with default=None)
    optional_field: Optional[str] = Field(
        default=None,
        description="Field description. Pass null if not needed."
    )
```

#### Field Type Mapping
| YAML Type | Python Type |
|-----------|-------------|
| `type: string` | `str` |
| `type: integer` | `int` |
| `type: boolean` | `bool` |
| `type: array` | `list[str]` or `list[int]` |
| `type: object` | Nested `BaseModel` |
| `type: [string, 'null']` | `Optional[str]` with `default=None` |

#### Nested Models Example
```python
class RoomExtra(BaseModel):
    """Nested model for room extras."""
    code: str = Field(description="See $defs/RoomsStructureConstants/extras/nested_structure/code")
    date: str = Field(description="See $defs/RoomsStructureConstants/extras/nested_structure/date")
    quantity: int = Field(description="See $defs/RoomsStructureConstants/extras/nested_structure/quantity")

class Room(BaseModel):
    """Room booking details."""
    room_type_name: str = Field(description="See $defs/RoomsStructureConstants/room_type_name")
    extras: Optional[list[RoomExtra]] = Field(
        default=None,
        description="See $defs/RoomsStructureConstants/extras"
    )
```

### Step 2: Create Tool Function (checkinn_single.py)

#### Import the Schema
```python
from .schemas import YourToolParams
```

#### Function Template for GET Requests
```python
@function_tool
async def your_tool_name(params: YourToolParams) -> str:
    """Tool description from YAML.
    
    Additional context about usage rules or limitations.
    
    Args:
        params: Brief description of what parameters do.
    """
    url = get_checkinn_url("/endpoint_path")
    
    # Convert Pydantic model to dict
    # prepare_query_params will auto-remove None/empty values
    query_params = params.model_dump()
    
    return await make_api_request(
        url=url,
        method="GET",
        params=query_params,
        api_key_env_var=CHECKINN_API_KEY_ENV
    )
```

#### Function Template for POST Requests
```python
@function_tool
async def your_tool_name(params: YourToolParams) -> str:
    """Tool description from YAML.
    
    Args:
        params: Brief description of what parameters do.
    """
    url = get_checkinn_url("/endpoint_path")
    
    # Convert Pydantic model to dict for JSON body
    body_params = params.model_dump()
    
    return await make_api_request(
        url=url,
        method="POST",
        json_data=body_params,
        api_key_env_var=CHECKINN_API_KEY_ENV
    )
```

#### Function Template for No Parameters
```python
@function_tool
async def your_tool_name() -> str:
    """Tool description from YAML.
    
    Usage context here.
    """
    url = get_checkinn_url("/endpoint_path")
    
    return await make_api_request(
        url=url,
        method="GET",
        api_key_env_var=CHECKINN_API_KEY_ENV
    )
```

### Step 3: Register Tool
Add the new function to the `tools` list at the bottom of `checkinn_single.py`:

```python
tools = [
    get_hotel_info,
    get_hotel_suitable_room_types,
    # ... existing tools
    your_tool_name,  # Add here
]
```

## HTTP Method Guidelines

### GET Requests
- Use `params=query_params` for URL query parameters
- Suitable for: search, query, retrieve operations

### POST Requests
- Use `json_data=body_params` for request body
- Suitable for: create, update, calculate, action operations

## Automatic Features

### Parameter Cleaning
The `prepare_query_params()` function in `http_utils.py` automatically:
- Removes `None` values
- Removes empty strings (`""`)
- Removes empty lists (`[]`)

This prevents 422 errors from APIs that don't accept empty parameters.

### API Key Handling
- API keys are loaded from environment variables
- Configured in `config.py` via `CHECKINN_API_KEY_ENV`
- Automatically added to request headers

### Base URL Configuration
- Base URLs loaded from `CHECKINN_BASE_URL` environment variable
- Falls back to default if not set
- Managed in `config.py`

## YAML to Python Field Mapping

### Required Fields
```yaml
# YAML
required:
  - field_name
properties:
  field_name:
    type: string
    description: "Field description"
```

```python
# Python
field_name: str = Field(
    description="Field description"
)
```

### Optional Fields
```yaml
# YAML
properties:
  field_name:
    type:
      - string
      - 'null'
    description: "Field description. Pass null if not needed."
```

```python
# Python
field_name: Optional[str] = Field(
    default=None,
    description="Field description. Pass null if not needed."
)
```

### Array Fields
```yaml
# YAML
properties:
  items:
    type: array
    items:
      type: string
    description: "List of items"
```

```python
# Python
items: list[str] = Field(
    description="List of items"
)

# Or optional array
items: Optional[list[str]] = Field(
    default=None,
    description="List of items"
)
```

### Enum Fields
```yaml
# YAML
properties:
  gender:
    type: string
    enum:
      - FEMALE
      - MALE
    description: "Gender. Pass 'FEMALE' if not mentioned."
```

```python
# Python
gender: str = Field(
    description="Gender. Pass 'FEMALE' if not mentioned."
)
# Note: OpenAI Agent SDK handles validation from docstring
```

## Common Patterns

### Date Fields
Always reference DateInterpretationGuidelines:
```python
check_in: str = Field(
    description="Refer to rules in $defs/DateInterpretationGuidelines"
)
```

### Constants References
Preserve $defs patterns:
```python
supply_name: str = Field(
    description="Use constants from $defs/HotelSupplyConstants. The specific supply item to check."
)
```

### Nested Structures
Reference parent structure:
```python
rooms: list[Room] = Field(
    description="Follow structure defined in $defs/RoomsStructureConstants. Each room object represents ONE physical room."
)
```

## Testing Checklist

After migration, verify:
- [ ] No linter errors in both files
- [ ] Function added to `tools` list
- [ ] Correct HTTP method (GET vs POST)
- [ ] Parameters use correct field (params vs json_data)
- [ ] All $defs references preserved as strings
- [ ] Optional fields have `default=None`
- [ ] Required fields have no default
- [ ] Docstring includes usage rules from YAML

## Complete Example

### YAML Source
```yaml
name: check_promotion_code
schema:
  description: Check if the promotion code is valid
  method: GET
  parameters:
    properties:
      promotion_code:
        description: The promotion code to check
        type: string
      check_in:
        description: "Refer to rules in $defs/DateInterpretationGuidelines"
        type: string
      check_out:
        description: "Refer to rules in $defs/DateInterpretationGuidelines"
        type: string
    required:
      - promotion_code
      - check_in
      - check_out
  url: '/api/v1/tools/checkinn/single/hotel/48/promotion_codes'
```

### Step 1: Add to schemas.py
```python
class CheckPromotionCodeParams(BaseModel):
    """Parameters for checking promotion code validity."""
    
    promotion_code: str = Field(
        description="The promotion code to check. (e.g. 'DUNQIAN2025', 'bestseller20250201')"
    )
    
    check_in: str = Field(description="Refer to rules in $defs/DateInterpretationGuidelines")
    check_out: str = Field(description="Refer to rules in $defs/DateInterpretationGuidelines")
```

### Step 2: Add to checkinn_single.py
```python
from .schemas import CheckPromotionCodeParams

@function_tool
async def check_promotion_code(params: CheckPromotionCodeParams) -> str:
    """Check if the promotion code is valid with at least promotion_code, check_in, check_out.
    
    Args:
        params: Parameters for checking promotion code validity.
    """
    url = get_checkinn_url("/promotion_codes")
    
    query_params = params.model_dump()
    
    return await make_api_request(
        url=url,
        method="GET",
        params=query_params,
        api_key_env_var=CHECKINN_API_KEY_ENV
    )

# Add to tools list
tools = [
    # ... existing tools
    check_promotion_code,
]
```

## Tips & Best Practices

1. **Preserve Original Descriptions**: Copy YAML descriptions exactly, especially Chinese text
2. **Keep Usage Rules**: Include usage limitations and rules in function docstrings
3. **One Tool at a Time**: Migrate and test one tool before moving to the next
4. **Check Required vs Optional**: Review YAML `required` array carefully
5. **Nested Models First**: Define nested Pydantic models before parent models
6. **Import Order**: Add new schema imports in alphabetical order

## Troubleshooting

### 422 Unprocessable Entity
**Cause**: Empty string parameters in URL (e.g., `room_types=`)
**Solution**: Already handled by `prepare_query_params()` - check if you're using `params=` correctly

### Missing API Key Error
**Cause**: `CHECKINN_API_KEY` environment variable not set
**Solution**: Set the environment variable or check `config.py` configuration

### Import Errors
**Cause**: Schema not imported in `checkinn_single.py`
**Solution**: Add schema to imports at top of file

### Type Errors
**Cause**: Mismatch between YAML type and Python type
**Solution**: Check type mapping table above

## Reference Implementation

See the following successfully migrated tools as reference:
- `get_hotel_info` - Simple GET with no parameters
- `get_hotel_suitable_room_types` - Complex GET with many optional parameters
- `create_booking` - Complex POST with nested Room models
- `search_booking` - GET with all optional parameters
- `calculate_price` - POST with nested structures

## Summary

This migration pattern provides:
✅ Type safety with Pydantic validation
✅ Automatic schema generation for OpenAI Agent SDK
✅ Clean parameter handling with auto-cleanup
✅ Consistent error handling
✅ Centralized configuration management
✅ Reusable HTTP utilities

Follow these guidelines strictly for consistent, error-free migrations.

