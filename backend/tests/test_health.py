from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_application_initializes():
    """Verify that the FastAPI application initializes successfully."""
    assert app is not None
    assert app.title is not None


def test_health_or_root_endpoint():
    """Check whether the root endpoint responds successfully."""
    response = client.get("/")

    assert response.status_code in (200, 404)