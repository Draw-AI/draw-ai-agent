"""
Langfuse Integration Module

Initializes Langfuse client and OpenInference instrumentation for tracing
OpenAI Agents operations. This module should be imported early in the
application lifecycle to ensure all agent interactions are traced.
"""
import os
import nest_asyncio
from langfuse import get_client
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
from src.app.core.logging import logger

# Apply nest_asyncio to handle nested event loops (required for Gradio + async)
nest_asyncio.apply()

# Global Langfuse client instance
_langfuse_client = None


def initialize_langfuse() -> bool:
    """
    Initialize Langfuse client and OpenInference instrumentation.

    Environment variables required:
    - LANGFUSE_PUBLIC_KEY: Public key from Langfuse project settings
    - LANGFUSE_SECRET_KEY: Secret key from Langfuse project settings
    - LANGFUSE_BASE_URL: Langfuse base URL (default: https://cloud.langfuse.com)

    Returns:
        bool: True if initialization successful, False otherwise
    """
    global _langfuse_client

    try:
        # Check if Langfuse credentials are configured
        public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
        secret_key = os.getenv("LANGFUSE_SECRET_KEY")
        base_url = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")

        if not public_key or not secret_key:
            logger.warning(
                "Langfuse credentials not found. Set LANGFUSE_PUBLIC_KEY and "
                "LANGFUSE_SECRET_KEY environment variables to enable tracing."
            )
            return False

        # Initialize OpenInference instrumentation for OpenAI Agents
        logger.info("Initializing OpenInference OpenAI Agents instrumentation...")
        OpenAIAgentsInstrumentor().instrument()
        logger.info("OpenInference instrumentation initialized")

        # Initialize Langfuse client
        logger.info(f"Initializing Langfuse client (base_url: {base_url})...")
        _langfuse_client = get_client()

        # Verify connection
        if _langfuse_client.auth_check():
            logger.info("Langfuse client authenticated and ready!")
            return True
        else:
            logger.error("Langfuse authentication failed. Please check your credentials.")
            return False

    except Exception as e:
        logger.error(f"Failed to initialize Langfuse: {e}")
        return False


def get_langfuse_client():
    """Get the initialized Langfuse client instance."""
    return _langfuse_client


def is_langfuse_enabled() -> bool:
    """Check if Langfuse is enabled and initialized."""
    if _langfuse_client is None:
        return False
    try:
        return _langfuse_client.auth_check()
    except Exception:
        return False
