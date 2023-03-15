from loguru import logger
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine

from flaggery.api.settings import Settings
from flaggery.core import Flaggery
from flaggery.db.migrations import upgrade_db
from flaggery.db.models import Base

config = Settings()

if config.db_url.startswith("sqlite"):
    from sqlite3 import Connection as SQLite3Connection  # pylint: disable=C0415

    @event.listens_for(Engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _):
        if isinstance(dbapi_connection, SQLite3Connection):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()


engine: Engine = create_engine(config.db_url)

if config.db_url == "sqlite:///:memory:":
    logger.warning("Using default in-memory database connection, not suited for production: 'sqlite:///:memory:'")
    Base.metadata.create_all(engine)
elif config.db_auto_upgrade:
    upgrade_db(engine)

flaggery = Flaggery(engine)


def get_flaggery() -> Flaggery:
    yield flaggery
