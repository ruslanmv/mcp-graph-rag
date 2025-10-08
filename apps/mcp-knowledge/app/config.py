from __future__ import annotations
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    qdrant_url: str = Field(default="http://qdrant:6333")
    qdrant_collection: str = Field(default="chunks")
    neo4j_uri: str = Field(default="bolt://neo4j:7687")
    neo4j_user: str = Field(default="neo4j")
    neo4j_password: str = Field(default="password")
    http_timeout: float = Field(default=15.0)

    class Config:
        env_prefix = ""
        case_sensitive = False


def get_settings() -> Settings:
    return Settings()
