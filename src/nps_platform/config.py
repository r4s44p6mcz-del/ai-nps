from functools import cached_property
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/nps"
    nps_excel_path: Path = PROJECT_ROOT / "NPS—VOC -4月 - PNPS.xlsx"
    default_llm_provider: str = "fake"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4"
    deepseek_model_adv: str = ""
    llm_max_concurrency: int = 2
    llm_batch_size: int = 80
    llm_request_timeout_seconds: float = 45

    @cached_property
    def project_root(self) -> Path:
        return PROJECT_ROOT
