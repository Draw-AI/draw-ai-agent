"""
Event Listeners Module

Handles all event callbacks for the Gradio UI.
Simplified version without database-backed memory session.
Compatible with Gradio 6.0+
"""

from typing import List, Dict, Any
import json
from agents import Runner
from openai.types.responses import ResponseTextDeltaEvent
from src.agent import create_agent_sync
from src.app.core.logging import logger

CURRENT_AGENT_KEY = "openai"
current_agent = create_agent_sync(CURRENT_AGENT_KEY)


def clear_chat(session_id: str):
    """Clear the chat history."""
    return []


def handle_user_message(user_message: str, history: List[Dict[str, Any]], session_id: str) -> tuple:
    """
    Handles user message input and updates chat history.

    Args:
        user_message: The user's input message
        history: Current chat history (list of dicts with role/content)
        session_id: Unique session identifier

    Returns:
        Tuple of (empty_string, updated_history)
    """
    if history is None:
        history = []
    # Add user message to UI history (Gradio 6.0 format)
    updated_history = history + [{"role": "user", "content": user_message}]
    return "", updated_history


async def handle_agent_message(history: List[Dict[str, Any]], session_id: str):
    """
    Handle agent message with real AI streaming.

    Args:
        history: Current chat history from Gradio UI
        session_id: Unique session identifier
    """
    if history is None:
        history = []

    # Get the latest user message from history
    if history:
        last_message = history[-1]
        if isinstance(last_message, dict):
            user_input = last_message.get('content', '')
        else:
            user_input = str(last_message)
    else:
        user_input = ""

    try:
        # Run agent with streaming (no persistent memory session)
        result = Runner.run_streamed(
            current_agent,
            input=user_input,
            max_turns=5
        )

        # Flag to track if we've added the initial message
        message_started = False

        async for event in result.stream_events():
            if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                # Add empty assistant message only when we start getting content
                if not message_started:
                    history.append({"role": "assistant", "content": ""})
                    message_started = True

                # Update the content of the current message
                history[-1] = {
                    "role": "assistant",
                    "content": history[-1]["content"] + event.data.delta
                }
                yield history

            elif event.type == "run_item_stream_event":
                if getattr(event, "name", None) == "tool_called" and getattr(event.item, "type", "") == "tool_call_item":
                    raw_item = getattr(event.item, "raw_item", None)
                    tool_name = (
                        getattr(raw_item, "name", None)
                        or getattr(raw_item, "tool_name", None)
                        or "tool"
                    )
                    tool_args = getattr(raw_item, "arguments", None)

                    # Format tool arguments concisely
                    if tool_args:
                        try:
                            # Parse and format JSON
                            args_data = json.loads(tool_args) if isinstance(tool_args, str) else tool_args
                            tool_content = f"**Using tool: {tool_name}**\n```json\n{json.dumps(args_data, indent=2, ensure_ascii=False)}\n```"
                        except (json.JSONDecodeError, TypeError, AttributeError):
                            tool_content = f"**Using tool: {tool_name}**\n```\n{str(tool_args)}\n```"
                    else:
                        tool_content = f"**Using tool: {tool_name}**"

                    history.append({
                        "role": "assistant",
                        "content": tool_content
                    })
                    yield history

                    # Reset flag so next response content gets a new message
                    message_started = False
            else:
                pass

    except Exception as e:
        logger.error(f"Error in agent response: {e}")
        history.append({
            "role": "assistant",
            "content": f"Sorry, I'm having trouble responding right now. Error: {str(e)}"
        })
        yield history
