import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from .models import User, Persona
from ..memory.cache import EpisodicMemory

class PersonaRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.cache = EpisodicMemory().redis 

    async def get_persona_by_name(self, name: str) -> Persona:
        cache_key = f"persona_config:{name}"
        
        # 1. Try Cache
        cached_data = await self.cache.get(cache_key)
        if cached_data:
            data = json.loads(cached_data)
            # Reconstruct object (lightweight)
            return Persona(**data)

        # 2. Try Database
        result = await self.session.execute(select(Persona).filter(Persona.name == name))
        persona = result.scalars().first()

        # 3. Write to Cache (TTL 1 hour)
        if persona:
            persona_dict = {
                "name": persona.name,
                "system_prompt": persona.system_prompt,
                "lora_adapter_id": persona.lora_adapter_id
            }
            await self.cache.setex(cache_key, 3600, json.dumps(persona_dict))

        return persona

    async def create_default_personas(self):
        """
        Seeds the DB with initial logic.
        """
        # Check if exists
        exists = await self.get_persona_by_name("default_assistant")
        if not exists:
            default = Persona(
                name="default_assistant",
                description="A helpful generic assistant",
                system_prompt="You are a helpful and precise AI assistant.",
                lora_adapter_id=None # Uses base model
            )
            self.session.add(default)
            
            mentor = Persona(
                name="python_mentor",
                description="An expert Python educator",
                system_prompt="You are a Senior Python Architect. Answer with code examples and explain concepts using analogies. Be encouraging but strict about code quality.",
                lora_adapter_id="mistral_python_v1" # Hypothetical adapter
            )
            self.session.add(mentor)
            
            await self.session.commit()