import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, Engine

from flaggery.core import Flaggery


@pytest.fixture(scope="function")
def engine() -> Engine:
    url = os.environ.get("FLAGGERY_TEST_DB_URL", "sqlite:///:memory:")
    return create_engine(url)


@pytest.fixture(scope="function")
def flaggery(engine) -> Flaggery:
    from flaggery.core import Flaggery  # pylint: disable=C0415

    flaggery = Flaggery(engine)
    flaggery.upgrade_db()
    yield flaggery


@pytest.fixture(scope="function")
def client() -> TestClient:
    from flaggery.api import main  # pylint: disable=C0415

    yield TestClient(main.app, raise_server_exceptions=False)
