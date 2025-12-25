"""
Application Lifespan Management

Handles startup and shutdown events for the FastAPI application.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.app.core.logging import logger
from src.app.core.langfuse import initialize_langfuse
from src.db.database import init_db


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    logger.info("Starting application...")
    try:
        # Initialize Langfuse tracing (optional - fails gracefully if not configured)
        logger.info("Initializing Langfuse tracing...")
        langfuse_enabled = initialize_langfuse()
        if langfuse_enabled:
            logger.info("Langfuse tracing enabled")
        else:
            logger.info("Langfuse tracing disabled (credentials not configured)")

        # Initialize the database connection
        init_db()
        logger.info("Database initialization successful")

    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise

    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Application shutting down...")
    logger.info("Cleanup complete")
