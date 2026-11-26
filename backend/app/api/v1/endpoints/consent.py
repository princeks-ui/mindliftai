from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.consent import ConsentResponse, ConsentType
from app.services.consent_service import ConsentService


router = APIRouter(
    prefix="/consents",
    tags=["Consent Management"],
)


@router.get(
    "",
    response_model=list[ConsentResponse],
    status_code=status.HTTP_200_OK,
)
async def get_consents(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[ConsentResponse]:
    """
    Return the authenticated user's current consent status.
    """

    return await ConsentService.get_current_consents(
        session,
        user_id=current_user.id,
    )


@router.put(
    "/{consent_type}",
    response_model=ConsentResponse,
    status_code=status.HTTP_200_OK,
)
async def grant_consent(
    consent_type: ConsentType,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ConsentResponse:
    """
    Grant consent for a specific MindLift AI feature.
    """

    return await ConsentService.grant_consent(
        session,
        user_id=current_user.id,
        consent_type=consent_type,
    )


@router.delete(
    "/{consent_type}",
    response_model=ConsentResponse,
    status_code=status.HTTP_200_OK,
)
async def revoke_consent(
    consent_type: ConsentType,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ConsentResponse:
    """
    Revoke consent for a specific MindLift AI feature.
    """

    return await ConsentService.revoke_consent(
        session,
        user_id=current_user.id,
        consent_type=consent_type,
    )