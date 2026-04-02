# file: app/models/base.py


import pkgutil
import importlib
from pathlib import Path
from sqlalchemy.orm import DeclarativeBase

# This is the common base class for all models
class Base(DeclarativeBase):
    pass

# Auto-import all modules in the current package (app/models)
def import_models():
    package_dir = Path(__file__).resolve().parent
    for loader, module_name, is_pkg in pkgutil.walk_packages([str(package_dir)]):
        # Construct full module path: app.models.module_name
        full_module_name = f"app.models.{module_name}"
        importlib.import_module(full_module_name)

# Trigger the auto-import
import_models()