from __future__ import annotations
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    review_policy_path: str = Field(default="configs/policies/review_rules.json")
    neo4j_uri: str = Field(default="bolt://neo4j:7687")
    neo4j_user: str = Field(default="neo4j")
    neo4j_password: str = Field(default="password")

    class Config:
        env_prefix = ""
        case_sensitive = False


def get_settings() -> Settings:
    return Settings()
