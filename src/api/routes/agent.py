import json
from typing import AsyncGenerator
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from openai.types.responses import ResponseTextDeltaEvent

from agents import Runner
from agents.items import ToolCallItem
from src.agent import current_agent
from src.agent.memory import get_or_create_memory_session
from src.api.schemas import AgentRequest, AgentResponse, ToolCall

router = APIRouter(prefix="/agent", tags=["agent"])

MAX_TURNS = 5


@router.post("/chat", response_model=AgentResponse)
async def chat(request: AgentRequest) -> AgentResponse:
    """
    Non-streaming chat endpoint.
    Returns the complete agent response as JSON.
    """
    try:
        memory_session = await get_or_create_memory_session(request.conversation_id)

        result = await Runner.run(
            current_agent,
            input=request.user_input,
            session=memory_session,
            max_turns=MAX_TURNS,
        )

        # Extract tool calls from new_items
        tool_calls = [
            ToolCall(name=item.name, arguments=item.arguments)
            for item in result.new_items
            if isinstance(item, ToolCallItem)
        ]

        return AgentResponse(
            conversation_id=request.conversation_id,
            response=result.final_output,
            tool_calls=tool_calls if tool_calls else None,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: AgentRequest) -> StreamingResponse:
    """
    Streaming chat endpoint.
    Returns Server-Sent Events (SSE) for real-time response streaming.
    """

    async def generate_stream() -> AsyncGenerator[str, None]:
        try:
            memory_session = await get_or_create_memory_session(request.conversation_id)

            result = Runner.run_streamed(
                current_agent,
                input=request.user_input,
                session=memory_session,
                max_turns=MAX_TURNS,
            )

            async for event in result.stream_events():
                if event.type == "raw_response_event" and isinstance(
                    event.data, ResponseTextDeltaEvent
                ):
                    data = {"type": "text_delta", "delta": event.data.delta}
                    yield f"data: {json.dumps(data)}\n\n"
                elif event.type == "run_item_stream_event":
                    if getattr(event, "name", None) == "tool_called":
                        item = event.item
                        data = {
                            "type": "tool_call",
                            "name": item.name,
                            "arguments": json.dumps(item.arguments),
                        }
                        yield f"data: {json.dumps(data)}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            error_data = {"type": "error", "message": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
