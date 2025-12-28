"""
Event Listeners Module for API Client

Handles all event callbacks for the Gradio UI.
Uses httpx to communicate with the API layer instead of direct function calls.
"""

import json
from typing import List
import httpx
from gradio import ChatMessage
from src.app.core.init_settings import settings
from src.app.core.logging import logger


def get_api_base_url() -> str:
    """Get the API base URL from settings."""
    return settings.API_BASE_URL.rstrip("/")


def clear_chat(session_id: str):
    """Clear the chat history."""
    return None


def handle_user_message(user_message: str, history: List[ChatMessage], session_id: str) -> tuple:
    """
    Handles user message input and updates chat history.

    Args:
        user_message: The user's input message
        history: Current chat history
        session_id: Unique session identifier for memory persistence

    Returns:
        Tuple of (empty_string, updated_history)
    """
    updated_history = history + [ChatMessage(role="user", content=user_message)]
    return "", updated_history


async def handle_agent_message(history: List[ChatMessage], session_id: str):
    """
    Handle agent message by calling the streaming API endpoint.

    Args:
        history: Current chat history from Gradio UI
        session_id: Unique session identifier for memory persistence
    """
    if not history:
        return

    # Get the latest user message from history
    last_message = history[-1]
    if hasattr(last_message, 'content'):
        user_input = last_message.content
    else:
        user_input = last_message.get('content', '') if isinstance(last_message, dict) else ""

    if not user_input:
        return

    api_url = f"{get_api_base_url()}/api/agent/chat/stream"
    payload = {
        "user_input": user_input,
        "conversation_id": session_id
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", api_url, json=payload) as response:
                if response.status_code != 200:
                    error_text = await response.aread()
                    raise Exception(f"API error: {response.status_code} - {error_text.decode()}")

                message_started = False

                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:]  # Remove "data: " prefix
                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    event_type = data.get("type")

                    if event_type == "text_delta":
                        if not message_started:
                            history.append(ChatMessage(role="assistant", content=""))
                            message_started = True

                        history[-1] = ChatMessage(
                            role="assistant",
                            content=history[-1].content + data.get("delta", "")
                        )
                        yield history

                    elif event_type == "tool_call":
                        tool_name = data.get("name", "tool")
                        tool_args = data.get("arguments", "")

                        # Format tool arguments
                        if tool_args:
                            try:
                                args_data = json.loads(tool_args) if isinstance(tool_args, str) else tool_args
                                tool_content = f"```json\n{json.dumps(args_data, indent=2, ensure_ascii=False)}\n```"
                            except (json.JSONDecodeError, TypeError):
                                tool_content = f"```\n{str(tool_args)}\n```"
                        else:
                            tool_content = "No arguments"

                        history.append(
                            ChatMessage(
                                role="assistant",
                                content=tool_content,
                                metadata={"title": f"Using tool '{tool_name}'"}
                            )
                        )
                        yield history
                        message_started = False

                    elif event_type == "done":
                        # Don't break - let the stream close naturally
                        pass

                    elif event_type == "error":
                        raise Exception(data.get("message", "Unknown error"))

    except Exception as e:
        logger.error(f"Error calling API: {e}")
        history.append(ChatMessage(
            role="assistant",
            content=f"Sorry, I'm having trouble responding right now. Error: {str(e)}",
            metadata={"title": "Error"}
        ))
        yield history
