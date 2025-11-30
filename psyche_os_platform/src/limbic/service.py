import asyncio
import json
from .classifier import VADClassifier
from .mapping import EmotionalMapper
from ..memory.cache import EpisodicMemory 

class LimbicSystem:
    def __init__(self):
        self.classifier = VADClassifier()
        self.mapper = EmotionalMapper()
        self.memory = EpisodicMemory()

    async def _get_emotional_state(self, user_id: str):
        """Fetch previous VAD state from Redis"""
        key = f"user_emotion:{user_id}"
        data = await self.memory.redis.get(key)
        if data:
            return json.loads(data)
        return {"valence": 0.5, "arousal": 0.5, "dominance": 0.5}
    
    async def _save_emotional_state(self, user_id: str, vad: dict):
        """Save VAD state with TTL"""
        key = f"user_emotion:{user_id}"
        await self.memory.redis.setex(key, 3600, json.dumps(vad)) # 1 hour memory

    def _calculate_inertia(self, old_vad, new_vad, alpha=0.7):
        """
        OPTMIZATION 3: Exponential Moving Average (EMA)
        alpha = weight of new emotion (0.7 means fast reaction, 0.3 means slow)
        """
        return {
            "valence": (old_vad["valence"] * (1-alpha)) + (new_vad["valence"] * alpha),
            "arousal": (old_vad["arousal"] * (1-alpha)) + (new_vad["arousal"] * alpha),
            "dominance": (old_vad["dominance"] * (1-alpha)) + (new_vad["dominance"] * alpha)
        }


    async def process_emotion(self, text: str, user_id: str, current_persona: dict = None):
        # 1. Prediction (Threaded)
        raw_vad = await asyncio.to_thread(self.classifier.predict, text)
        
        # 2. Retrieve History
        prev_vad = await self._get_emotional_state(user_id)
        
        # 3. Apply Inertia
        # We smooth the transition so the AI doesn't "snap" out of a persona too fast
        smoothed_vad = self._calculate_inertia(prev_vad, raw_vad)
        
        # 4. Save new state
        await self._save_emotional_state(user_id, smoothed_vad)

        # 5. Map Strategy based on SMOOTHED score
        strategy = self.mapper.get_strategy(smoothed_vad, current_persona)
        
        return {
            "scores": smoothed_vad, # Return the smoothed score to the brain
            "raw_scores": raw_vad,  # Keep raw for debug
            "strategy": strategy
        }