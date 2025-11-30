from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from ..core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Persona(Base):
    __tablename__ = "personas"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # e.g., "coding_mentor"
    description = Column(String)
    
    # The "Soul" of the persona
    system_prompt = Column(Text) 
    
    # Phase 3 Hook: ID of the LoRA adapter to load in LoRAX
    lora_adapter_id = Column(String, nullable=True) 
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())