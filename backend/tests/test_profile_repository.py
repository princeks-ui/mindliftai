
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest

from app.models.profile import Profile
from app.repositories.profile_repository import ProfileRepository


TEST_USER_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


@pytest.fixture
def fake_session():
    session = AsyncMock()
    session.add = Mock()
    return session


@pytest.fixture
def fake_profile():
    return SimpleNamespace(
        user_id=TEST_USER_ID,
        full_name="Prince Kumar Singh",
        university_name="Gautam Buddha University",
        course="B.Tech CSE",
        year_of_study=4,
    )


class TestGetProfileByUserId:

    @pytest.mark.asyncio
    async def test_get_by_user_id_success(
        self,
        fake_session,
        fake_profile,
    ):
        fake_result = SimpleNamespace(
            scalar_one_or_none=lambda: fake_profile
        )

        fake_session.execute.return_value = fake_result

        result = await ProfileRepository.get_by_user_id(
            fake_session,
            TEST_USER_ID,
        )

        assert result is fake_profile
        fake_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_user_id_not_found(
        self,
        fake_session,
    ):
        fake_result = SimpleNamespace(
            scalar_one_or_none=lambda: None
        )

        fake_session.execute.return_value = fake_result

        result = await ProfileRepository.get_by_user_id(
            fake_session,
            TEST_USER_ID,
        )

        assert result is None
        fake_session.execute.assert_awaited_once()


class TestCreateProfile:

    @pytest.mark.asyncio
    async def test_create_profile_success(
        self,
        fake_session,
        monkeypatch,
    ):
        created_profiles = []

        class FakeProfile:
            def __init__(self, **kwargs):
                self.user_id = kwargs["user_id"]
                self.full_name = kwargs["full_name"]
                created_profiles.append(self)

        monkeypatch.setattr(
            "app.repositories.profile_repository.Profile",
            FakeProfile,
        )

        result = await ProfileRepository.create(
            fake_session,
            user_id=TEST_USER_ID,
            full_name="Prince Kumar Singh",
        )

        assert isinstance(result, FakeProfile)
        assert result.user_id == TEST_USER_ID
        assert result.full_name == "Prince Kumar Singh"

        fake_session.add.assert_called_once_with(result)
        fake_session.flush.assert_awaited_once()


class TestUpdateProfile:

    @pytest.mark.asyncio
    async def test_update_all_profile_fields(
        self,
        fake_session,
        fake_profile,
    ):
        result = await ProfileRepository.update(
            fake_session,
            fake_profile,
            full_name="Prince Singh",
            university_name="Updated University",
            course="Computer Science",
            year_of_study=3,
        )

        assert result is fake_profile
        assert fake_profile.full_name == "Prince Singh"
        assert fake_profile.university_name == "Updated University"
        assert fake_profile.course == "Computer Science"
        assert fake_profile.year_of_study == 3

        fake_session.flush.assert_awaited_once()
        fake_session.refresh.assert_awaited_once_with(fake_profile)

    @pytest.mark.asyncio
    async def test_update_only_provided_fields(
        self,
        fake_session,
        fake_profile,
    ):
        original_university = fake_profile.university_name
        original_course = fake_profile.course
        original_year = fake_profile.year_of_study

        result = await ProfileRepository.update(
            fake_session,
            fake_profile,
            full_name="Prince Singh",
        )

        assert result is fake_profile
        assert fake_profile.full_name == "Prince Singh"

        assert fake_profile.university_name == original_university
        assert fake_profile.course == original_course
        assert fake_profile.year_of_study == original_year

        fake_session.flush.assert_awaited_once()
        fake_session.refresh.assert_awaited_once_with(fake_profile)

    @pytest.mark.asyncio
    async def test_update_with_no_fields(
        self,
        fake_session,
        fake_profile,
    ):
        result = await ProfileRepository.update(
            fake_session,
            fake_profile,
        )

        assert result is fake_profile
        fake_session.flush.assert_awaited_once()
        fake_session.refresh.assert_awaited_once_with(fake_profile)
