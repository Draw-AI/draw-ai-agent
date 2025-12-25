from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from src.app.core.init_settings import global_settings


def setup_cors(app):
    """Setup CORS middleware."""
    origins = [
        global_settings.API_BASE_URL,
        "http://localhost",
        "http://localhost:8000",
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def setup_session(app):
    """Setup session middleware."""
    app.add_middleware(
        SessionMiddleware,
        secret_key="your_secret_key",
        max_age=1800  # 30 minutes
    )
