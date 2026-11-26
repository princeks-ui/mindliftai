from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints.emotion_results import router
from app.core.dependencies import get_current_user
from app.db.database import get_db


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    user = SimpleNamespace(id=uuid4())

    async def current_user():
        return user

    async def db():
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_db] = db
    with TestClient(app) as test_client:
        yield test_client, user
    app.dependency_overrides.clear()


def result(user_id, modality, data):
    return SimpleNamespace(
        id=uuid4(), user_id=user_id, modality=modality,
        result_data=data, model_name="test-model",
        created_at=datetime.now(timezone.utc),
    )


def test_save_facial_result(client):
    test_client, user = client
    saved = result(user.id, "facial", {"signals": {"mouthSmileLeft": 0.7}})
    with patch(
        "app.api.v1.endpoints.emotion_results.EmotionResultService.save",
        new_callable=AsyncMock, return_value=saved,
    ) as save:
        response = test_client.post(
            "/api/v1/emotion-results/facial",
            json={"signals": {"mouthSmileLeft": 0.7}},
        )
    assert response.status_code == 201
    assert response.json()["modality"] == "facial"
    assert response.json()["result_data"]["signals"]["mouthSmileLeft"] == 0.7
    assert save.await_args.kwargs["user_id"] == user.id


def test_save_voice_result(client):
    test_client, user = client
    saved = result(user.id, "voice", {"predictions": [{"label": "sad", "score": 0.8}]})
    with patch(
        "app.api.v1.endpoints.emotion_results.EmotionResultService.save",
        new_callable=AsyncMock, return_value=saved,
    ):
        response = test_client.post(
            "/api/v1/emotion-results/voice",
            json={"predictions": [{"label": "sad", "score": 0.8}]},
        )
    assert response.status_code == 201
    assert response.json()["modality"] == "voice"


def test_reject_out_of_range_facial_score(client):
    test_client, _ = client
    response = test_client.post(
        "/api/v1/emotion-results/facial",
        json={"signals": {"mouthSmileLeft": 1.5}},
    )
    assert response.status_code == 422


def test_reject_empty_voice_predictions(client):
    test_client, _ = client
    response = test_client.post(
        "/api/v1/emotion-results/voice", json={"predictions": []}
    )
    assert response.status_code == 422


def test_dashboard_returns_latest_results(client):
    test_client, user = client
    with patch(
        "app.api.v1.endpoints.emotion_results.EmotionResultService.dashboard",
        new_callable=AsyncMock,
        return_value={"facial": None, "voice": None},
    ) as dashboard:
        response = test_client.get("/api/v1/emotion-results/dashboard")
    assert response.status_code == 200
    assert response.json() == {"facial": None, "voice": None}
    dashboard.assert_awaited_once()
    assert dashboard.await_args.kwargs["user_id"] == user.id


def test_history_limit_is_bounded(client):
    test_client, _ = client
    response = test_client.get("/api/v1/emotion-results/history?limit=500")
    assert response.status_code == 422
