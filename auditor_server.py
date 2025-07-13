import os
import argparse
import asyncio
import logging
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

def setup_logging(agent_name: str):
    """Setup logging configuration to write to a file in the logs directory."""
    # Ensure logs directory exists
    logs_dir = "logs"
    os.makedirs(logs_dir, exist_ok=True)
    
    # Create log filename based on agent name
    log_filename = os.path.join(logs_dir, f"{agent_name}_server.log")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, mode='a'),  # Append mode
            logging.StreamHandler()  # Also log to console
        ]
    )
    
    return logging.getLogger(__name__)

def load_agent_card(path: str) -> AgentCard:
    with open(path, "r") as f:
        return AgentCard.model_validate_json(f.read())

async def create_app(agent_name: str, logger: logging.Logger) -> tuple[Starlette, int]:
    config = AGENT_CONFIG.get(agent_name.lower())
    if not config:
        logger.error(f"Unsupported agent: {agent_name}")
        raise ValueError(f"Unsupported agent: {agent_name}")

    logger.info(f"Loading agent card from {config['card_path']}")
    card = load_agent_card(config["card_path"])
    
    logger.info("Creating task store")
    task_store = InMemoryTaskStore()

    logger.info(f"Initializing {agent_name} agent executor")
    executor = GenericAgentExecutor(config["class"])
    await executor.initialize()
    logger.info(f"{agent_name} agent executor initialized successfully")

    logger.info("Setting up request handler and application")
    handler = DefaultRequestHandler(agent_executor=executor, task_store=task_store)
    app_wrapper = A2AStarletteApplication(agent_card=card, http_handler=handler)
    app = app_wrapper.build()

    async def serve_agent_card(_: Request):
        logger.debug("Serving agent card")
        return JSONResponse(content=card.model_dump(mode="json", exclude_none=True))

    app.add_route("/.well-known/agent.json", serve_agent_card, methods=["GET"])
    logger.info(f"Application setup complete for {agent_name} agent")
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

    # Setup logging
    logger = setup_logging(agent_name)
    logger.info(f"Starting {agent_name} agent server...")

    try:
        app, port = asyncio.run(create_app(agent_name, logger))
        logger.info(f"🚀 Starting '{agent_name}' agent on port {port}...")
        uvicorn.run(app, host="0.0.0.0", port=port)
    except Exception as e:
        logger.error(f"Failed to start {agent_name} agent server: {e}")
        raise