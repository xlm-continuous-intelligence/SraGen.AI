import logging
import json
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import (
    InternalError,
    InvalidParamsError,
    Part,
    Task,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import (
    new_agent_text_message,
    new_task,
)
from a2a.utils.errors import ServerError

logger = logging.getLogger(__name__)

class GenericAgentExecutor(AgentExecutor):
    def __init__(self, agent_class):
        self.agent_class = agent_class
        self.agent = None

    async def initialize(self):
        self.agent = await self.agent_class.create()  # This must exist in agent class

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        if self._validate_request(context):
            raise ServerError(error=InvalidParamsError())

        query = context.get_user_input()
        task = context.current_task
        if not task:
            if not context.message:
                raise ServerError(error=InvalidParamsError())
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.contextId)

        if not self.agent:
            raise ServerError(error=InternalError())

        try:
            async for item in self.agent.stream(query, task.contextId):
                is_task_complete = item['is_task_complete']
                require_user_input = item['require_user_input']
                # print(item)
                if 'score' in item:
                    # Create JSON structure with the data
                    json_data = {
                        "score": item.get('score', 'no score found'),   
                        "response": item['content'],
                        "question": item.get('question', 'no question found')
                    }
                    
                    # Save to JSON file
                    with open('backend/agent_output.json', 'w') as f:
                        json.dump(json_data, f, indent=2)
                    
                    # Keep original formatted content for display
                    content = f'''
                    Score: {item.get('score', 'no score found')}
                    Needs Followup: {item.get('needs_followup', 'no reasoning found')}
                    Request Evidence: {item.get('request_evidence', 'no feedback found')}
                    Followup Count: {item.get('followup_count', '')}
                    Next Action: {item.get('next_action', '')}
                    Content:{item['content']}
                    Question: {item.get('question', 'no question found')}
                    '''
                else:
                    content = item['content']

                if not is_task_complete and not require_user_input:
                    await updater.update_status(
                        TaskState.working,
                        new_agent_text_message(content, task.contextId, task.id),
                    )
                elif require_user_input:
                    print(f"🔁 User input required: {content}")
                    # Step 1: Add the message as an artifact so the client sees it
                    await updater.add_artifact(
                        [Part(root=TextPart(text=content))],
                        name="input_required_prompt"
                    )
                    
                    # Step 2: Update task state to input_required so multi-turn resumes
                    await updater.update_status(
                        TaskState.input_required,
                        final=True,
                    )
                    break
                else:
                    await updater.add_artifact(
                        [Part(root=TextPart(text=content))],
                    )
                    logger.info("✅ Task completed with final content: %s", content)
                    await updater.complete()
                    break

        except Exception as e:
            logger.exception("❌ An error occurred during agent execution")
            raise ServerError(error=InternalError()) from e

    def _validate_request(self, context: RequestContext) -> bool:
        return False

    async def cancel(self, request: RequestContext, event_queue: EventQueue) -> Task | None:
        raise ServerError(error=UnsupportedOperationError())
