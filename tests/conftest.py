import pytest

from nps_platform.config import Settings


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "fake")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    return Settings()
