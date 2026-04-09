from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    # App settings
    ROUTER_WS_URL: str = Field(
        default="ws://genai-router:8080/ws", alias="ROUTER_WS_URL"
    )
    MASTER_AGENT_API_KEY: str = Field(
        alias="MASTER_AGENT_API_KEY",
        description="Agent API key for master server communication. Must be set via MASTER_AGENT_API_KEY env var.",
    )
    MASTER_BE_API_KEY: str = Field(
        alias="MASTER_BE_API_KEY",
        description="Backend API key for master server communication. Must be set via MASTER_BE_API_KEY env var.",
    )
    BACKEND_API_URL: str = Field(
        default="http://genai-backend:8000/api", alias="BACKEND_API_URL"
    )
    SECRET_KEY: str = Field(
        alias="SECRET_KEY",
        description="Secret key for HMAC signing. Must be set via SECRET_KEY env var.",
    )
