from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    APP_NAME: str = "Confluence RAG"
    APP_ENV: str = "production"
    DEBUG: bool = False
    SECRET_KEY: str
    JWT_SECRET_KEY: str
    JWT_EXPIRATION_HOURS: int = 24

    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40

    CACHE_CLEANUP_INTERVAL_MINUTES: int = 10
    COST_DATA_RETENTION_DAYS: int = 90
    RATE_LIMIT_COUNTER_RETENTION_MINUTES: int = 5

    CONFLUENCE_INSTANCES: List[str]

    DEFAULT_SEARCH_INSTANCES: List[str]
    DEFAULT_SEARCH_SPACES: List[str]

    LLM_API_BASE_URL: str
    LLM_API_KEY: str
    LLM_MODEL: str
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.7
    LLM_TIMEOUT: int = 120

    LLM_COST_LIMIT_DAILY: float = 50.0
    LLM_COST_LIMIT_MONTHLY: float = 500.0
    LLM_COST_PER_1K_INPUT_TOKENS: float = 0.00015
    LLM_COST_PER_1K_OUTPUT_TOKENS: float = 0.0006

    RATE_LIMIT_DEFAULT_INSTANCES_REQUESTS_PER_MINUTE: int = 20
    RATE_LIMIT_DEFAULT_INSTANCES_TOKENS_PER_MINUTE: int = 10000
    RATE_LIMIT_USER_REQUESTS_PER_MINUTE: int = 60
    RATE_LIMIT_USER_TOKENS_PER_MINUTE: int = 30000
    RATE_LIMIT_MAX_RETRY_ATTEMPTS: int = 5
    RATE_LIMIT_RETRY_DELAY_MS: int = 1000
    RATE_LIMIT_EXPONENTIAL_BACKOFF_BASE: int = 2

    ENCRYPTION_KEY: str
    ENCRYPTION_ALGORITHM: str = "AES-GCM"

    DEFAULT_ADMIN_EMAIL: str
    DEFAULT_ADMIN_PASSWORD: str

    ALLOWED_ORIGINS: List[str]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"

settings = Settings()
