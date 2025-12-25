# Agent Core

A minimal, production-ready OpenAI Agent SDK template with Gradio UI and persistent conversation memory.

## Features

- **OpenAI Agent SDK** - Built on `openai-agents` for advanced AI agent capabilities
- **Dual Model Support** - Switch between OpenAI and Fireworks AI models
- **Persistent Memory** - SQLite (dev) / PostgreSQL (prod) for conversation history
- **Streaming Responses** - Real-time AI response generation
- **Tool Integration** - Example `fetch_weather` tool included
- **Langfuse Tracing** - Optional observability and debugging
- **Modern Gradio UI** - Dark theme chat interface

## Quick Start

### 1. Clone & Setup

```bash
cd Agent-Core
cp .env.example .env
```

### 2. Configure API Keys

Edit `.env`:

```bash
OPENAI_API_KEY=your_openai_api_key_here
FIREWORKS_API_KEY=your_fireworks_api_key_here  # Optional
AGENT_TYPE=openai  # or fireworks
```

### 3. Install Dependencies

```bash
uv sync
```

### 4. Run the Application

```bash
uv run python -m src.app.main
```

### 5. Open the UI

Visit: **http://127.0.0.1:8000/agent**

## Project Structure

```
Agent-Core/
├── .env.example              # Environment variables template
├── pyproject.toml            # Dependencies and project config
├── README.md
└── src/
    ├── agent/
    │   ├── __init__.py
    │   ├── registry.py       # Agent configurations (openai, fireworks)
    │   ├── memory/
    │   │   ├── __init__.py
    │   │   └── session.py    # CustomMemorySession for DB persistence
    │   ├── models/
    │   │   ├── openai.py     # OpenAI model config
    │   │   ├── fireworks.py  # Fireworks AI model config
    │   │   └── settings.py   # ModelSettings
    │   ├── tools/
    │   │   └── example.py    # fetch_weather tool
    │   └── prompt/
    │       ├── compiler.py   # YAML prompt compiler
    │       ├── example.py    # INSTRUCTIONS constant
    │       └── templates/
    │           └── simple_assistant/
    │               └── main.yaml
    ├── app/
    │   ├── main.py           # FastAPI + Gradio entry point
    │   └── core/
    │       ├── config.py     # Settings (dev/prod)
    │       ├── init_settings.py
    │       ├── langfuse.py   # Optional tracing
    │       ├── lifespan.py   # Startup/shutdown
    │       ├── logging.py
    │       └── middlewares.py
    ├── db/
    │   ├── __init__.py
    │   └── database.py       # SQLAlchemy engine setup
    └── ui/
        └── gradio/
            └── agent_demo/
                ├── app.py           # build_agent_ui()
                ├── styles.py        # CSS theme
                ├── components.py    # HTML components
                └── event_listeners.py  # Chat handlers
```

## Configuration

### Agent Registry

Edit `src/agent/registry.py` to customize agents:

```python
AGENT_CONFIGS = {
    "openai": {
        "name": "Agent (OpenAI)",
        "model": openai_model,
        "model_settings": chat_model_settings,
        "instructions": INSTRUCTIONS,
        "tools": [fetch_weather],
    },
    "fireworks": {
        "name": "Agent (Fireworks AI)",
        "model": fireworks_model,
        "model_settings": reasoning_model_settings,
        "instructions": INSTRUCTIONS,
        "tools": [fetch_weather],
    },
}
```

### Adding Custom Tools

Create tools in `src/agent/tools/`:

```python
from agents import function_tool

@function_tool
async def your_custom_tool(param: str) -> str:
    """Your tool description."""
    return f"Result: {param}"
```

Add to registry:

```python
from .tools.your_tool import your_custom_tool

"tools": [fetch_weather, your_custom_tool],
```

### Customizing Prompts

Edit `src/agent/prompt/templates/simple_assistant/main.yaml`:

```yaml
name: simple_assistant
prompt_template: |
  You are {{assistant_name}}, a helpful assistant.
  {{personality}}
  {{additional_instructions}}

prompt_variable_names:
  - assistant_name
  - personality
  - additional_instructions

default_prompt_elements:
  assistant_name: "Assistant"
  personality: "You are friendly and professional."
  additional_instructions: ""
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `FIREWORKS_API_KEY` | Fireworks AI API key | Optional |
| `AGENT_TYPE` | Agent to use (`openai` or `fireworks`) | `openai` |
| `PORT` | Server port | `8000` |
| `LANGFUSE_PUBLIC_KEY` | Langfuse public key | Optional |
| `LANGFUSE_SECRET_KEY` | Langfuse secret key | Optional |
| `LANGFUSE_BASE_URL` | Langfuse URL | `https://cloud.langfuse.com` |

### Production Database (Optional)

For production with PostgreSQL:

```bash
DATABASE_URL=postgresql://user:pass@host:5432/dbname
# Or individual settings:
DB_ENGINE=postgresql
DB_USERNAME=user
DB_PASS=password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=agent_core
```

## Memory Persistence

Conversations are automatically stored in the database:

- **Development**: SQLite (`dev.db`)
- **Production**: PostgreSQL (via `DATABASE_URL`)

The `CustomMemorySession` class:
- Stores all messages in `agent_memory_messages` table
- Filters out function calls when retrieving context
- Limits context to recent N messages (default: 100)

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | API info |
| `GET /health` | Health check |
| `GET /agent` | Gradio chat UI |

## Development

### Run with Dev Mode

```bash
uv run python -m src.app.main --mode dev
```

### Run with Production Mode

```bash
uv run python -m src.app.main --mode prod
```

## Docker Deployment

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY . .

RUN pip install uv && uv sync

EXPOSE 8000

CMD ["uv", "run", "python", "-m", "src.app.main", "--mode", "prod", "--host", "0.0.0.0"]
```

```bash
docker build -t agent-core .
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key agent-core
```

## License

Apache License 2.0
