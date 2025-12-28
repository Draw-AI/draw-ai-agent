"""
Gradio UI Client Application

A Gradio interface that communicates with the backend via API endpoints.
Uses httpx for HTTP streaming instead of direct function calls.
"""

import uuid
import gradio as gr
from src.ui.gradio.agent_demo.styles import get_modern_dark_theme
from src.ui.gradio.agent_demo.components import get_header_component, get_chat_interface_header
from .event_listeners import (
    handle_user_message,
    handle_agent_message,
    clear_chat
)


def build_client_ui():
    """
    Builds the client UI that communicates via API.
    Same look and feel as agent_demo but uses HTTP API calls.
    """

    css = get_modern_dark_theme()

    with gr.Blocks(css=css, title="AI Agent Chat (API Client)", theme=gr.themes.Base()) as demo:

        # Session State - Generate unique session ID for each user session
        session_id = gr.State(lambda: str(uuid.uuid4()))

        # Header Component
        gr.HTML(get_header_component())

        # Main Chat Interface
        with gr.Column(elem_classes=["neural-chat"]):
            gr.HTML(get_chat_interface_header())

            chatbot = gr.Chatbot(
                type="messages",
                height=500,
                show_label=False,
                container=True,
                show_copy_button=True,
                layout="bubble",
                elem_classes=["chatbot"],
                value=[]
            )

            with gr.Row():
                msg = gr.Textbox(
                    placeholder="Type your message here...",
                    label="",
                    lines=1,
                    max_lines=3,
                    scale=4,
                    show_label=False,
                    container=False
                )
                with gr.Column(scale=1):
                    submit = gr.Button("Send", variant="primary", size="sm")
                    clear = gr.Button("Clear", variant="secondary", size="sm")

        # Event handlers
        msg.submit(
            handle_user_message,
            [msg, chatbot, session_id],
            [msg, chatbot],
            queue=False
        ).then(
            handle_agent_message,
            [chatbot, session_id],
            chatbot
        )

        submit.click(
            handle_user_message,
            [msg, chatbot, session_id],
            [msg, chatbot],
            queue=False
        ).then(
            handle_agent_message,
            [chatbot, session_id],
            chatbot
        )

        clear.click(
            clear_chat,
            [session_id],
            chatbot,
            queue=False
        )

    return demo
