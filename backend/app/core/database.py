from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"
SCHEMA_FILE = MIGRATIONS_DIR / "001_initial_schema.sql"


async def init_db():
    """
    Bring the database schema up to date.

    - Empty database: run 001_initial_schema.sql (the SQL file, not the ORM models, is
      the source of truth: it holds the enums, triggers and retention functions).
    - Then apply every later NNN_*.sql file once, in order, recording each in
      schema_migrations. A database created before this runner existed counts 001 as done.

    A Postgres advisory lock keeps two API containers from migrating at the same time.
    """
    async with engine.begin() as conn:
        await conn.execute(text("SELECT pg_advisory_xact_lock(727274)"))
        raw = (await conn.get_raw_connection()).driver_connection

        if await conn.scalar(text("SELECT to_regclass('public.alerts')")) is None:
            await raw.execute(SCHEMA_FILE.read_text(encoding="utf-8"))

        await conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version VARCHAR(64) PRIMARY KEY,"
            " applied_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP)"
        ))
        await conn.execute(text(
            "INSERT INTO schema_migrations (version) VALUES ('001_initial_schema') ON CONFLICT DO NOTHING"
        ))
        done = set((await conn.execute(text("SELECT version FROM schema_migrations"))).scalars().all())

        for path in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
            version = path.stem
            if version in done:
                continue
            await raw.execute(path.read_text(encoding="utf-8"))
            await conn.execute(text("INSERT INTO schema_migrations (version) VALUES (:v)"), {"v": version})
