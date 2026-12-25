from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    java_api_base_url: str = "http://localhost:8080"
    agent_database_url: str = (
        "mysql+aiomysql://root:123456@localhost:3306/clothing_mall?charset=utf8mb4"
    )

    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"

    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    tool_timeout_seconds: float = Field(default=5.0, gt=0)
    max_tool_rounds: int = Field(default=5, ge=1, le=10)
    max_message_chars: int = Field(default=2000, ge=1)
    context_messages: int = Field(default=20, ge=1, le=100)
    rate_limit_per_minute: int = Field(default=20, ge=1)

    knowledge_dir: Path = PROJECT_ROOT / "knowledge"
    guide_index_root: Path = PROJECT_ROOT / "data" / "indexes"
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    embedding_dimension: int = Field(default=512, ge=1)
    embedding_cache_dir: Path = PROJECT_ROOT / "data" / "models"
    guide_top_k: int = Field(default=3, ge=1, le=5)
    guide_min_similarity: float = Field(default=0.5, ge=0.0, le=1.0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
