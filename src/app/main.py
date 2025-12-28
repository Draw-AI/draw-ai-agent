import os
import uvicorn
import gradio as gr
from fastapi import FastAPI
from src.app.core.init_settings import args
from src.app.core.middlewares import setup_cors, setup_session
from src.app.core.lifespan import app_lifespan
from src.app.core.logging import logger
from src.ui.gradio.agent_demo.app import build_agent_ui
from src.ui.gradio.agent_client.app import build_client_ui
from src.api import router as api_router

app = FastAPI(lifespan=app_lifespan)
logger.info("FastAPI application started")

# Set Middleware
setup_cors(app)
setup_session(app)

# API routes
app.include_router(api_router)

# Gradio apps
# /agent - Direct agent integration (calls agent functions directly)
agent_ui = build_agent_ui()
app = gr.mount_gradio_app(app, agent_ui, path="/agent", root_path="/agent")

# /client - API client integration (communicates via HTTP API)
client_ui = build_client_ui()
app = gr.mount_gradio_app(app, client_ui, path="/client", root_path="/client")


@app.get("/")
async def root():
    """Root endpoint with available UI paths."""
    return {
        "message": "Agent Core API",
        "agent_ui": "/agent",
        "client_ui": "/client",
        "api_docs": "/docs"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        app="src.app.main:app",
        host=args.host,
        port=int(os.getenv("PORT", 8000)),
        reload=args.mode == "dev",
        workers=2,
    )
