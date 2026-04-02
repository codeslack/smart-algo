# filename: tests/test_config.py
from app.core.config import settings

def test_env_parsing():
    assert "angel" in settings.valid_brokers_list
    assert len(settings.fernet_keys_list) == 3
