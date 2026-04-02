# file: app/utils/safe_types.py

from typing import Any
from typing_extensions import Annotated
from pydantic import BeforeValidator

# Type-Safe Data Coercion (Replaces safe_float/int)
def coerce_float(v: Any) -> float:
    if v in (None, "", "-", "null"): return 0.0
    try: return float(v)
    except (ValueError, TypeError): return 0.0

def coerce_int(v: Any) -> int:
    if v in (None, "", "-", "null"): return 0
    try: return int(float(v))
    except (ValueError, TypeError): return 0

SafeFloat = Annotated[float, BeforeValidator(coerce_float)]
SafeInt = Annotated[int, BeforeValidator(coerce_int)]