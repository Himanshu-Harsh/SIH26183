"""
Central configuration. FROZEN stack targets PostgreSQL + Redis in production
(see docker-compose.yml). For solo-dev/offline demo resilience (PRD Product
Principle #9), DATABASE_URL defaults to a local SQLite file so the entire
flow runs with zero external services.
"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = os.getenv("APP_ENV", "demo")
    secret_key: str = os.getenv("SECRET_KEY", "dev-secret-change-me")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-jwt-secret-change-me")
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = int(os.getenv("JWT_ACCESS_MINUTES", "60"))
    jwt_refresh_days: int = int(os.getenv("JWT_REFRESH_DAYS", "7"))
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./sih26183_demo.db")
    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    report_storage_path: str = os.getenv("REPORT_STORAGE_PATH", "./reports")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Frozen trace engine defaults (PRD FR-05)
    max_hops: int = 5
    max_tx_per_node: int = 100
    max_graph_nodes: int = 2000
    trace_timeout_seconds: int = 90


settings = Settings()
