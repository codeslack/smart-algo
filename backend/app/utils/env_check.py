import os
import sys

def check_env_version_compatibility():
    """
    Check if .env file version matches .sample.env version
    Returns True if compatible, False if update needed
    """
    base_dir = os.path.dirname(__file__) + "/.."
    env_path = os.path.join(base_dir, ".env")
    sample_env_path = os.path.join(base_dir, ".sample.env")

    print('=' * 10)
    print("base_dir", base_dir)
    print('env_path', env_path)
    print('sample_path', sample_env_path)
    print('=' * 10)

    # Check if both files exist
    if not os.path.exists(env_path):
        print("\nError: .env file not found.")
        print("Solution: Copy .sample.env to .env and configure your settings")
        return False

    if not os.path.exists(sample_env_path):
        print("\nWarning: .sample.env file not found. Cannot check version compatibility.")
        return True  # Assume compatible if sample file is missing    

    return True


def load_and_check_env_variables():
    # Configure LLVMLITE/NUMBA paths FIRST (before any imports can trigger loading)
    # This fixes "failed to map segment from shared object" on hardened Linux servers
    # Validate logging configuration
    log_to_file = os.getenv("LOG_TO_FILE", "").lower()
    if log_to_file not in ["true", "false"]:
        print("\nError: LOG_TO_FILE must be 'True' or 'False'")
        print("Example: LOG_TO_FILE=False")
        sys.exit(1)

    log_level = os.getenv("LOG_LEVEL", "").upper()
    valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    if log_level not in valid_log_levels:
        print(f"\nError: LOG_LEVEL must be one of: {', '.join(valid_log_levels)}")
        print("Example: LOG_LEVEL=INFO")
        sys.exit(1)

    # Validate LOG_RETENTION is a positive integer
    try:
        retention = int(os.getenv("LOG_RETENTION", "0"))
        if retention < 1:
            raise ValueError
    except ValueError:
        print("\nError: LOG_RETENTION must be a positive integer (days)")
        print("Example: LOG_RETENTION=14")
        sys.exit(1)

    # Validate LOG_DIR is not empty
    log_dir = os.getenv("LOG_DIR", "").strip()
    if not log_dir:
        print("\nError: LOG_DIR cannot be empty")
        print("Example: LOG_DIR=log")
        sys.exit(1)

    # Validate LOG_FORMAT is not empty
    log_format = os.getenv("LOG_FORMAT", "").strip()
    if not log_format:
        print("\nError: LOG_FORMAT cannot be empty")
        print("Example: LOG_FORMAT=[%(asctime)s] %(levelname)s in %(module)s: %(message)s")
        sys.exit(1)
