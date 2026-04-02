# app/utils/plugin_loader.py

import importlib
import os
from pathlib import Path
from app.utils.logging import get_logger

logger = get_logger(__name__)

def load_broker_auth_functions(broker_directory="broker"):
    auth_functions = {}
    
    # Path of this file: backend6.0/app/utils/plugin_loader.py
    # .parent -> backend6.0/app/utils/
    # .parent.parent -> backend6.0/app/
    app_root = Path(__file__).resolve().parent.parent
    broker_path = app_root / broker_directory

    if not broker_path.exists():
        logger.error(f"Broker directory not found at: {broker_path}")
        return auth_functions

    # List only directories, excluding __pycache__
    broker_names = [
        d for d in os.listdir(broker_path)
        if (broker_path / d).is_dir() and d != "__pycache__"
    ]

    for broker_name in broker_names:
        try:
            # Matches your structure: app.broker.name.api.auth_api
            # Note: In FastAPI, the import usually starts from the app root
            module_name = f"app.{broker_directory}.{broker_name}.api.auth_api"
            auth_module = importlib.import_module(module_name)
            
            auth_function = getattr(auth_module, "authenticate_broker", None)
            if auth_function:
                auth_functions[f"{broker_name}_auth"] = auth_function
                logger.info(f"Successfully loaded plugin: {broker_name}")
                
        except ImportError as e:
            logger.error(f"Module {module_name} import failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error loading {broker_name}: {e}")

    return auth_functions
