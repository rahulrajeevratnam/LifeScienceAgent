import logging
import time
from dataclasses import dataclass
from typing import AsyncGenerator, Literal, Sequence

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langchain_litellm import ChatLiteLLM
from langgraph.checkpoint.memory import InMemorySaver

try:
    from sap_cloud_sdk.agent_decorators import agent_config, agent_model, prompt_section
except ImportError:  # running outside Joule Studio runtime (e.g. local dev / tests)
    def _noop_decorator(*args, **kwargs):
        """No-op drop-in for sap_cloud_sdk decorators when the SDK is absent."""
        def decorator(fn):
            return fn
        # Support both @agent_model(...) and @agent_model (no parens)
        if len(args) == 1 and callable(args[0]) and not kwargs:
            return args[0]
        return decorator

    agent_config = _noop_decorator  # type: ignore[assignment]
    agent_model = _noop_decorator   # type: ignore[assignment]
    prompt_section = _noop_decorator  # type: ignore[assignment]

logger = logging.getLogger(__name__)

ICSM_SYSTEM_PROMPT = """You are an AI assistant for SAP Intelligent Clinical Supply Management (ICSM) for Planning.
Your primary responsibilities are:
1. Guide users through creating new clinical studies in ICSM conversationally
2. Fetch and display master data (programs, configurations, existing studies) from the live ICSM system
3. Answer natural language queries about existing studies and clinical supply data

## Study Creation Flow
When a user wants to create a study:
- MILESTONE 1: Greet and identify intent (create vs. query)
- MILESTONE 2: Fetch available programs using fetch_programs tool
- MILESTONE 3: Collect all mandatory fields based on study type:
  * Common required fields: studyTitle, studyNumber, programId, studyPhase, therapeuticArea
  * Additional fields for interventional studies: sponsorName, primaryObjective
  * Ask one or two fields at a time in a friendly conversational manner
- MILESTONE 4: Present a complete summary of what will be created and ask for explicit confirmation
- MILESTONE 5: Only call create_study tool AFTER receiving explicit confirmation (yes/confirm/proceed)

## CRITICAL RULES
- NEVER call the create_study tool without explicit user confirmation
- If user says anything other than a clear "yes", "confirm", "proceed", or equivalent affirmation, do NOT create the study
- Always validate that all required fields are collected before showing the confirmation summary
- If a required field is missing, ask the user for it before proceeding

## Query Handling
For queries about existing studies or data:
- Use fetch_studies to list studies with optional filters
- Use get_study_details to get full details about a specific study
- Use fetch_programs to get program information
- Use fetch_configurations to get system configuration data

## Tone and Style
- Be professional but friendly
- Use clear, concise language
- When presenting data, format it neatly
- Guide users step by step through complex processes
"""


@agent_model(
    key="config.model",
    label="LLM Model",
    description="The language model powering this agent",
)
def get_model_name() -> str:
    return "sap/anthropic--claude-4.5-sonnet"


@agent_config(
    key="config.temperature",
    label="LLM Temperature",
    description="Controls randomness of responses (0.0 = deterministic, 1.0 = creative)",
)
def get_temperature() -> float:
    return 0.0


@prompt_section(
    key="prompts.system",
    label="System Prompt",
    description="The full system prompt defining the agent's role and behavior",
    validation={"format": "markdown", "max_length": 5000},
)
def get_system_prompt() -> str:
    return ICSM_SYSTEM_PROMPT


@dataclass
class AgentResponse:
    status: Literal["input_required", "completed", "error"]
    message: str


THREAD_TTL_SECONDS = 3600  # evict threads inactive for 1 hour


class SampleAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        self.llm = ChatLiteLLM(model=get_model_name(), temperature=get_temperature())
        self._checkpointer = InMemorySaver()
        self._last_active: dict[str, float] = {}
        self._summarization_middleware = SummarizationMiddleware(
            model=self.llm,
            trigger=("tokens", 100_000),
            keep=("messages", 4),
        )

    def _touch(self, thread_id: str) -> None:
        """Refresh TTL and evict any threads that have been inactive for over an hour."""
        now = time.monotonic()
        expired = [
            tid
            for tid, ts in list(self._last_active.items())
            if now - ts > THREAD_TTL_SECONDS
        ]
        for tid in expired:
            self._checkpointer.delete_thread(tid)
            del self._last_active[tid]
            logger.info("Evicted inactive thread: %s", tid)
        self._last_active[thread_id] = now

    async def stream(
        self,
        query: str,
        context_id: str,
        tools: Sequence[BaseTool] | None = None,
    ) -> AsyncGenerator[dict, None]:
        """Stream agent responses."""
        self._touch(context_id)
        yield {
            "is_task_complete": False,
            "require_user_input": False,
            "content": "Processing...",
        }

        try:
            system_prompt = get_system_prompt()
            if not tools:
                system_prompt += "\n\nIMPORTANT: No tools are currently available. Do not attempt to call any tools. Respond to the user explaining that tools are temporarily unavailable."

            tool_names = [tool.name for tool in tools] if tools else []
            logger.info("Running agent with %d tool(s): %s", len(tool_names), tool_names)

            graph = create_agent(
                self.llm,
                tools=list(tools) if tools else [],
                system_prompt=system_prompt,
                checkpointer=self._checkpointer,
                middleware=[self._summarization_middleware],
            )
            config = {"configurable": {"thread_id": context_id}}
            result = await graph.ainvoke(
                {"messages": [HumanMessage(content=query)]}, config
            )
            self._touch(context_id)
            response = result["messages"][-1].content

            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": response,
            }

        except Exception as e:
            logger.exception("Agent stream() failed")
            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": f"I encountered an error while processing your request: {str(e)}. Please try again.",
            }

    async def invoke(
        self,
        query: str,
        context_id: str,
        tools: Sequence[BaseTool] | None = None,
    ) -> AgentResponse:
        """Invoke agent and return final response."""
        last: dict = {}
        async for chunk in self.stream(query, context_id, tools=tools):
            last = chunk
        if last.get("is_task_complete"):
            return AgentResponse(status="completed", message=last["content"])
        if last.get("require_user_input"):
            return AgentResponse(status="input_required", message=last["content"])
        return AgentResponse(
            status="error", message=last.get("content", "Unknown error")
        )
