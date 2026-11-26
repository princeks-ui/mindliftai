
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.services.auth_service import AuthService, RegistrationError


TEST_USER_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


@pytest.fixture
def fake_session():
    return object()


@pytest.fixture
def fake_user():
    return SimpleNamespace(
        id=TEST_USER_ID,
        email="prince@example.com",
        role=SimpleNamespace(value="student"),
        is_active=True,
        is_verified=False,
        profile=SimpleNamespace(
            full_name="Prince Kumar Singh"
        ),
    )


@pytest.fixture
def api_client(fake_session, fake_user):
    app.dependency_overrides[get_db] = lambda: fake_session
    app.dependency_overrides[get_current_user] = lambda: fake_user

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


class TestRegisterEndpoint:

    def test_register_success(
        self,
        api_client,
        fake_session,
        fake_user,
        monkeypatch,
    ):
        mock_service = AsyncMock(
            return_value=(
                fake_user,
                "test-verification-token",
            )
        )

        mock_email = AsyncMock()

        monkeypatch.setattr(
            AuthService,
            "register_user",
            mock_service,
        )

        monkeypatch.setattr(
            "app.api.v1.endpoints.auth.EmailService.send_verification_email",
            mock_email,
        )

        response = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Prince Kumar Singh",
                "email": "prince@example.com",
                "password": "SecurePass123!",
                "consent_accepted": True,
            },
        )

        assert response.status_code == 201

        assert response.json() == {
            "id": str(TEST_USER_ID),
            "email": "prince@example.com",
            "full_name": "Prince Kumar Singh",
            "role": "student",
            "is_active": True,
            "is_verified": False,
        }

        mock_service.assert_awaited_once()

        args = mock_service.await_args.args

        assert args[0] is fake_session
        assert args[1].email == "prince@example.com"
        assert args[1].full_name == "Prince Kumar Singh"
        assert args[1].consent_accepted is True

        mock_email.assert_awaited_once()

    def test_register_duplicate_email(
        self,
        api_client,
        monkeypatch,
    ):
        mock_service = AsyncMock(
            side_effect=RegistrationError(
                "Email already registered."
            )
        )

        monkeypatch.setattr(
            AuthService,
            "register_user",
            mock_service,
        )

        response = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Prince Singh",
                "email": "prince@example.com",
                "password": "SecurePass123!",
                "consent_accepted": True,
            },
        )

        assert response.status_code == 409
        assert response.json()["detail"] == "Email already registered."

        mock_service.assert_awaited_once()

    def test_register_rejects_weak_password(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Prince Singh",
                "email": "prince@example.com",
                "password": "weakpassword",
                "consent_accepted": True,
            },
        )

        assert response.status_code == 422

    def test_register_rejects_invalid_email(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Prince Singh",
                "email": "invalid-email",
                "password": "SecurePass123!",
                "consent_accepted": True,
            },
        )

        assert response.status_code == 422

    def test_register_rejects_extra_fields(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Prince Singh",
                "email": "prince@example.com",
                "password": "SecurePass123!",
                "consent_accepted": True,
                "role": "admin",
            },
        )

        assert response.status_code == 422


class TestLoginEndpoint:

    def test_login_success(
        self,
        api_client,
        fake_session,
        fake_user,
        monkeypatch,
    ):
        mock_authenticate = AsyncMock(return_value=fake_user)

        def mock_token(**kwargs):
            return "test-access-token"

        monkeypatch.setattr(
            AuthService,
            "authenticate_user",
            mock_authenticate,
        )

        monkeypatch.setattr(
            "app.api.v1.endpoints.auth.create_access_token",
            mock_token,
        )

        response = api_client.post(
            "/api/v1/auth/login",
            json={
                "email": "prince@example.com",
                "password": "SecurePass123!",
            },
        )

        assert response.status_code == 200

        assert response.json() == {
            "access_token": "test-access-token",
            "token_type": "bearer",
        }

        mock_authenticate.assert_awaited_once_with(
            fake_session,
            email="prince@example.com",
            password="SecurePass123!",
        )

    def test_login_invalid_credentials(
        self,
        api_client,
        monkeypatch,
    ):
        mock_authenticate = AsyncMock(return_value=None)

        monkeypatch.setattr(
            AuthService,
            "authenticate_user",
            mock_authenticate,
        )

        response = api_client.post(
            "/api/v1/auth/login",
            json={
                "email": "prince@example.com",
                "password": "WrongPassword123!",
            },
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."
        assert response.headers["www-authenticate"] == "Bearer"

    def test_login_rejects_invalid_email(self, api_client):
        response = api_client.post(
            "/api/v1/auth/login",
            json={
                "email": "invalid-email",
                "password": "SecurePass123!",
            },
        )

        assert response.status_code == 422

    def test_login_rejects_empty_password(self, api_client):
        response = api_client.post(
            "/api/v1/auth/login",
            json={
                "email": "prince@example.com",
                "password": "",
            },
        )

        assert response.status_code == 422


class TestGetMeEndpoint:

    def test_get_me_success(
        self,
        api_client,
        fake_user,
    ):
        response = api_client.get("/api/v1/auth/me")

        assert response.status_code == 200

        assert response.json() == {
            "id": str(TEST_USER_ID),
            "email": "prince@example.com",
            "full_name": "Prince Kumar Singh",
            "role": "student",
            "is_active": True,
            "is_verified": False,
        }

    def test_get_me_without_profile(
        self,
        api_client,
        fake_user,
    ):
        fake_user.profile = None

        response = api_client.get("/api/v1/auth/me")

        assert response.status_code == 200
        assert response.json()["full_name"] == ""
