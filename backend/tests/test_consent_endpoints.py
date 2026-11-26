
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints.consent import router
from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.consent import ConsentType


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    user = SimpleNamespace(id=uuid4())

    async def override_current_user():
        return user

    async def override_get_db():
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client, user

    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/v1/consents"),
        ("put", "/api/v1/consents/wellness_assessment"),
        ("delete", "/api/v1/consents/wellness_assessment"),
    ],
)
def test_consent_endpoints_success(client, method, path):
    test_client, user = client

    consent = SimpleNamespace(
        id=uuid4(),
        user_id=user.id,
        consent_type=ConsentType.WELLNESS_ASSESSMENT,
        is_granted=True,
        policy_version="1.0",
        granted_at=None,
        revoked_at=None,
        created_at="2026-11-07T10:00:00",
    )

    with (
        patch(
            "app.api.v1.endpoints.consent.ConsentService.get_current_consents",
            new_callable=AsyncMock,
            return_value=[consent],
        ) as get_mock,
        patch(
            "app.api.v1.endpoints.consent.ConsentService.grant_consent",
            new_callable=AsyncMock,
            return_value=consent,
        ) as grant_mock,
        patch(
            "app.api.v1.endpoints.consent.ConsentService.revoke_consent",
            new_callable=AsyncMock,
            return_value=consent,
        ) as revoke_mock,
    ):
        response = getattr(test_client, method)(path)

    assert response.status_code == 200

    if method == "get":
        get_mock.assert_awaited_once()
    elif method == "put":
        grant_mock.assert_awaited_once()
    else:
        revoke_mock.assert_awaited_once()
