"""Async SQLAlchemy engine and session factory for the webapp."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from webapp.config import settings


class Base(DeclarativeBase):
    pass


engine = create_async_engine(settings.database_url, future=True)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    from webapp.models import orm  # noqa: F401  ensure metadata is populated

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
