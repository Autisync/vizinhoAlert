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


SCHEMA_FILE = Path(__file__).resolve().parents[2] / "migrations" / "001_initial_schema.sql"


async def init_db():
    """
    Create the schema on an empty database. The SQL file (not the ORM models) is the
    source of truth: it holds the enums, triggers and retention functions.
    On a database that already has the tables this does nothing.
    """
    async with engine.begin() as conn:
        has_schema = await conn.scalar(text("SELECT to_regclass('public.alerts')"))
        if has_schema is None:
            raw = await conn.get_raw_connection()
            await raw.driver_connection.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
