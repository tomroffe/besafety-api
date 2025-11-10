import warnings
from typing import Annotated, Any, Literal

from pydantic import (
    AnyUrl,
    BeforeValidator,
    EmailStr,
    Field,
    HttpUrl,
    PostgresDsn,
    computed_field,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing_extensions import Self


def parse_cors(v: Any) -> list[str] | str:
    if isinstance(v, str) and not v.startswith("["):
        return [i.strip() for i in v.split(",") if i.strip()]
    elif isinstance(v, list | str):
        return v
    raise ValueError(v)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Use top level .env file (one level above ./backend/)
        env_file="../.env",
        env_ignore_empty=True,
        extra="ignore",
    )
    api_http_schema: str = Field(default="http", alias="API_HTTP_SCHEMA")
    api_http_host: str = Field(default="localhost", alias="API_HOSTNAME")
    api_http_path: str = Field(default="api/v1", alias="API_PATH")
    api_http_port: int = Field(default=8000, alias="API_PORT")

    @computed_field
    @property
    def API_BASE_URL(self) -> HttpUrl:
        return HttpUrl.build(
            scheme=self.api_http_schema,
            host=self.api_http_host,
            port=self.api_http_port,
            path=self.api_http_path,
        )

    @computed_field
    @property
    def BASE_URL(self) -> HttpUrl:
        return HttpUrl.build(
            scheme=self.api_http_schema,
            host=self.api_http_host,
            port=self.api_http_port,
        )

    @computed_field
    @property
    def UI_API_BASE_URL(self) -> HttpUrl:
        return HttpUrl.build(
            scheme=self.ui_http_schema,
            host=self.ui_http_host,
            port=self.ui_http_port,
            path=self.ui_http_api_path,
        )

    @computed_field
    @property
    def UI_AUTH_CALLBACK_URL(self) -> HttpUrl:
        return HttpUrl.build(
            scheme=self.ui_http_schema,
            host=self.ui_http_host,
            port=self.ui_http_port,
            path=self.ui_http_auth_callback_path,
        )

    ui_http_schema: str = Field(default="http", alias="UI_HTTP_SCHEMA")
    ui_http_host: str = Field(default="localhost", alias="UI_HOSTNAME")
    ui_http_api_path: str = Field(default="api", alias="UI_API_PATH")
    ui_http_port: int = Field(default=3000, alias="UI_PORT")
    ui_http_auth_callback_path: str = Field(
        default="api/auth/callback", alias="UI_AUTH_CALLBACK_PATH"
    )

    SECRET_KEY: str
    SESSION_KEY: str
    algorithm: str = Field(default="HS256", alias="ALGORITHM")

    access_token_expire_minutes: int = Field(
        default=15, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")

    # Cookie options (computed)
    @property
    def cookie_opts(self) -> dict:
        return {
            "httponly": True,
            "secure": True,
            "samesite": "lax",
            "max_age": self.access_token_expire_minutes * 60,
            "path": "/",
        }

    @property
    def cookie_opts_refresh(self) -> dict:
        return {
            **self.cookie_opts,
            "max_age": self.refresh_token_expire_days * 86400,
        }

    FRONTEND_HOST: str = "http://localhost:5173"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"

    BACKEND_CORS_ORIGINS: Annotated[
        list[AnyUrl] | str, BeforeValidator(parse_cors)
    ] = []

    @computed_field  # type: ignore[prop-decorator]
    @property
    def all_cors_origins(self) -> list[str]:
        return [str(origin).rstrip("/") for origin in self.BACKEND_CORS_ORIGINS] + [
            self.FRONTEND_HOST
        ]

    PROJECT_NAME: str
    SENTRY_DSN: HttpUrl | None = None
    POSTGRES_SERVER: str
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> PostgresDsn:
        return PostgresDsn.build(
            scheme="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )

    SMTP_TLS: bool = True
    SMTP_SSL: bool = False
    SMTP_PORT: int = 587
    SMTP_HOST: str | None = None
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAILS_FROM_EMAIL: EmailStr | None = None
    EMAILS_FROM_NAME: EmailStr | None = None

    @model_validator(mode="after")
    def _set_default_emails_from(self) -> Self:
        if not self.EMAILS_FROM_NAME:
            self.EMAILS_FROM_NAME = self.PROJECT_NAME
        return self

    EMAIL_RESET_TOKEN_EXPIRE_HOURS: int = 48

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    MICROSOFT_CLIENT_ID: str
    MICROSOFT_CLIENT_SECRET: str
    APPLE_TEAM_ID: str
    APPLE_CLIENT_ID: str
    APPLE_KEY_ID: str
    APPLE_PRIVATE_KEY: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def emails_enabled(self) -> bool:
        return bool(self.SMTP_HOST and self.EMAILS_FROM_EMAIL)

    EMAIL_TEST_USER: EmailStr = "test@besafety.co.uk"
    FIRST_SUPERUSER: EmailStr
    FIRST_SUPERUSER_PASSWORD: str

    GOOGLE_ISSUERS: list[str] = ["https://accounts.google.com", "accounts.google.com"]
    GOOGLE_WELL_KNOWN: HttpUrl = HttpUrl("https://www.googleapis.com/oauth2/v3/certs")
    JWKS_URL: HttpUrl = HttpUrl("https://www.googleapis.com/oauth2/v3/certs")

    def _check_default_secret(self, var_name: str, value: str | None) -> None:
        if value == "changethis":
            message = (
                f'The value of {var_name} is "changethis", '
                "for security, please change it, at least for deployments."
            )
            if self.ENVIRONMENT == "local":
                warnings.warn(message, stacklevel=1)
            else:
                raise ValueError(message)

    @model_validator(mode="after")
    def _enforce_non_default_secrets(self) -> Self:
        self._check_default_secret("SECRET_KEY", self.SECRET_KEY)
        self._check_default_secret("POSTGRES_PASSWORD", self.POSTGRES_PASSWORD)
        self._check_default_secret(
            "FIRST_SUPERUSER_PASSWORD", self.FIRST_SUPERUSER_PASSWORD
        )

        return self


settings = Settings()  # type: ignore
