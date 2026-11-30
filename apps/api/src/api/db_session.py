"""The request-scoped database session dependency for the app's routes."""

from collections.abc import AsyncGenerator

from db.engine import get_session_maker
from sqlalchemy.ext.asyncio import AsyncSession


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with get_session_maker()() as session:
        yield session
