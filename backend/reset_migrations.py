# file reset_migrations.py


import asyncio
import os
import shutil
import subprocess
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

# --- CONFIGURATION ---
DATABASE_URL = "postgresql+asyncpg://laravue:laravue123@localhost/db_smartalgo_0001"
ALEMBIC_VERSIONS_DIR = Path("alembic/versions")

async def reset_db():
    # 1. Safety Confirmation
    confirm = input("⚠️  WARNING: This will WIPE your database and ALL migrations. Continue? (y/n): ")
    if confirm.lower() != 'y':
        print("Reset cancelled.")
        return

    # 2. Wipe the Database Schema
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        print("Dropping all tables and types (including ENUMs)...")
        await conn.execute(text("DROP SCHEMA public CASCADE;"))
        await conn.execute(text("CREATE SCHEMA public;"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO postgres;"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO public;"))
    await engine.dispose()
    print("✅ Database wiped clean.")

    # 3. Clear local migration files
    if ALEMBIC_VERSIONS_DIR.exists():
        print(f"Clearing {ALEMBIC_VERSIONS_DIR}...")
        for file in ALEMBIC_VERSIONS_DIR.iterdir():
            if file.name == "__pycache__":
                shutil.rmtree(file)
                continue
            try:
                if file.is_file() or file.is_symlink():
                    file.unlink()
                elif file.is_dir():
                    shutil.rmtree(file)
            except Exception as e:
                print(f"Could not delete {file}: {e}")

    # 4. Generate and Apply Fresh Migration
    print("Generating new initial migration...")
    subprocess.run(["alembic", "revision", "--autogenerate", "-m", "create core tables"], check=True)
    
    print("Applying fresh migration...")
    subprocess.run(["alembic", "upgrade", "head"], check=True)

    print("\n✨ Success! Your environment is now at a clean 'Version 1'.")

if __name__ == "__main__":
    asyncio.run(reset_db())

