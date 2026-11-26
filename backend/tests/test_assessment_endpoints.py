
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.main import app
from app.models.assessment import AssessmentStatus
from app.services.assessment_service import (
    AssessmentConsentRequiredError,
    AssessmentService,
    AssessmentSubmissionError,
)


# ---------------------------------------------------------
# TEST HELPERS
# ---------------------------------------------------------

NOW = datetime.now(timezone.utc)


def make_assessment(**overrides):
    data = {
        "id": uuid4(),
        "assessment_type": "student_wellbeing",
        "status": AssessmentStatus.IN_PROGRESS,
        "total_score": None,
        "completed_at": None,
        "created_at": NOW,
        "updated_at": NOW,
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def make_question(order=1):
    return SimpleNamespace(
        id=uuid4(),
        assessment_type="student_wellbeing",
        question_text=f"WHO-5 question {order}",
        question_order=order,
        min_score=0,
        max_score=5,
        is_required=True,
        is_active=True,
    )


def make_answer(question_order=1):
    question = make_question(question_order)

    return SimpleNamespace(
        id=uuid4(),
        question_id=question.id,
        question=question,
        question_text=question.question_text,
        question_order=question_order,
        answer_score=4,
        answered_at=NOW,
    )


def make_user():
    return SimpleNamespace(id=uuid4())


class FakeScalars:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


class FakeExecuteResult:
    def __init__(self, items=None, scalar=None):
        self.items = items or []
        self.scalar = scalar

    def scalars(self):
        return FakeScalars(self.items)

    def scalar_one_or_none(self):
        return self.scalar


# ---------------------------------------------------------
# CLIENT FIXTURE
# ---------------------------------------------------------

@pytest.fixture
def api_client():
    fake_session = SimpleNamespace(
        execute=AsyncMock()
    )

    user = make_user()

    async def override_get_db():
        yield fake_session

    async def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    with TestClient(app) as client:
        yield client, fake_session, user

    app.dependency_overrides.clear()


# ---------------------------------------------------------
# QUESTIONS ENDPOINT
# ---------------------------------------------------------

def test_questions_endpoint_returns_five_questions(api_client):
    client, session, _ = api_client

    questions = [
        make_question(i)
        for i in range(1, 6)
    ]

    session.execute.return_value = FakeExecuteResult(
        items=questions
    )

    response = client.get(
        "/api/v1/assessments/questions"
    )

    assert response.status_code == 200
    assert len(response.json()) == 5
    assert response.json()[0]["question_order"] == 1
    assert response.json()[4]["question_order"] == 5


def test_questions_endpoint_returns_503_when_questions_missing(
    api_client,
):
    client, session, _ = api_client

    session.execute.return_value = FakeExecuteResult(
        items=[make_question(i) for i in range(1, 5)]
)

    response = client.get(
        "/api/v1/assessments/questions"
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The WHO-5 questionnaire is not configured correctly."
    )


# ---------------------------------------------------------
# CREATE ASSESSMENT ENDPOINT
# ---------------------------------------------------------

def test_create_assessment_success(api_client, monkeypatch):
    client, _, user = api_client

    assessment = make_assessment()

    create_mock = AsyncMock(return_value=assessment)

    monkeypatch.setattr(
        AssessmentService,
        "create_assessment",
        create_mock,
    )

    response = client.post(
        "/api/v1/assessments",
        json={
            "assessment_type": "student_wellbeing"
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == str(assessment.id)
    assert response.json()["status"] == "in_progress"

    create_mock.assert_awaited_once()
    assert create_mock.await_args.kwargs["user_id"] == user.id


def test_create_assessment_without_consent_returns_403(
    api_client,
    monkeypatch,
):
    client, _, _ = api_client

    create_mock = AsyncMock(
        side_effect=AssessmentConsentRequiredError(
            "Active wellness assessment consent is required."
        )
    )

    monkeypatch.setattr(
        AssessmentService,
        "create_assessment",
        create_mock,
    )

    response = client.post(
        "/api/v1/assessments",
        json={
            "assessment_type": "student_wellbeing"
        },
    )

    assert response.status_code == 403
    assert "consent" in response.json()["detail"].lower()


def test_create_assessment_rejects_invalid_body(api_client):
    client, _, _ = api_client

    response = client.post(
        "/api/v1/assessments",
        json={
            "assessment_type": "invalid_type"
        },
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# ASSESSMENT HISTORY ENDPOINT
# ---------------------------------------------------------

def test_list_assessments_success(api_client, monkeypatch):
    client, _, user = api_client

    assessments = [
        make_assessment(),
        make_assessment(),
    ]

    list_mock = AsyncMock(
        return_value=(assessments, 2)
    )

    monkeypatch.setattr(
        AssessmentService,
        "list_assessments",
        list_mock,
    )

    response = client.get(
        "/api/v1/assessments?limit=5&offset=0"
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 2
    assert body["total"] == 2
    assert body["limit"] == 5
    assert body["offset"] == 0

    list_mock.assert_awaited_once_with(
        list_mock.await_args.args[0],
        user_id=user.id,
        limit=5,
        offset=0,
    )


def test_list_assessments_rejects_invalid_limit(api_client):
    client, _, _ = api_client

    response = client.get(
        "/api/v1/assessments?limit=101"
    )

    assert response.status_code == 422


def test_list_assessments_rejects_negative_offset(api_client):
    client, _, _ = api_client

    response = client.get(
        "/api/v1/assessments?offset=-1"
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# SUBMIT ANSWERS ENDPOINT
# ---------------------------------------------------------

def make_submission_body():
    return {
        "answers": [
            {
                "question_id": str(uuid4()),
                "answer_score": score,
            }
            for score in range(1, 6)
        ]
    }


def test_submit_assessment_answers_success(
    api_client,
    monkeypatch,
):
    client, _, _ = api_client

    assessment_id = uuid4()

    submission = SimpleNamespace(
        assessment_id=assessment_id,
        status=AssessmentStatus.COMPLETED,
        total_score=20,
        percentage_score=80,
        completed_at=NOW,
    )

    submit_mock = AsyncMock(
        return_value=submission
    )

    monkeypatch.setattr(
        AssessmentService,
        "submit_answers",
        submit_mock,
    )

    response = client.post(
        f"/api/v1/assessments/{assessment_id}/answers",
        json=make_submission_body(),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["assessment_id"] == str(assessment_id)
    assert body["status"] == "completed"
    assert body["total_score"] == 20
    assert body["percentage_score"] == 80


def test_submit_answers_returns_404_for_missing_assessment(
    api_client,
    monkeypatch,
):
    client, _, _ = api_client

    submit_mock = AsyncMock(
        side_effect=AssessmentSubmissionError(
            "Assessment not found."
        )
    )

    monkeypatch.setattr(
        AssessmentService,
        "submit_answers",
        submit_mock,
    )

    response = client.post(
        f"/api/v1/assessments/{uuid4()}/answers",
        json=make_submission_body(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Assessment not found."


def test_submit_answers_returns_409_for_conflict(
    api_client,
    monkeypatch,
):
    client, _, _ = api_client

    submit_mock = AsyncMock(
        side_effect=AssessmentSubmissionError(
            "Assessment has already been completed."
        )
    )

    monkeypatch.setattr(
        AssessmentService,
        "submit_answers",
        submit_mock,
    )

    response = client.post(
        f"/api/v1/assessments/{uuid4()}/answers",
        json=make_submission_body(),
    )

    assert response.status_code == 409


def test_submit_answers_rejects_duplicate_question_ids(
    api_client,
):
    client, _, _ = api_client

    duplicate_id = str(uuid4())

    body = {
        "answers": [
            {
                "question_id": duplicate_id,
                "answer_score": 3,
            }
            for _ in range(5)
        ]
    }

    response = client.post(
        f"/api/v1/assessments/{uuid4()}/answers",
        json=body,
    )

    assert response.status_code == 422


def test_submit_answers_rejects_score_above_five(api_client):
    client, _, _ = api_client

    body = make_submission_body()
    body["answers"][0]["answer_score"] = 6

    response = client.post(
        f"/api/v1/assessments/{uuid4()}/answers",
        json=body,
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# ASSESSMENT DETAILS ENDPOINT
# ---------------------------------------------------------

def test_get_assessment_details_success(api_client):
    client, session, _ = api_client

    assessment = make_assessment(
        status=AssessmentStatus.COMPLETED,
        total_score=20,
        completed_at=NOW,
    )

    # Intentionally unordered to verify endpoint sorting.
    assessment.answers = [
        make_answer(3),
        make_answer(1),
        make_answer(2),
    ]

    session.execute.return_value = FakeExecuteResult(
        scalar=assessment
    )

    response = client.get(
        f"/api/v1/assessments/{assessment.id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"] == str(assessment.id)
    assert body["total_score"] == 20

    orders = [
        answer["question_order"]
        for answer in body["answers"]
    ]

    assert orders == [1, 2, 3]


def test_get_assessment_details_returns_404(api_client):
    client, session, _ = api_client

    session.execute.return_value = FakeExecuteResult(
        scalar=None
    )

    response = client.get(
        f"/api/v1/assessments/{uuid4()}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Assessment not found."


# ---------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------

def test_questions_endpoint_requires_authentication():
    async def override_get_db():
        yield SimpleNamespace()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/assessments/questions"
            )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------
# ROUTE REGISTRATION AND ENUM
# ---------------------------------------------------------

def test_assessment_status_values():
    assert AssessmentStatus.IN_PROGRESS.value == "in_progress"
    assert AssessmentStatus.COMPLETED.value == "completed"
    assert AssessmentStatus.EXPIRED.value == "expired"


def test_assessment_routes_are_registered():
    paths = app.openapi()["paths"]

    assert "/api/v1/assessments/questions" in paths
    assert "/api/v1/assessments" in paths
    assert "/api/v1/assessments/{assessment_id}/answers" in paths
    assert "/api/v1/assessments/{assessment_id}" in paths

    assert "get" in paths["/api/v1/assessments/questions"]
    assert "post" in paths["/api/v1/assessments"]
    assert "get" in paths["/api/v1/assessments"]
    assert "post" in paths[
        "/api/v1/assessments/{assessment_id}/answers"
    ]
    assert "get" in paths[
        "/api/v1/assessments/{assessment_id}"
    ]
