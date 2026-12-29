"""
Authentication utilities for JWT token handling.

This module provides utilities for creating, validating, and managing
JWT access and refresh tokens with proper security practices.
"""

import hashlib
import hmac
import logging
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from itsdangerous import URLSafeTimedSerializer
from redis import asyncio as aioredis

from src.Helpers.config import get_settings

settings = get_settings()


class JWTHandler:
    """
    JWT token handler with secure token generation and validation.
    """

    # Token types
    ACCESS_TOKEN = "access"
    REFRESH_TOKEN = "refresh"
    JTI_EXPIRY = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

    @staticmethod
    def create_access_token(user_data: dict, expiry: timedelta = None, refresh: bool = False):
        payload = {}
        now = datetime.now(timezone.utc)
        payload["user"] = user_data
        payload["iat"] = now
        if expiry is not None:
            lifetime = expiry
        elif refresh:
            lifetime = timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        else:
            lifetime = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        payload["exp"] = now + lifetime
        payload["jti"] = str(uuid.uuid4())
        payload["refresh"] = refresh

        token = jwt.encode(
            payload=payload, key=settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
        )

        return token

    @staticmethod
    def decode_token(token: str) -> dict:
        try:
            token_data = jwt.decode(
                jwt=token,
                key=settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM],
                options={"require": ["exp", "iat", "jti", "refresh", "user"]},
            )

            return token_data

        except jwt.PyJWTError as e:
            logging.exception(e)
            return None

    @staticmethod
    async def add_jti_to_blocklist(
        jti: str, redis_client: aioredis.Redis, ttl_seconds: int = None
    ) -> None:
        """Add JWT ID (JTI) to the blocklist in Redis until the token expires."""
        ttl = ttl_seconds if ttl_seconds is not None else JWTHandler.JTI_EXPIRY
        await redis_client.set(name=jti, value="", ex=max(1, int(ttl)))

    @staticmethod
    def remaining_ttl(token_data: dict) -> int:
        exp = token_data.get("exp") if isinstance(token_data, dict) else None
        if not exp:
            return JWTHandler.JTI_EXPIRY
        return max(1, int(exp - datetime.now(timezone.utc).timestamp()))

    @staticmethod
    async def is_token_in_blocklist(jti: str, redis_client: aioredis.Redis) -> bool:
        """
        Check if JWT ID (JTI) is in the blocklist.
        """
        jti = await redis_client.get(jti)

        return jti is not None


class PasswordHandler:
    """
    Secure password hashing and verification using bcrypt.
    """

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            Hashed password string
        """

        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes (bcrypt limit)")
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    @staticmethod
    def fingerprint(hashed_password: str) -> str:
        """Short fingerprint of the current password hash.

        Embedded in email-verification / password-reset tokens so a token
        stops working once the password changes (single use for resets).
        """
        return hmac.new(
            settings.JWT_SECRET.encode(), (hashed_password or "").encode(), hashlib.sha256
        ).hexdigest()[:32]

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.

        Args:
            password: Plain text password
            hashed_password: Previously hashed password

        Returns:
            True if password matches, False otherwise
        """
        if not password or not hashed_password:
            return False
        if len(password.encode("utf-8")) > 72:
            return False

        try:
            return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            return False


class TokenSerializer:
    """
    Utility for generating and validating time-sensitive tokens.
    """

    serializer = URLSafeTimedSerializer(secret_key=settings.JWT_SECRET, salt="email-configuration")

    @staticmethod
    def create_url_safe_token(data: dict):
        """Serialize a dict into a URLSafe token"""

        token = TokenSerializer.serializer.dumps(data)

        return token

    # Lifetimes promised in the emails themselves.
    EMAIL_VERIFICATION_MAX_AGE = 24 * 60 * 60
    PASSWORD_RESET_MAX_AGE = 60 * 60

    @staticmethod
    def decode_url_safe_token(token: str, max_age: int = None):
        """Deserialize a URLSafe token; expired/tampered tokens return None."""
        try:
            return TokenSerializer.serializer.loads(token, max_age=max_age)
        except Exception:
            logging.warning("Rejected invalid or expired email token")
            return None
