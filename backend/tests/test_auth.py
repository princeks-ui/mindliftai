from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_healthy_status():
    """Verify that the API health endpoint is working."""

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "mindlift-api"
    assert "version" in data


def test_auth_me_without_token_returns_unauthorized():
    """Verify that protected profile endpoint rejects unauthenticated requests."""

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_auth_me_with_invalid_token_returns_unauthorized():
    """Verify that an invalid JWT cannot access the protected profile endpoint."""

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid.test.token"
        },
    )

    assert response.status_code == 401
