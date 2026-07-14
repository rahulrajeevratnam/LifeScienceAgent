# CRITICAL: Initialize telemetry BEFORE importing AI frameworks
try:
    from sap_cloud_sdk.aicore import set_aicore_config
    from sap_cloud_sdk.core.telemetry import auto_instrument
    set_aicore_config()
    auto_instrument()
except ImportError:
    pass  # Running outside SAP AI Core (local dev / tests)

import logging
import os

import click
import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from starlette.middleware.base import BaseHTTPMiddleware

from agent_executor import AgentExecutor
from mcp_tools import set_user_token

try:
    from opentelemetry.instrumentation.starlette import StarletteInstrumentor
    _has_otel = True
except ImportError:
    _has_otel = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))


class JWTContextMiddleware(BaseHTTPMiddleware):
    """Middleware that extracts JWT token from Authorization header and sets it in context."""

    async def dispatch(self, request, call_next):
        auth_header = request.headers.get("authorization", "")
        token = None
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:]

        set_user_token(token)

        try:
            response = await call_next(request)
            return response
        finally:
            set_user_token(None)


@click.command()
@click.option("--host", default=HOST)
@click.option("--port", default=PORT)
def main(host: str, port: int):
    skill = AgentSkill(
        id="icsm-study-agent",
        name="icsm-study-agent",
        description="AI agent for guided clinical study creation and data retrieval in SAP ICSM for Planning",
        tags=["icsm", "study", "agent", "clinical"],
        examples=[
            "Create a new Phase II clinical study for oncology",
            "Show me all studies linked to Program XYZ",
        ],
    )
    agent_card = AgentCard(
        name="ICSM MS Study Agent",
        description="AI agent for guided clinical study creation and data retrieval in SAP ICSM for Planning",
        url=os.environ.get("AGENT_PUBLIC_URL", f"http://{host}:{port}/"),
        version="1.0.0",
        default_input_modes=["text", "text/plain"],
        default_output_modes=["text", "text/plain"],
        capabilities=AgentCapabilities(streaming=True, push_notifications=False),
        skills=[skill],
    )
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=DefaultRequestHandler(
            agent_executor=AgentExecutor(),
            task_store=InMemoryTaskStore(),
        ),
    )
    app = server.build()
    app.add_middleware(JWTContextMiddleware)
    if _has_otel:
        StarletteInstrumentor().instrument_app(app)
    logger.info(f"Starting A2A server at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
