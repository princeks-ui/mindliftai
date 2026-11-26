import os

import pytest


@pytest.fixture(scope="session")
def integration_database_url() -> str:
    """
    Return the isolated PostgreSQL integration-test database URL.

    Integration tests must never run against the development database.
    """
    database_url = os.getenv("INTEGRATION_TEST_DATABASE_URL")

    if not database_url:
        pytest.skip(
            "Set INTEGRATION_TEST_DATABASE_URL to enable PostgreSQL "
            "integration tests."
        )

    from sqlalchemy.engine import make_url

    url = make_url(database_url)

    if url.database != "mindlift_test":
        pytest.fail(
            "Integration tests are allowed only on the mindlift_test "
            "database."
        )

    if url.drivername != "postgresql+psycopg":
        pytest.fail(
            "Expected the postgresql+psycopg driver for integration tests."
        )

    if not url.username:
        pytest.fail("Integration-test database username is missing.")

    if not url.password:
        pytest.fail("Integration-test database password is missing.")

    return database_url