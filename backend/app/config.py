"""RailOpt AI - Application Configuration
Loaded from environment variables or .env file with Pydantic Settings.
"""
from typing import List, Union
from pydantic import Field, field_validator, model_validator, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
import hashlib
import json
import secrets
from pathlib import Path
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore", hide_input_in_errors=True,
    )

    PROJECT_NAME: str = Field(default="RailOpt AI", description="System identifier")
    VERSION: str = Field(default="0.1.0", description="Release version")
    ENVIRONMENT: str = Field(default="development", description="development | production | testing")
    HOST: str = Field(default="0.0.0.0", description="Server bind host")
    PORT: int = Field(default=8000, description="Server listen port")
    API_V1_STR: str = Field(default="/api/v1", description="API v1 prefix")

    # Database Configuration
    DATABASE_URL: str = Field(
        default="sqlite:///" + (Path(__file__).resolve().parents[1] / "railopt.db").as_posix(),
        description="SQLAlchemy database URL (PostgreSQL or SQLite)",
    )

    # CORS settings
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://localhost:8000"],
        description="Allowed frontend origin URLs for CORS",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Security & Tokens
    JWT_SECRET: str = Field(default="", repr=False)
    ENABLE_DEMO: bool = False
    DEMO_PASSWORD: SecretStr | None = None

    @model_validator(mode="after")
    def check_security(self):
        mode = self.ENVIRONMENT.strip().lower()
        self.ENVIRONMENT = mode
        if mode == "testing":
            url = make_url(self.DATABASE_URL)
            if (url.get_backend_name() != "sqlite" or
                    (url.database and Path(url.database).name.lower() == "railopt.db")):
                raise ValueError("Testing requires a separate SQLite database")
        if self.ENABLE_DEMO and (mode != "development" or not self.DEMO_PASSWORD or
                                 not 12 <= len(self.DEMO_PASSWORD.get_secret_value().encode()) <= 72):
            raise ValueError("Demo requires development mode and a private demo password")
        # Reject the retired repository defaults without copying them into configuration.
        weak = (len(set(self.JWT_SECRET)) < 12 or len(self.JWT_SECRET) < 32 or
                hashlib.sha256(self.JWT_SECRET.encode()).hexdigest() in {'e2d34e8bfe94359fb2728fb5e7a13784958453e0d51b2d949510b9b0becbebf9'})
        if weak:
            if mode not in {"development", "testing"}:
                raise ValueError("Configure an independent random JWT secret of at least 32 characters")
            self.JWT_SECRET = secrets.token_urlsafe(48)
        return self

    JWT_ALGORITHM: str = Field(default="HS256", description="Cryptographic signing algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, description="Session token expiry in minutes (24h)")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Log verbosity")


settings = Settings()
