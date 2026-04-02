from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Required — must be set in .env or environment
    anthropic_api_key: str

    # Claude model configuration
    claude_model: str = "claude-3-5-sonnet-20241022"
    max_tokens: int = 1024
    request_timeout: float = 30.0  # seconds

    # App configuration
    log_level: str = "INFO"
    app_env: str = "development"  # development | production


# Single shared instance imported across the app
settings = Settings()
