# file: app/core/config.py


from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App
    app_env: str = "development"
    app_secret_key: str = "supersecretkey"
    app_debug: bool = False
    default_mode: str = "paper"

    # JWT
    jwt_secret: str = "superjwtsecretkey"
    jwt_algorithm: str = "HS256"
    jwt_expires_min: int = 480

    # Fernet keys (comma-separated string in .env)
    fernet_keys: str = "fernetkey1,fernetkey2,fernetkey3"

    # Monitoring
    prometheus_port: int = 9000
    http_timeout_sec: int = 10

    # Retry
    retry_max_attempts: int = 5
    retry_base_delay: int = 2
    retry_backoff: float = 1.5

    # Brokers (comma-separated string in .env)
    valid_brokers: str = "mock,angel"

    # Database Connection params
    postgres_connection: str = "pgsql"
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_user: str = "laravue"
    postgres_password: str = "laravue123"
    postgres_db: str = "db_smartalgo_0001"

    @property
    def database_url(self) -> str:
        driver = "postgresql+asyncpg" if self.postgres_connection == "pgsql" else "mysql+aiomysql"
        safe_password = quote_plus(self.postgres_password)
        return (
            f"{driver}://{self.postgres_user}:{safe_password}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # WebSocket
    max_symbols_per_websocket: int = 1000
    max_websocket_connections: int = 3
    enable_connection_pooling: bool = True

    # Logging
    log_to_file: bool = True
    log_level: str = "INFO"
    log_dir: str = "logs"
    log_format: str = "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    log_retention: int = 14
    log_colors: bool = True
    force_color: int = 1

    # Session
    session_expiry_time: str = "03:00"

    # Master Contract
    master_contract_cutoff_time: str = "08:00"

    # CORS
    cors_enabled: bool = True
    cors_allowed_origins: str = "http://localhost:3000"
    cors_allowed_methods: str = "GET,POST"
    cors_allowed_headers: str = "Content-Type,Authorization,X-Requested-With"
    cors_allow_credentials: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # --- Helpers to expose lists ---
    @property
    def fernet_keys_list(self) -> list[str]:
        return [k.strip() for k in self.fernet_keys.split(",") if k.strip()]

    @property
    def valid_brokers_list(self) -> list[str]:
        return [b.strip() for b in self.valid_brokers.split(",") if b.strip()]

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


settings = Settings()
