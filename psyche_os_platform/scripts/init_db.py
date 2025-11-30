import asyncio
from ..core.database import engine, Base, AsyncSessionLocal
from ..memory.models import User, Persona # Import models to register them
from ..memory.repositories import PersonaRepository

async def init_models():
    print("⏳ Creating Database Tables...")
    async with engine.begin() as conn:
        # In production, use Alembic. For now, drop/create is fine for dev.
        # await conn.run_sync(Base.metadata.drop_all) 
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables Created.")

async def seed_data():
    print("🌱 Seeding Default Data...")
    async with AsyncSessionLocal() as session:
        repo = PersonaRepository(session)
        await repo.create_default_personas()
    print("✅ Data Seeded.")

if __name__ == "__main__":
    asyncio.run(init_models())
    asyncio.run(seed_data())