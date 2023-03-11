import pytest
from sqlalchemy import create_engine, Engine

from flaggery.core import Flaggery
from flaggery.db_models import Base


@pytest.fixture(scope="function")
def engine() -> Engine:
    return create_engine(u'sqlite:///:memory:', echo=False)


@pytest.fixture(scope="function")
def flaggery(engine) -> Flaggery:
    Base.metadata.create_all(engine)
    return Flaggery(engine)
