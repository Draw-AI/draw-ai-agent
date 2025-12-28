from typing import Optional, List
from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    """Request model for agent chat endpoints."""
    user_input: str = Field(..., description="The user's message input")
    conversation_id: str = Field(..., description="Unique identifier for the conversation session")


class ToolCall(BaseModel):
    """Represents a tool call made by the agent."""
    name: str
    arguments: dict


class AgentResponse(BaseModel):
    """Response model for non-streaming agent chat endpoint."""
    conversation_id: str
    response: str
    tool_calls: Optional[List[ToolCall]] = None
