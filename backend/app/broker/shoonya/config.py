# file: app/broker/shoonya/config.py

from pydantic import BaseModel, ConfigDict


class AdapterConfig(BaseModel):
    """Shoonya WebSocket Adapter configuration and constants."""

    # Reconnect / timeout settings
    MAX_RECONNECT_ATTEMPTS: int = 10
    BASE_RECONNECT_DELAY: int = 5
    MAX_RECONNECT_DELAY: int = 60
    CACHE_COMPLETENESS_THRESHOLD: float = 0.3
    WEBSOCKET_TIMEOUT: int = 30

    # Shoonya Market data modes
    MODE_LTP: int = 1
    MODE_QUOTE: int = 2
    MODE_DEPTH: int = 3

    # Shoonya's internal message codes
    AUTH: str = "ck"
    TOUCHLINE_FULL: str = "tf"
    TOUCHLINE_PARTIAL: str = "tk"
    DEPTH_FULL: str = "df"
    DEPTH_PARTIAL: str = "dk"

    model_config = ConfigDict(populate_by_name=True, extra="ignore")


# Singleton instance for import
Config = AdapterConfig()