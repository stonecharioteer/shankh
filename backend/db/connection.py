"""
Database connection and session management for Shankha.
"""

from typing import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import settings
from .models import Base


class DatabaseManager:
    """Database connection and session manager."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None

    @property
    def engine(self):
        """Get synchronous database engine."""
        if self._engine is None:
            # Convert async URL to sync URL for SQLite
            sync_url = self.database_url.replace("sqlite+aiosqlite://", "sqlite:///")
            self._engine = create_engine(
                sync_url,
                echo=settings.debug,
                pool_pre_ping=True,
            )
        return self._engine

    @property
    def async_engine(self):
        """Get asynchronous database engine."""
        if self._async_engine is None:
            # Ensure async URL for SQLite
            async_url = self.database_url
            if not async_url.startswith("sqlite+aiosqlite://"):
                async_url = self.database_url.replace("sqlite:///", "sqlite+aiosqlite:///")

            self._async_engine = create_async_engine(
                async_url,
                echo=settings.debug,
                pool_pre_ping=True,
            )
        return self._async_engine

    @property
    def session_factory(self) -> sessionmaker[Session]:
        """Get synchronous session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
            )
        return self._session_factory

    @property
    def async_session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Get asynchronous session factory."""
        if self._async_session_factory is None:
            self._async_session_factory = async_sessionmaker(
                bind=self.async_engine,
                class_=AsyncSession,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False,
            )
        return self._async_session_factory

    def create_tables(self) -> None:
        """Create database tables synchronously."""
        Base.metadata.create_all(bind=self.engine)

    async def create_tables_async(self) -> None:
        """Create database tables asynchronously."""
        async with self.async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_tables_async(self) -> None:
        """Drop all database tables asynchronously."""
        async with self.async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    def get_session(self) -> Session:
        """Get synchronous database session."""
        return self.session_factory()

    async def get_async_session(self) -> AsyncSession:
        """Get asynchronous database session."""
        return self.async_session_factory()

    async def close(self) -> None:
        """Close database connections."""
        if self._async_engine:
            await self._async_engine.dispose()
        if self._engine:
            self._engine.dispose()


# Global database manager instance
db_manager = DatabaseManager(settings.database_url)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session in FastAPI."""
    async with db_manager.async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def init_database() -> None:
    """Initialize database with tables."""
    db_manager.create_tables()


async def init_database_async() -> None:
    """Initialize database with tables asynchronously."""
    await db_manager.create_tables_async()