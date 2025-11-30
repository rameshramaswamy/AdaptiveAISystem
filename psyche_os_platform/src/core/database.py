from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Enterprise Optimization: Connection Pooling
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False, # Set True for SQL debugging
    pool_size=20,
    max_overflow=10
)

# Async Session Factory
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

# Dependency for FastAPI routes (if needed later)
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session