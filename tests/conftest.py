import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, Engine

from flaggery.core import Flaggery
from flaggery.db.models import Base


@pytest.fixture(scope="function")
def engine() -> Engine:
    url = os.environ.get('FLAGGERY_TEST_DB_URL', 'sqlite:///:memory:')
    return create_engine(url)


@pytest.fixture(scope="function")
def tmp_db(engine: Engine):
    Base.metadata.create_all(engine)
    yield None
    pass


@pytest.fixture(scope="function")
def flaggery(engine, tmp_db) -> Flaggery:
    yield Flaggery(engine)


@pytest.fixture(scope='function')
def client() -> TestClient:
    from flaggery.api import main
    yield TestClient(main.app, raise_server_exceptions=False)
