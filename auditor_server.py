import os
import argparse
import asyncio
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.applications import Starlette

from a2a.server.apps import A2AStarletteApplication
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.types import AgentCard

from agent_executor import GenericAgentExecutor
from agents.auditor_agent import AuditorAgent
from agents.validator_agent import ValidatorAgent

# Map agent names to classes and ports
AGENT_CONFIG = {
    "auditor": {
        "class": AuditorAgent,
        "port": 10010,
        "card_path": "agent_cards/auditor_agent.json",
    },
    "validator": {
        "class": ValidatorAgent,
        "port": 10011,
        "card_path": "agent_cards/validator_agent.json",
    },
}

def load_agent_card(path: str) -> AgentCard:
    with open(path, "r") as f:
        return AgentCard.model_validate_json(f.read())

async def create_app(agent_name: str) -> tuple[Starlette, int]:
    config = AGENT_CONFIG.get(agent_name.lower())
    if not config:
        raise ValueError(f"Unsupported agent: {agent_name}")

    card = load_agent_card(config["card_path"])
    task_store = InMemoryTaskStore()

    executor = GenericAgentExecutor(config["class"])
    await executor.initialize()

    handler = DefaultRequestHandler(agent_executor=executor, task_store=task_store)
    app_wrapper = A2AStarletteApplication(agent_card=card, http_handler=handler)
    app = app_wrapper.build()

    async def serve_agent_card(_: Request):
        return JSONResponse(content=card.model_dump(mode="json", exclude_none=True))

    app.add_route("/.well-known/agent.json", serve_agent_card, methods=["GET"])
    return app, config["port"]

def parse_args():
    parser = argparse.ArgumentParser(description="Start a specific A2A agent server.")
    parser.add_argument(
        "--agent",
        type=str,
        default=os.getenv("AGENT_NAME", "auditor"),
        help="Agent to run: auditor | validator (default: auditor)",
    )
    return parser.parse_args()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()  # Useful in notebooks or interactive shells

    args = parse_args()
    agent_name = args.agent

    app, port = asyncio.run(create_app(agent_name))

    print(f"🚀 Starting '{agent_name}' agent on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)