from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileResponse(BaseModel):
    """Public student profile representation."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    full_name: str
    university_name: str | None
    course: str | None
    year_of_study: int | None


class ProfileUpdateRequest(BaseModel):
    """Validated payload for updating a student profile."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    university_name: str | None = Field(
        default=None,
        max_length=200,
    )

    course: str | None = Field(
        default=None,
        max_length=150,
    )

    year_of_study: int | None = Field(
        default=None,
        ge=1,
        le=10,
    )

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        if not any(character.isalpha() for character in value):
            raise ValueError(
                "Full name must contain alphabetic characters."
            )

        return value