from __future__ import annotations
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    s3_endpoint: str = Field(default="http://minio:9000")
    s3_region: str = Field(default="us-east-1")
    s3_access_key: str = Field(default="minioadmin")
    s3_secret_key: str = Field(default="minioadmin")
    artifacts_bucket: str = Field(default="artifacts")

    class Config:
        env_prefix = ""
        case_sensitive = False


def get_settings() -> Settings:
    return Settings()
