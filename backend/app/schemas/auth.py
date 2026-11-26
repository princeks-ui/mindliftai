from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class RegisterRequest(BaseModel):
    """Validated payload for creating a new student account."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    full_name: str = Field(
        min_length=2,
        max_length=100,
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128,
    )
    consent_accepted: bool = Field(
        ...,
        description="User's explicit acceptance of the account and wellness consent policy.",
    )
    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        if not any(character.isalpha() for character in value):
            raise ValueError(
                "Full name must contain alphabetic characters."
            )
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not any(character.isupper() for character in value):
            raise ValueError(
                "Password must contain at least one uppercase letter."
            )

        if not any(character.islower() for character in value):
            raise ValueError(
                "Password must contain at least one lowercase letter."
            )

        if not any(character.isdigit() for character in value):
            raise ValueError(
                "Password must contain at least one number."
            )

        if not any(not character.isalnum() for character in value):
            raise ValueError(
                "Password must contain at least one special character."
            )

        return value


class LoginRequest(BaseModel):
    """Validated payload for user authentication."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128,
    )


class VerifyEmailRequest(BaseModel):
    """Payload for verifying an email address."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=20,
        max_length=256,
    )


class ResendVerificationRequest(BaseModel):
    """Validated payload for requesting a new verification email."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    email: EmailStr


class UserResponse(BaseModel):
    """Public representation of an authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_verified: bool


class TokenResponse(BaseModel):
    """Authentication token response."""

    access_token: str
    token_type: str = "bearer"
