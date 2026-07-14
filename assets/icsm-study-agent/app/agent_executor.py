import logging

from a2a.server.agent_execution import AgentExecutor as A2AAgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import (
    InternalError,
    Part,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import new_agent_text_message, new_task
from a2a.utils.errors import ServerError

from agent import SampleAgent
from icsm_tools import get_icsm_tools
from load_skill_resources import get_load_skill_resource_tool
from mcp_tools import get_mcp_tools, get_user_token

logger = logging.getLogger(__name__)


class AgentExecutor(A2AAgentExecutor):
    def __init__(self):
        self.agent = SampleAgent()
        self.skill_tools = get_load_skill_resource_tool()
        self.icsm_tools = get_icsm_tools()

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        """Execute the agent and stream results back via A2A protocol.

        Loads MCP tools (from Agent Gateway or mocks) plus ICSM-specific tools.
        """
        query = context.get_user_input()
        task = context.current_task
        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        utok = get_user_token()
        logger.info("[MILESTONE 1] Agent received query, loading tools")

        # Load MCP tools (handles both production and local testing modes internally)
        mcp_tools = []
        try:
            mcp_tools = await get_mcp_tools(user_token=utok)
            if not mcp_tools:
                logger.warning("No MCP tools returned from Agent Gateway")
            else:
                logger.info("Loaded %d MCP tool(s) from Agent Gateway", len(mcp_tools))
        except ValueError as e:
            logger.error("Invalid user token: %s", e)
        except Exception as e:
            logger.error("Failed to load MCP tools: %s", e)

        # Combine ICSM tools + MCP tools + skill tools
        all_tools = [*self.icsm_tools, *mcp_tools, *self.skill_tools]
        if all_tools:
            logger.info("Total tools available for agent: %d", len(all_tools))
            logger.info("Tool names: %s", [t.name for t in all_tools])

        updater = TaskUpdater(event_queue, task.id, task.context_id)

        try:
            async for item in self.agent.stream(query, task.context_id, tools=all_tools):
                is_complete = item["is_task_complete"]
                needs_input = item["require_user_input"]
                content = item["content"]

                if needs_input:
                    await updater.update_status(
                        TaskState.input_required,
                        new_agent_text_message(content, task.context_id, task.id),
                        final=True,
                    )
                    break
                elif is_complete:
                    await updater.add_artifact(
                        [Part(root=TextPart(text=content))], name="agent_result"
                    )
                    await updater.complete()
                    break
                else:
                    await updater.update_status(
                        TaskState.working,
                        new_agent_text_message(content, task.context_id, task.id),
                    )
        except Exception as e:
            logger.exception("Agent execution error")
            raise ServerError(error=InternalError()) from e

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise ServerError(error=UnsupportedOperationError())
