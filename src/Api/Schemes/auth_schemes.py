from typing import Optional

from pydantic import BaseModel, Field, field_validator

from src.Enums.user_type_enums import UserTypeEnum

# bcrypt only uses the first 72 bytes; cap characters well below that and
# validate the byte length so multibyte passwords cannot be truncated.
PASSWORD_MAX_LENGTH = 64


def _check_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return value


class UserSignUpModel(BaseModel):
    email: str = Field(..., example="user@example.com")
    password: str = Field(..., max_length=PASSWORD_MAX_LENGTH, min_length=6)
    confirm_password: str = Field(..., max_length=PASSWORD_MAX_LENGTH, min_length=6)
    first_name: str = Field(..., max_length=100, min_length=3, example="John")
    last_name: str = Field(..., max_length=100, min_length=3, example="Doe")
    user_unique_id: str = Field(..., example="22001")
    user_type: str = Field(
        ...,
        example=next(iter(UserTypeEnum)).value,
        description=f"One of: {[e.value for e in UserTypeEnum]}",
    )
    # One-time code issued by an admin with a provisioned (pending)
    # teacher/parent/student record. Required to claim such a record;
    # teacher and parent accounts cannot self-register without one.
    claim_code: Optional[str] = Field(None, max_length=128)

    @field_validator("password", "confirm_password")
    @classmethod
    def _password_bytes(cls, value: str) -> str:
        return _check_password_bytes(value)


class UserLoginModel(BaseModel):
    unique_id: str = Field(..., example="22001", description="User's unique identification")
    password: str = Field(..., max_length=PASSWORD_MAX_LENGTH, min_length=1)


class PasswordResetRequestModel(BaseModel):
    email: str = Field(
        ..., example="user@example.com", description="Email address to send reset link"
    )


class PasswordResetConfirmModel(BaseModel):
    token: str = Field(..., description="Password reset token from email")
    new_password: str = Field(..., max_length=PASSWORD_MAX_LENGTH, min_length=6)
    confirm_password: str = Field(..., max_length=PASSWORD_MAX_LENGTH, min_length=6)

    @field_validator("new_password", "confirm_password")
    @classmethod
    def _password_bytes(cls, value: str) -> str:
        return _check_password_bytes(value)


class LogoutRequestModel(BaseModel):
    # Optional: when supplied, the refresh token is revoked as well.
    refresh_token: Optional[str] = None
