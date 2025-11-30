import redis.asyncio as redis
import json
from ..core.config import settings
import tiktoken
class EpisodicMemory:
    _pool = None

    def __init__(self):
        if EpisodicMemory._pool is None:
            EpisodicMemory._pool = redis.ConnectionPool.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=50, # Don't allow more than 50 concurrent redis links
                socket_keepalive=True,
                socket_timeout=5.0
            )
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        self.max_context_tokens = 2000 # Leave room for new generation

    async def add_turn(self, user_id: str, role: str, content: str):
        key = f"chat_history:{user_id}"
        message = {"role": role, "content": content}
        
        # OPTIMIZATION: Pipeline executes multiple commands in one network hop
        async with self.redis.pipeline(transaction=True) as pipe:
            await pipe.rpush(key, json.dumps(message))
            # Trim strictly to prevent memory leaks, keep last 50 strictly
            await pipe.ltrim(key, -50, -1) 
            # Set generic TTL so inactive conversations expire after 24h (Saving RAM)
            await pipe.expire(key, 86400) 
            await pipe.execute()

    def _count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))

    async def get_history(self, user_id: str) -> list:
        """
        Returns history that fits within the token budget.
        """
        key = f"chat_history:{user_id}"
        # Fetch last 20 messages
        raw_history = await self.redis.lrange(key, 0, -1)
        history = [json.loads(msg) for msg in raw_history]
        
        if not history:
            return []

        # OPTIMIZATION: Smart Truncation from the tail (newest) backwards
        current_tokens = 0
        valid_history = []
        
        # Process from newest to oldest
        for msg in reversed(history):
            msg_tokens = self._count_tokens(msg["content"])
            if current_tokens + msg_tokens > self.max_context_tokens:
                break
            
            valid_history.insert(0, msg) # Prepend to list to maintain order
            current_tokens += msg_tokens
            
        return valid_history