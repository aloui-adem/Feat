## database.py imports (async)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from .config import settings


Engine = create_async_engine(settings.database_url)

AsyncSessionLocal = async_sessionmaker(
    Engine,
    class_=AsyncSession,
    expire_on_commit=False,
    )


class Base(DeclarativeBase):
    pass


async def get_db():
    #provides sessions 
    async with AsyncSessionLocal() as session:
        yield session