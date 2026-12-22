"""Supabase Auth access-token verification utilities.

Verifies Bearer JWTs issued by Supabase Auth (supports both legacy HS256 JWT secret
and modern asymmetric ES256/RS256 projects via the Supabase Auth /auth/v1/user endpoint).
"""

import hashlib
import logging
import threading
import time
from typing import Any

import httpx
import jwt

from app.config import get_settings

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 30.0
_CACHE_MAX_SIZE = 500
_token_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()


def _cache_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_cached_user(token: str) -> dict[str, Any] | None:
    key = _cache_key(token)
    now = time.monotonic()
    with _cache_lock:
        entry = _token_cache.get(key)
        if not entry:
            return None
        expires_at, data = entry
        if now >= expires_at:
            _token_cache.pop(key, None)
            return None
        return data


def _set_cached_user(token: str, data: dict[str, Any]) -> None:
    key = _cache_key(token)
    expires_at = time.monotonic() + _CACHE_TTL_SECONDS
    with _cache_lock:
        if len(_token_cache) >= _CACHE_MAX_SIZE:
            now = time.monotonic()
            expired = [k for k, (exp, _) in _token_cache.items() if now >= exp]
            for k in expired:
                _token_cache.pop(k, None)
            if len(_token_cache) >= _CACHE_MAX_SIZE:
                oldest_key = min(_token_cache, key=lambda k: _token_cache[k][0])
                _token_cache.pop(oldest_key, None)
        _token_cache[key] = (expires_at, data)


def verify_supabase_token(token: str) -> dict[str, Any]:
    """Validate a Supabase Auth access token and return normalized identity claims.

    Returns dict with keys:
      - sub: Supabase auth.users UUID string
      - email: lowercase email string
      - user_metadata: dict of user metadata set at signup/update
    Raises ValueError when the token is invalid, expired, or cannot be verified.
    """
    if not token or not isinstance(token, str):
        raise ValueError("Missing authentication token.")

    settings = get_settings()

    # 1. Fast local HS256 check when SUPABASE_JWT_SECRET is explicitly configured
    jwt_secret = settings.SUPABASE_JWT_SECRET.strip()
    if jwt_secret:
        try:
            payload = jwt.decode(
                token,
                jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
            sub = str(payload.get("sub") or "").strip()
            email = str(payload.get("email") or "").strip().lower()
            if sub:
                return {
                    "sub": sub,
                    "email": email,
                    "user_metadata": payload.get("user_metadata") or {},
                }
        except jwt.ExpiredSignatureError as exc:
            raise ValueError("Authentication token has expired.") from exc
        except jwt.PyJWTError:
            # Asymmetric ES256/RS256 projects fall through to /auth/v1/user
            pass

    # 2. Check short-lived in-memory cache for verified remote tokens
    cached = _get_cached_user(token)
    if cached is not None:
        return cached

    # 3. Verify directly against Supabase Auth API (works for HS256, ES256, and RS256)
    supabase_url = settings.SUPABASE_URL.strip().rstrip("/")
    supabase_key = settings.SUPABASE_ANON_KEY.strip()
    if not supabase_url or not supabase_key:
        logger.error("SUPABASE_URL or SUPABASE_ANON_KEY is not configured.")
        raise ValueError("Supabase Auth is not configured on the backend server.")

    try:
        response = httpx.get(
            f"{supabase_url}/auth/v1/user",
            headers={
                "Authorization": f"Bearer {token}",
                "apikey": supabase_key,
            },
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        logger.warning("Failed to contact Supabase Auth server: %s", exc)
        raise ValueError("Unable to verify session with Supabase Auth.") from exc

    if response.status_code != 200:
        raise ValueError("Invalid or expired Supabase authentication token.")

    data = response.json()
    sub = str(data.get("id") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    if not sub:
        raise ValueError("Supabase Auth returned an incomplete user identity.")

    identity = {
        "sub": sub,
        "email": email,
        "user_metadata": data.get("user_metadata") or {},
    }
    _set_cached_user(token, identity)
    return identity
