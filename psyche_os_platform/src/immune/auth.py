import time
import jwt
from fastapi import Request, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ..core.config import settings
from ..memory.cache import EpisodicMemory

security = HTTPBearer()

# Simple in-memory rate limiter (Use Redis in production)
# Dictionary: { user_id: { "tokens": 10, "last_refill": timestamp } }
RATE_LIMIT_STORE = {}
RATE_LIMIT_CAPACITY = 10
REFILL_RATE = 1.0 # tokens per second

def verify_jwt(credentials: HTTPAuthorizationCredentials = Security(security)):
    """
    Decodes and validates JWT token.
    """
    token = credentials.credentials
    try:
        # In production, retrieve SECRET_KEY from env
        payload = jwt.decode(token, "secret-key-dev", algorithms=["HS256"])
        return payload["sub"] # Returns user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

class DistributedRateLimiter:
    def __init__(self):
        # Re-use the Redis pool from Phase 2
        self.redis = EpisodicMemory().redis 
        self.window = 60 # seconds
        self.limit = 20  # requests per window

    async def check_limit(self, user_id: str):
        key = f"rate_limit:{user_id}"
        
        # OPTIMIZATION: Pipeline for atomicity
        async with self.redis.pipeline(transaction=True) as pipe:
            await pipe.incr(key)
            await pipe.ttl(key)
            results = await pipe.execute()
            
        current_count = results[0]
        ttl = results[1]
        
        # Set expiry on first request
        if ttl == -1:
            await self.redis.expire(key, self.window)
            
        if current_count > self.limit:
            raise HTTPException(
                status_code=429, 
                detail=f"Rate limit exceeded. Try again in {ttl} seconds."
            )