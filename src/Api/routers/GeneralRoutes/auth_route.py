import logging

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from redis import asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from src.Api.rate_limit import rate_limit
from src.Api.Schemes.auth_schemes import (
    LogoutRequestModel,
    PasswordResetConfirmModel,
    PasswordResetRequestModel,
    UserLoginModel,
    UserSignUpModel,
)
from src.Api.utils import JWTHandler
from src.Controllers.auth_controller import AuthController
from src.Helpers.db_session import get_db_session
from src.Helpers.redis import get_redis_client

from ...dependencies import AccessTokenBearer, RefreshTokenBearer

logger = logging.getLogger("uvicorn.error")

auth_router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@auth_router.post("/sign-up", dependencies=[Depends(rate_limit("sign-up"))])
async def sign_up(user_data: UserSignUpModel, session: AsyncSession = Depends(get_db_session)):
    """Register a student, or claim an admin-provisioned account.

    Teacher and parent accounts must be provisioned by an admin first
    (pending record + one-time claim code); they cannot self-register.
    """
    result = await AuthController(session).signup_user(user_data)
    return JSONResponse(status_code=status.HTTP_201_CREATED, content=result)


@auth_router.post("/login", dependencies=[Depends(rate_limit("login"))])
async def login(login_data: UserLoginModel, session: AsyncSession = Depends(get_db_session)):
    """Authenticate by unique_id + password; returns access/refresh JWTs."""
    result = await AuthController(session).login_user(login_data.unique_id, login_data.password)
    return JSONResponse(status_code=status.HTTP_200_OK, content=result)


@auth_router.get("/verify-email")
async def verify_email(
    token: str = Query(..., description="Email verification token"),
    session: AsyncSession = Depends(get_db_session),
):
    result = await AuthController(session).verify_email(token)
    return JSONResponse(status_code=status.HTTP_200_OK, content=result)


@auth_router.post("/request-password-reset", dependencies=[Depends(rate_limit("password-reset"))])
async def request_password_reset(
    reset_data: PasswordResetRequestModel, session: AsyncSession = Depends(get_db_session)
):
    result = await AuthController(session).request_password_reset(reset_data.email)
    return JSONResponse(status_code=status.HTTP_200_OK, content=result)


@auth_router.post("/confirm-password-reset", dependencies=[Depends(rate_limit("password-reset"))])
async def confirm_password_reset(
    reset_data: PasswordResetConfirmModel, session: AsyncSession = Depends(get_db_session)
):
    result = await AuthController(session).confirm_password_reset(
        token=reset_data.token,
        new_password=reset_data.new_password,
        confirm_password=reset_data.confirm_password,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=result)


async def _revoke(token_details: dict, refresh_token, redis_client) -> JSONResponse:
    try:
        await JWTHandler.add_jti_to_blocklist(
            jti=token_details["jti"],
            redis_client=redis_client,
            ttl_seconds=JWTHandler.remaining_ttl(token_details),
        )
        if refresh_token:
            refresh_data = JWTHandler.decode_token(refresh_token)
            # Only revoke a genuine refresh token for the same user.
            if (
                refresh_data
                and refresh_data.get("refresh")
                and refresh_data.get("jti")
                and refresh_data.get("user", {}).get("unique_id")
                == token_details.get("user", {}).get("unique_id")
            ):
                await JWTHandler.add_jti_to_blocklist(
                    jti=refresh_data["jti"],
                    redis_client=redis_client,
                    ttl_seconds=JWTHandler.remaining_ttl(refresh_data),
                )
        return JSONResponse(
            content={"message": "Logged Out Successfully"}, status_code=status.HTTP_200_OK
        )
    except Exception:
        logger.exception("Error logging out")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "Internal Server Error"},
        )


@auth_router.get("/logout")
async def revoke_token_get(
    token_details: dict = Depends(AccessTokenBearer()),
    redis_client: aioredis.Redis = Depends(get_redis_client),
):
    """Revoke the access token. Prefer POST /logout with the refresh
    token in the body so the refresh token is revoked too."""
    return await _revoke(token_details, None, redis_client)


@auth_router.post("/logout")
async def revoke_token(
    body: LogoutRequestModel = LogoutRequestModel(),
    token_details: dict = Depends(AccessTokenBearer()),
    redis_client: aioredis.Redis = Depends(get_redis_client),
):
    return await _revoke(token_details, body.refresh_token, redis_client)


@auth_router.get("/refresh_token")
async def get_new_access_token(token_details: dict = Depends(RefreshTokenBearer())):
    # decode_token already enforces exp; mint a fresh access token.
    new_access_token = JWTHandler.create_access_token(user_data=token_details["user"])
    return JSONResponse(content={"access_token": new_access_token})
