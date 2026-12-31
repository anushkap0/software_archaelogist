from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://archaeo:archaeo@localhost:5432/archaeo"
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

settings = Settings()

# ingestion limits (override through environment variables)
class Limits(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    github_token: str = ""
    max_repo_mb: int = 300
    max_commits: int = 5000
    max_files: int = 20000
    max_file_kb: int = 1000
    git_timeout_s: int = 600
    debt_weights: dict[str, float] = {}  # DEBT_WEIGHTS as JSON; empty = defaults

limits = Limits()
