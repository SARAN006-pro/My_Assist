"""
Database Migration Script
Run this once to create all tables in Supabase/PostgreSQL.

Usage:
    cd api
    python migrate.py

Or with a custom DATABASE_URL:
    DATABASE_URL="postgresql+asyncpg://..." python migrate.py
"""

import asyncio
import os
import sys

# Allow running from the api/ directory
sys.path.insert(0, os.path.dirname(__file__))


async def main():
    # Load .env if present
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
        load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
    except ImportError:
        pass  # dotenv not installed, rely on env vars

    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url:
        print("ERROR: DATABASE_URL environment variable not set.")
        print("Set it or create a .env file in the project root.")
        sys.exit(1)

    # Ensure asyncpg driver prefix
    if db_url.startswith("postgresql://") and "asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        os.environ["DATABASE_URL"] = db_url
        print(f"  Fixed URL prefix → postgresql+asyncpg://...")

    print(f"\nConnecting to: ...@{db_url.split('@')[-1]}")

    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    # Import all models so metadata is populated
    from app.core.database import Base
    import app.core.database  # noqa — registers all models

    engine = create_async_engine(
        db_url,
        echo=True,
        poolclass=NullPool,
        connect_args={"ssl": "require"} if "supabase" in db_url or "postgresql" in db_url else {},
    )

    print("\nCreating tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()

    print("\n✓ All tables created successfully!\n")
    print("Tables:")
    for table in Base.metadata.sorted_tables:
        cols = [f"  {c.name} ({c.type})" for c in table.columns]
        print(f"\n  [{table.name}]")
        for col in cols:
            print(col)


if __name__ == "__main__":
    asyncio.run(main())
