
from functools import lru_cache

from pydantic import SecretStr, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    APP_NAME: str = "Sales Agent"
    DEBUG: bool = False

    DB_HOST: str = "db"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: SecretStr = SecretStr("postgres")
    DB_NAME: str = "sales_agent"
    DB_SCHEMA: str = "sales_agent"
    REDIS_URL: str = "redis://localhost:6379/0"
    CORS_ORIGINS: list[str] = Field(default_factory=list)

    GEMINI_API_KEY: SecretStr = SecretStr("")
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    EMBEDDINGS_URL: str = "http://embedder:80"

    JWT_SECRET: SecretStr = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = Field(default=30, gt=0)
    REFRESH_TOKEN_DAYS: int = Field(default=7, gt=0)

    # SSLCommerz Configuration
    SSLCOMMERZ_STORE_ID: str = ""
    SSLCOMMERZ_STORE_PASSWORD: SecretStr = SecretStr("")
    SSLCOMMERZ_IS_SANDBOX: bool = True

    # Public backend URL for payment callbacks
    BACKEND_PUBLIC_URL: str = "http://localhost:8002"

    # Email / SMTP Configuration
    SMTP_ENABLED: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: SecretStr = SecretStr("")
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = "Kinbo"
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False


    @model_validator(mode="after")
    def validate_sslcommerz_config(self):
        if not self.SSLCOMMERZ_IS_SANDBOX:
            if not self.SSLCOMMERZ_STORE_ID:
                raise ValueError(
                    "SSLCommerz Store ID is required in production"
                )

            if not self.SSLCOMMERZ_STORE_PASSWORD.get_secret_value():
                raise ValueError(
                    "SSLCommerz Store Password is required in production"
                )

            if not self.BACKEND_PUBLIC_URL.startswith("https://"):
                raise ValueError(
                    "Production requires an HTTPS backend URL"
                )

        return self

    @property
    def SSLCOMMERZ_BASE_URL(self) -> str:
        if self.SSLCOMMERZ_IS_SANDBOX:
            return "https://sandbox.sslcommerz.com"

        return "https://securepay.sslcommerz.com"

    @property
    def DATABASE_URL(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
