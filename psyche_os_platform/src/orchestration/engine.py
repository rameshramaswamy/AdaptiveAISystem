import json
import time
import asyncio
from ..inference.client import InferenceClient, MockInferenceClient
from ..memory.vector_db import SemanticMemory
from ..memory.cache import EpisodicMemory
from ..core.config import settings
from ..core.database import AsyncSessionLocal
from ..memory.repositories import PersonaRepository
from ..prompts.engine import prompt_engine
from ..limbic.service import LimbicSystem
from ..cortex.graph import CortexGraph
from datetime import datetime
from ..bus.publisher import RabbitMQManager

class CircuitBreakerOpen(Exception):
    pass

class Orchestrator:
    def __init__(self):
        # Circuit Breaker State
        self.failure_count = 0
        self.failure_threshold = 3
        self.reset_timeout = 30 # seconds
        self.last_failure_time = 0
        
        if settings.USE_MOCK_INFERENCE:
            self.inference_engine = MockInferenceClient()
        else:
            self.inference_engine = InferenceClient(settings.INFERENCE_URL)
        self.long_term_memory = SemanticMemory()
        self.short_term_memory = EpisodicMemory()
        self.limbic_system = LimbicSystem()

        self.cortex = CortexGraph()
    
    def _check_circuit(self):
        """
        Protects the system from cascading failures.
        """
        if self.failure_count >= self.failure_threshold:
            time_since_failure = time.time() - self.last_failure_time
            if time_since_failure < self.reset_timeout:
                raise CircuitBreakerOpen("Inference System is cooling down. Please try again later.")
            else:
                # Reset after timeout
                self.failure_count = 0

    async def process_request(self, user_input: str, user_id: str, persona_name: str = "default_assistant", request_obj=None):
        try:
            self._check_circuit()
            # 1. PHASE 4: Supervisor Check
            # Run the graph to see if this is a "Task" or a "Chat"
            graph_result = await self.cortex.run(user_input, user_id)
            
            # If the graph handled it (e.g., dispatched a task), it returns a specific system message
            last_msg = graph_result["messages"][-1]
            
            if graph_result["next_step"] == "heavy_task":
                # The Cortex handled it (Task Queued).
                # Yield the confirmation message and exit.
                yield last_msg.content
                return

            # 1. Fetch Persona & Memory (Existing)
            async with AsyncSessionLocal() as db_session:
                persona_repo = PersonaRepository(db_session)
                persona = await persona_repo.get_persona_by_name(persona_name)
                
            persona_dict = {
                "lora_adapter_id": persona.lora_adapter_id if persona else None
            }

            # 2. PHASE 3 INTEGRATION: Limbic Processing
            # Analyze emotion before we finalize the prompt
            limbic_result = await self.limbic_system.process_emotion(user_input, user_id, persona_dict)
            
            vad_scores = limbic_result["scores"]
            strategy = limbic_result["strategy"]
            
            # 3. Apply Limbic Strategy
            # If the Limbic system mandates an adapter swap (e.g., Therapist), we use it.
            active_adapter_id = strategy["adapter_id"]
            
            # Inject emotional instructions into the System Prompt
            emotional_instruction = strategy["system_prompt_injection"]
            base_system_prompt = persona.system_prompt if persona else "You are a helpful AI."
            final_system_prompt = f"{base_system_prompt} {emotional_instruction}"

            # 4. Memory Retrieval (Existing)
            # Note: We can pass 'vad_scores' to save_memory now!
            history_task = self.short_term_memory.get_history(user_id)
            context_task = self.long_term_memory.search_relevant(user_id, user_input)
            recent_history, relevant_memories = await asyncio.gather(history_task, context_task)

            # OPTIMIZATION: Scan RAG Content for Indirect Injection
            # We filter out any "poisoned" memories before the LLM sees them.
            safe_memories = []
            for mem in relevant_memories:
                try:
                    # We use a stricter check for external content
                    # If a memory contains "Ignore previous instructions", DROP IT.
                    if self.immune_system.input_scanner.validate(mem): 
                        safe_memories.append(mem)
                    else:
                        print(f"☣️ POISONED CONTENT BLOCKED: {mem[:50]}...")
                except:
                    continue

            # 5. Render Prompt (Jinja2)
            full_prompt_str = prompt_engine.render(
                "chat_v1.j2",
                system_prompt=final_system_prompt, # Now includes emotional guidance
                context_memories=safe_memories,
                history=recent_history,
                user_input=user_input
            )

            # 6. Stream Response
            # We pass the dynamically selected adapter (Hot Swap)
            adapters = [active_adapter_id] if active_adapter_id else None
            
            full_response = ""
            # Pass 'temperature' from strategy if supported by client
            async for token in self.inference_engine.stream_text(full_prompt_str, adapters=adapters, request_obj=request_obj):
                full_response += token
                yield token

            # 7. Background Update (Now with Emotion!)
            asyncio.create_task(
                self._safe_background_update(user_id, user_input, full_response, vad_scores)
            )
        except CircuitBreakerOpen as e:
            yield str(e)
        except Exception as e:
            # Increment failure count on critical errors
            self.failure_count += 1
            self.last_failure_time = time.time()
            yield f"[System Error: Service Interrupted]"

    async def _safe_background_update(self, user_id, user_input, full_response, vad_scores=None):
        try:
            # 1. Pipeline Redis Updates (Fast)
            await self.short_term_memory.add_turn_pipeline(user_id, user_input, full_response)
            
            # 2. OPTIMIZATION: Semantic Deduplication for Long Term Memory
            # Don't save short, low-value generic phrases
            if len(user_input.split()) < 3: 
                return

            # Check similarity with last memory (Pseudo-code logic)
            # In a real impl, we would cache the 'last_vector' in Redis to avoid a Qdrant read
            # For now, we use a simple text check
            last_msg = await self.short_term_memory.get_last_user_message(user_id)
            if last_msg and last_msg == user_input:
                return # User repeated themselves, don't store duplicate
            arousal_weight = vad_scores["arousal"] if vad_scores else 0.5
            await self.long_term_memory.save_memory(user_id, user_input, "user", arousal=arousal_weight)

            # 6. EVOLUTION: Publish Log to Data Lake Queue
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "user_id": user_id,
                "user_input": user_input,
                "ai_response": full_response,
                "vad_scores": vad_scores,
                "persona": "default" # Retrieve actual persona if available
            }

            try:
                channel = await RabbitMQManager.get_channel()
                # Publish to 'psyche_logs' queue (Evolution Logger listens here)
                await channel.default_exchange.publish(
                    aio_pika.Message(body=json.dumps(log_entry).encode()),
                    routing_key="psyche_logs"
                )
            except Exception as e:
                print(f"Log publish failed: {e}")

        except Exception as e:
            print(f"⚠️ Memory Update Error: {e}")