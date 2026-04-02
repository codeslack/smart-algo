import hashlib
from app.utils.httpx_client import get_httpx_client


def sha256_hash(text):
    """Generate SHA256 hash."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()