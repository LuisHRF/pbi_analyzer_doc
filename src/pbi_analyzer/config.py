from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import platformdirs
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra = "ignore"
    )

    default_language: Literal["es","en"] = "es"
    output_dir: Path = Path("output")
    cache_dir: Path = Path(platformdirs.user_cache_dir("pbi_analyzer"))
    workers: int = 4

    log_level: Literal["DEBUG","INFO","WARNING","ERROR"] = "INFO"
    log_format: Literal["console", "json"] = "console"

    rich: bool = True

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()    