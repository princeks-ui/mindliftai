
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileUpdateRequest
from app.services.profile_service import (
    ProfileNotFoundError,
    ProfileService,
)


TEST_USER_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


@pytest.fixture
def fake_session():
    session = AsyncMock()
    return session


@pytest.fixture
def fake_profile():
    return SimpleNamespace(
        full_name="Prince Kumar Singh",
        university_name="Gautam Buddha University",
        course="B.Tech Computer Science Engineering",
        year_of_study=4,
    )


class TestGetProfile:

    @pytest.mark.asyncio
    async def test_get_profile_success(
        self,
        fake_session,
        fake_profile,
        monkeypatch,
    ):
        mock_repository = AsyncMock(return_value=fake_profile)

        monkeypatch.setattr(
            ProfileRepository,
            "get_by_user_id",
            mock_repository,
        )

        result = await ProfileService.get_profile(
            fake_session,
            user_id=TEST_USER_ID,
        )

        assert result is fake_profile

        mock_repository.assert_awaited_once_with(
            fake_session,
            TEST_USER_ID,
        )

    @pytest.mark.asyncio
    async def test_get_profile_not_found(
        self,
        fake_session,
        monkeypatch,
    ):
        mock_repository = AsyncMock(return_value=None)

        monkeypatch.setattr(
            ProfileRepository,
            "get_by_user_id",
            mock_repository,
        )

        with pytest.raises(
            ProfileNotFoundError,
            match="Student profile was not found.",
        ):
            await ProfileService.get_profile(
                fake_session,
                user_id=TEST_USER_ID,
            )

        mock_repository.assert_awaited_once_with(
            fake_session,
            TEST_USER_ID,
        )


class TestUpdateProfile:

    @pytest.mark.asyncio
    async def test_update_profile_not_found(
        self,
        fake_session,
        monkeypatch,
    ):
        mock_repository = AsyncMock(return_value=None)

        monkeypatch.setattr(
            ProfileRepository,
            "get_by_user_id",
            mock_repository,
        )

        data = ProfileUpdateRequest(
            full_name="Prince Singh"
        )

        with pytest.raises(
            ProfileNotFoundError,
            match="Student profile was not found.",
        ):
            await ProfileService.update_profile(
                fake_session,
                user_id=TEST_USER_ID,
                data=data,
            )

        mock_repository.assert_awaited_once_with(
            fake_session,
            TEST_USER_ID,
        )

        fake_session.commit.assert_not_awaited()
        fake_session.refresh.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_update_profile_empty_data(
        self,
        fake_session,
        fake_profile,
        monkeypatch,
    ):
        mock_repository = AsyncMock(return_value=fake_profile)

        monkeypatch.setattr(
            ProfileRepository,
            "get_by_user_id",
            mock_repository,
        )

        data = ProfileUpdateRequest()

        result = await ProfileService.update_profile(
            fake_session,
            user_id=TEST_USER_ID,
            data=data,
        )

        assert result is fake_profile

        fake_session.commit.assert_not_awaited()
        fake_session.refresh.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_update_profile_success(
        self,
        fake_session,
        fake_profile,
        monkeypatch,
    ):
        updated_profile = SimpleNamespace(
            full_name="Prince Singh",
            university_name="Gautam Buddha University",
            course="Computer Science",
            year_of_study=4,
        )

        mock_get = AsyncMock(return_value=fake_profile)
        mock_update = AsyncMock(return_value=updated_profile)

        monkeypatch.setattr(
            ProfileRepository,
            "get_by_user_id",
            mock_get,
        )

        monkeypatch.setattr(
            ProfileRepository,
            "update",
            mock_update,
        )

        data = ProfileUpdateRequest(
            full_name="Prince Singh",
            course="Computer Science",
        )

        result = await ProfileService.update_profile(
            fake_session,
            user_id=TEST_USER_ID,
            data=data,
        )

        assert result is updated_profile

        mock_get.assert_awaited_once_with(
            fake_session,
            TEST_USER_ID,
        )

        mock_update.assert_awaited_once_with(
            fake_session,
            fake_profile,
            full_name="Prince Singh",
            course="Computer Science",
        )

        fake_session.commit.assert_awaited_once()
        fake_session.refresh.assert_awaited_once_with(
            updated_profile
        )
