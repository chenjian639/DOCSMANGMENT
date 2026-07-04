"""
Redis cache utilities with anti-penetration and anti-stampede protection.

Anti-penetration: cache NULL marker for 60s when query returns empty.
Anti-stampede: use Redis SETNX lock so only one request rebuilds the cache.
"""
from typing import Optional, Any, Callable
import json
import time
from app.config import get_settings

settings = get_settings()

_redis_client = None


def get_redis():
    global _redis_client
    if _redis_client is None:
        try:
            import redis as redis_lib
            _redis_client = redis_lib.from_url(settings.redis_url, decode_responses=True)
        except Exception:
            _redis_client = None
    return _redis_client


def cache_get(key: str) -> Optional[str]:
    r = get_redis()
    if r is None:
        return None
    try:
        return r.get(key)
    except Exception:
        return None


def cache_set(key: str, value: str, ttl: int = 300) -> None:
    r = get_redis()
    if r is None:
        return
    try:
        r.setex(key, ttl, value)
    except Exception:
        pass


def cache_delete(key: str) -> None:
    r = get_redis()
    if r is None:
        return
    try:
        r.delete(key)
    except Exception:
        pass


def cache_delete_pattern(pattern: str) -> None:
    r = get_redis()
    if r is None:
        return
    try:
        for key in r.scan_iter(match=pattern):
            r.delete(key)
    except Exception:
        pass


NULL_MARKER = "__NULL__"


def cache_get_or_set(key: str, ttl: int, factory: Callable[[], Optional[str]]) -> Optional[str]:
    """
    Cache-aside pattern with anti-penetration.
    If factory returns None, cache NULL_MARKER for 60s to prevent repeated DB hits.
    """
    cached = cache_get(key)
    if cached is not None:
        return None if cached == NULL_MARKER else cached

    value = factory()
    if value is not None:
        cache_set(key, value, ttl)
    else:
        # Cache null marker to prevent cache penetration
        cache_set(key, NULL_MARKER, 60)
    return value


def cache_get_or_set_with_lock(
    key: str,
    lock_key: str,
    ttl: int,
    factory: Callable[[], Optional[str]],
    lock_ttl: int = 10,
) -> Optional[str]:
    """
    Cache-aside with stampede protection using Redis SETNX.
    Only one request acquires the rebuild lock; others spin-wait and retry cache.
    """
    cached = cache_get(key)
    if cached is not None:
        return None if cached == NULL_MARKER else cached

    r = get_redis()
    if r is None:
        return factory()

    # Try to acquire rebuild lock
    if r.setnx(lock_key, "1"):
        r.expire(lock_key, lock_ttl)
        try:
            value = factory()
            if value is not None:
                cache_set(key, value, ttl)
            else:
                cache_set(key, NULL_MARKER, 60)
            return value
        finally:
            r.delete(lock_key)
    else:
        # Another request is rebuilding — spin-wait for cache
        for _ in range(lock_ttl * 10):
            time.sleep(0.1)
            cached = cache_get(key)
            if cached is not None:
                return None if cached == NULL_MARKER else cached
        # Timeout fallback: call factory anyway
        return factory()
