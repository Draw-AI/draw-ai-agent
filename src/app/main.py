import os
import uvicorn
import gradio as gr
from fastapi import FastAPI
from src.app.core.init_settings import args
from src.app.core.middlewares import setup_cors, setup_session
from src.app.core.lifespan import app_lifespan
from src.app.core.logging import logger
from src.ui.gradio.agent_demo.app import build_agent_ui

app = FastAPI(lifespan=app_lifespan)
logger.info("FastAPI application started")

# Set Middleware
setup_cors(app)
setup_session(app)

# Gradio app - only agent UI
agent_ui = build_agent_ui()
app = gr.mount_gradio_app(app, agent_ui, path="/agent", root_path="/agent")


@app.get("/")
async def root():
    """Root endpoint that redirects to the agent UI."""
    return {"message": "Agent Core API", "agent_ui": "/agent"}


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
