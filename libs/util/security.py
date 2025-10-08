from __future__ import annotations
import os
import time
import jwt
from typing import Callable, Optional, Dict
from fastapi import Request, HTTPException
from functools import wraps

# Simple in-memory token bucket per client
_BUCKETS: Dict[str, Dict[str, float]] = {}

def rate_limit(key_fn: Callable[[Request], str], capacity: int = 60, refill_per_sec: float = 1.0):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            req: Request = kwargs.get("request") or args[0]
            key = key_fn(req)
            b = _BUCKETS.setdefault(key, {"tokens": float(capacity), "ts": time.time()})
            now = time.time()
            delta = now - b["ts"]
            b["tokens"] = min(float(capacity), b["tokens"] + delta * refill_per_sec)
            b["ts"] = now
            if b["tokens"] < 1.0:
                raise HTTPException(status_code=429, detail="Rate limit exceeded")
            b["tokens"] -= 1.0
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def verify_jwt(token: str, audience: Optional[str] = None) -> dict:
    pub_key = os.getenv("JWT_PUBLIC_KEY_PEM", "")
    if not pub_key:
        raise HTTPException(status_code=500, detail="JWT key not configured")
    try:
        return jwt.decode(token, pub_key, algorithms=["RS256"], audience=audience)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

def api_key_guard(header_name: str, key_env: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            req: Request = kwargs.get("request") or args[0]
            api_key = req.headers.get(header_name)
            expected = os.getenv(key_env)
            if not expected or api_key != expected:
                raise HTTPException(status_code=401, detail="Unauthorized")
            return await func(*args, **kwargs)
        return wrapper
    return decorator
