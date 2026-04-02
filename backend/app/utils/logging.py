# file: app/utils/logging.py

import logging
from datetime import datetime, timedelta
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from colorama import Fore, Style, init

from app.core.config import settings
from app.utils.logs.colored_formatter import ColoredFormatter, COLORAMA_AVAILABLE
from app.utils.logs.sensitive_data_filter import SensitiveDataFilter
from app.utils.logs.websocket_filter import WebSocketHandshakeFilter


def cleanup_old_logs(log_dir: Path, retention_days: int):
    """Remove log files older than retention_days."""
    if not log_dir.exists():
        return
    cutoff_date = datetime.now() - timedelta(days=retention_days)
    for log_file in log_dir.glob("*.log*"):
        try:
            if datetime.fromtimestamp(log_file.stat().st_mtime) < cutoff_date:
                log_file.unlink()
        except Exception:
            pass


def setup_logging():
    """Initialize logging configuration from environment variables."""
    log_to_file = settings.log_to_file
    log_level = settings.log_level.upper()
    log_dir = settings.log_dir
    log_format = settings.log_format
    log_retention = settings.log_retention
    log_colors = settings.log_colors

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))
    root_logger.handlers = []

    console_formatter = ColoredFormatter(log_format, enable_colors=log_colors)
    file_formatter = logging.Formatter(log_format)

    sensitive_filter = SensitiveDataFilter()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(console_formatter)
    console_handler.addFilter(sensitive_filter)
    root_logger.addHandler(console_handler)

    if log_to_file:
        log_path = Path(log_dir)
        log_path.mkdir(exist_ok=True)
        cleanup_old_logs(log_path, log_retention)

        log_file = log_path / f"smartalgo_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = TimedRotatingFileHandler(
            filename=str(log_file),
            when="midnight",
            interval=1,
            backupCount=log_retention,
            encoding="utf-8",
        )
        file_handler.setFormatter(file_formatter)
        file_handler.addFilter(sensitive_filter)
        root_logger.addHandler(file_handler)

    # Suppress noisy loggers
    for noisy in [
        "urllib3",
        "requests",
        "httpx",
        "httpcore",
        "apscheduler",
        "apscheduler.scheduler",
        "apscheduler.executors",
        "websockets",
        "websockets.server",
        "telegram",
        "telegram.ext",
        "hpack",
        "hpack.hpack",
    ]:
        logging.getLogger(noisy).setLevel(logging.WARNING)

    # Add filters
    ws_handshake_filter = WebSocketHandshakeFilter()
    logging.getLogger("websockets").addFilter(ws_handshake_filter)
    logging.getLogger("websockets.server").addFilter(ws_handshake_filter)
    logging.getLogger("server").addFilter(ws_handshake_filter)


def highlight_url(url: str, text: str | None = None) -> str:
    """Highlight a URL string with colors if available."""
    if not COLORAMA_AVAILABLE:
        return text or url
    log_colors = settings.log_colors
    force_color = settings.force_color
    if not log_colors and not force_color:
        return text or url
    bright_cyan = Fore.CYAN + Style.BRIGHT
    bright_white = Fore.WHITE + Style.BRIGHT
    reset = Style.RESET_ALL
    display_text = text or url
    if text and text != url:
        return f"{bright_white}{text}{reset} -> {bright_cyan}{url}{reset}"
    return f"{bright_cyan}{url}{reset}"


def log_startup_banner(
    logger_instance, title: str, url: str, separator_char: str = "=", width: int = 60
):
    """Log a startup banner with optional colors."""
    if not COLORAMA_AVAILABLE:
        logger_instance.info(separator_char * width)
        logger_instance.info(title)
        logger_instance.info(f"Access the application at: {url}")
        logger_instance.info(separator_char * width)
        return
    log_colors = settings.log_colors
    force_color = settings.force_color
    if not log_colors and not force_color:
        logger_instance.info(separator_char * width)
        logger_instance.info(title)
        logger_instance.info(f"Access the application at: {url}")
        logger_instance.info(separator_char * width)
        return
    bright_green = Fore.GREEN + Style.BRIGHT
    bright_yellow = Fore.YELLOW + Style.BRIGHT
    bright_cyan = Fore.CYAN + Style.BRIGHT
    reset = Style.RESET_ALL
    separator_line = f"{bright_yellow}{separator_char * width}{reset}"
    title_line = f"{bright_green}{title}{reset}"
    url_line = f"Access the application at: {bright_cyan}{url}{reset}"
    logger_instance.info(separator_line)
    logger_instance.info(title_line)
    logger_instance.info(url_line)
    logger_instance.info(separator_line)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for a module."""
    return logging.getLogger(name)


# Initialize logging on import
setup_logging()
