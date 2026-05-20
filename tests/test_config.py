from nps_platform.config import Settings

SETTINGS_ENV_VARS = (
    "DATABASE_URL",
    "DEFAULT_LLM_PROVIDER",
    "NPS_EXCEL_PATH",
    "DEEPSEEK_API_KEY",
    "DEEPSEEK_BASE_URL",
    "DEEPSEEK_MODEL",
    "DEEPSEEK_MODEL_ADV",
    "LLM_MAX_CONCURRENCY",
    "LLM_BATCH_SIZE",
    "LLM_REQUEST_TIMEOUT_SECONDS",
)


def clear_settings_env(monkeypatch):
    for name in SETTINGS_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def test_settings_uses_database_url_from_env(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/nps")
    settings = Settings(_env_file=None)
    assert settings.database_url == "postgresql+psycopg://u:p@localhost:5432/nps"
    assert settings.default_llm_provider == "fake"


def test_settings_has_project_root(monkeypatch):
    clear_settings_env(monkeypatch)
    settings = Settings(_env_file=None)
    assert settings.project_root.name == "nps"


def test_settings_default_database_url_matches_local_compose(monkeypatch):
    clear_settings_env(monkeypatch)
    settings = Settings(_env_file=None)
    assert settings.database_url == "postgresql+psycopg://ua:ua@localhost:5433/nps"


def test_settings_derives_default_excel_path_from_project_root(monkeypatch):
    clear_settings_env(monkeypatch)
    settings = Settings(_env_file=None)
    assert settings.nps_excel_path == settings.project_root / "NPS—VOC -4月 - PNPS.xlsx"


def test_settings_exposes_llm_request_timeout(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("LLM_REQUEST_TIMEOUT_SECONDS", "12.5")
    settings = Settings(_env_file=None)
    assert settings.llm_request_timeout_seconds == 12.5
