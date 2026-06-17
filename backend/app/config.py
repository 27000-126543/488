from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = "sqlite:///./finrisk.db"

    APPROVAL_TIMEOUT_MINUTES: int = 30
    LARGE_ORDER_THRESHOLD: float = 1000000.0

    VAR_CONFIDENCE_LEVEL: float = 0.95
    VAR_WINDOW_DAYS: int = 252

    class Config:
        case_sensitive = True


settings = Settings()
