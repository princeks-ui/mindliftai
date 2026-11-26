
from types import SimpleNamespace
from uuid import UUID
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.services.profile_service import (
    ProfileNotFoundError,
    ProfileService,
)


TEST_USER_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


@pytest.fixture
def api_client():
    fake_user = SimpleNamespace(id=TEST_USER_ID)
    fake_session = object()

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_db] = lambda: fake_session

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


def make_profile(
    full_name="Prince Kumar Singh",
    university_name="Gautam Buddha University",
    course="B.Tech Computer Science Engineering",
    year_of_study=4,
):
    return SimpleNamespace(
        full_name=full_name,
        university_name=university_name,
        course=course,
        year_of_study=year_of_study,
    )


class TestGetProfile:

    def test_get_profile_success(self, api_client, monkeypatch):
        expected_profile = make_profile()

        mock_service = AsyncMock(return_value=expected_profile)

        monkeypatch.setattr(
            ProfileService,
            "get_profile",
            mock_service,
        )

        response = api_client.get("/api/v1/profile")

        assert response.status_code == 200
        assert response.json() == {
            "full_name": "Prince Kumar Singh",
            "university_name": "Gautam Buddha University",
            "course": "B.Tech Computer Science Engineering",
            "year_of_study": 4,
        }

        mock_service.assert_awaited_once()
        assert mock_service.await_args.kwargs["user_id"] == TEST_USER_ID

    def test_get_profile_not_found(self, api_client, monkeypatch):
        mock_service = AsyncMock(
            side_effect=ProfileNotFoundError("Profile not found.")
        )

        monkeypatch.setattr(
            ProfileService,
            "get_profile",
            mock_service,
        )

        response = api_client.get("/api/v1/profile")

        assert response.status_code == 404
        assert response.json()["detail"] == "Profile not found."


class TestUpdateProfile:

    def test_update_profile_success(self, api_client, monkeypatch):
        updated_profile = make_profile(
            full_name="Prince Singh",
            university_name="Gautam Buddha University",
            course="Computer Science",
            year_of_study=4,
        )

        mock_service = AsyncMock(return_value=updated_profile)

        monkeypatch.setattr(
            ProfileService,
            "update_profile",
            mock_service,
        )

        payload = {
            "full_name": "Prince Singh",
            "university_name": "Gautam Buddha University",
            "course": "Computer Science",
            "year_of_study": 4,
        }

        response = api_client.patch(
            "/api/v1/profile",
            json=payload,
        )

        assert response.status_code == 200
        assert response.json() == {
            "full_name": "Prince Singh",
            "university_name": "Gautam Buddha University",
            "course": "Computer Science",
            "year_of_study": 4,
        }

        mock_service.assert_awaited_once()

        call_kwargs = mock_service.await_args.kwargs

        assert call_kwargs["user_id"] == TEST_USER_ID
        assert call_kwargs["data"].full_name == "Prince Singh"
        assert call_kwargs["data"].course == "Computer Science"

    def test_update_profile_not_found(self, api_client, monkeypatch):
        mock_service = AsyncMock(
            side_effect=ProfileNotFoundError("Profile not found.")
        )

        monkeypatch.setattr(
            ProfileService,
            "update_profile",
            mock_service,
        )

        response = api_client.patch(
            "/api/v1/profile",
            json={"full_name": "Prince Singh"},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Profile not found."


class TestProfileValidation:

    def test_update_profile_rejects_short_name(self, api_client):
        response = api_client.patch(
            "/api/v1/profile",
            json={"full_name": "P"},
        )

        assert response.status_code == 422

    def test_update_profile_rejects_numeric_name(self, api_client):
        response = api_client.patch(
            "/api/v1/profile",
            json={"full_name": "123456"},
        )

        assert response.status_code == 422

    def test_update_profile_rejects_invalid_year(self, api_client):
        response = api_client.patch(
            "/api/v1/profile",
            json={"year_of_study": 11},
        )

        assert response.status_code == 422

    def test_update_profile_rejects_zero_year(self, api_client):
        response = api_client.patch(
            "/api/v1/profile",
            json={"year_of_study": 0},
        )

        assert response.status_code == 422

    def test_update_profile_rejects_extra_fields(self, api_client):
        response = api_client.patch(
            "/api/v1/profile",
            json={
                "full_name": "Prince Singh",
                "unknown_field": "not allowed",
            },
        )

        assert response.status_code == 422

    def test_update_profile_strips_whitespace(self, api_client, monkeypatch):
        mock_service = AsyncMock(
            return_value=make_profile(full_name="Prince Singh")
        )

        monkeypatch.setattr(
            ProfileService,
            "update_profile",
            mock_service,
        )

        response = api_client.patch(
            "/api/v1/profile",
            json={"full_name": "  Prince Singh  "},
        )

        assert response.status_code == 200
        assert response.json()["full_name"] == "Prince Singh"

        call_kwargs = mock_service.await_args.kwargs
        assert call_kwargs["data"].full_name == "Prince Singh"

def test_profile_update_accepts_none_full_name():
    from app.schemas.profile import ProfileUpdateRequest

    data = ProfileUpdateRequest(full_name=None)

    assert data.full_name is None