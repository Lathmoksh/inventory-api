"""Redis caching layer."""
import json
import pickle
from typing import Any, Optional
import redis.asyncio as redis
from app.core.config import get_settings
from app.core.logging import logger

class CacheManager:
    """Manages Redis caching operations."""

    def __init__(self):
        self.settings = get_settings()
        self._redis: Optional[redis.Redis] = None

    async def connect(self):
        """Establish Redis connection."""
        if self._redis is None:
            self._redis = await redis.from_url(
                self.settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=False
            )
            logger.info("Connected to Redis")

    async def disconnect(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None

    async def get(self, key: str) -> Optional[Any]:
        """Retrieve value from cache."""
        await self.connect()
        data = await self._redis.get(key)
        if data:
            return pickle.loads(data)
        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Store value in cache with TTL."""
        await self.connect()
        ttl = ttl or self.settings.CACHE_TTL_SECONDS
        serialized = pickle.dumps(value)
        await self._redis.setex(key, ttl, serialized)

    async def delete(self, key: str):
        """Remove key from cache."""
        await self.connect()
        await self._redis.delete(key)

    async def flush_domain(self, domain: str):
        """Clear all cache entries for a domain."""
        await self.connect()
        pattern = f"{domain}:*"
        keys = await self._redis.keys(pattern)
        if keys:
            await self._redis.delete(*keys)

cache_manager = CacheManager()
