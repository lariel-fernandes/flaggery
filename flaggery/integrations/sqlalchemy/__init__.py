from contextlib import contextmanager
from typing import Dict, Optional, List

from sqlalchemy import Engine, text, create_engine, Row
from sqlalchemy.engine.base import Connection

from flaggery.clients import BucketsClient, SubjectsClient
from flaggery.entities import Subject
from flaggery.exceptions import BucketNotFound, FailedToAddBucket, SubjectNotFound
from flaggery.integrations.sqlalchemy.db_migrations import upgrade_db


def get_scalar_or_raise(result, exception: Exception):
    if (row := result.one()) and len(row) == 1:
        return row[0]
    else:
        raise exception


def get_row_or_raise(result, exception: Exception) -> Row:
    if row := result.one():
        return row
    else:
        raise exception


def parse_row(row: Row, datacls):
    return datacls(**row._asdict())


def parse_to_dict(result, key_extractor: Optional[callable] = None, val_extractor: Optional[callable] = None) -> dict:
    if key_extractor is None:
        def key_extractor(row):
            return row[0]
    if val_extractor is None:
        def val_extractor(row):
            return row[1]
    return {
        key_extractor(row): val_extractor(row)
        for row in result.all()
    }


@contextmanager
def use_or_create_conn(engine: Engine, conn: Optional[Connection]):
    if conn:
        yield conn
    else:
        with engine.begin() as conn:
            yield conn


class SqlSubjects(SubjectsClient):

    def __init__(self, engine: Engine):
        self.engine = engine
        upgrade_db(self.engine, entity='subjects')

    @classmethod
    def from_conf(cls, connection_url: str):
        return cls(create_engine(connection_url))

    def get_subject(self, _id: int, conn: Optional[Connection] = None) -> Subject:
        with use_or_create_conn(self.engine, conn) as conn:
            result = conn.execute(
                text("SELECT weight, bucket_id, groups FROM subjects WHERE id = :_id"),
                _id=_id
            )
        row = get_row_or_raise(result, SubjectNotFound(_id))
        return parse_row(row, Subject)

    def upsert_subject(self, sub: Subject):
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO subjects (id, weight, bucket_id, groups) "
                    "VALUES (:_id, :weight, :bucket_id, :groups) ON DUPLICATE KEY UPDATE"
                ),
                _id=sub.id, weight=sub.weight, bucket_id=sub.bucket_id, groups=sub.groups
            )

    def get_bucket_subjects(self, bucket_id: int) -> List[int]:
        with self.engine.begin() as conn:
            result = conn.execute(
                text("SELECT _id FROM subjects WHERE bucket_id = :bucket_id"),
                bucket_id=bucket_id
            )
        return [row[0] for row in result.all()]

    def add_to_group(self, sub_id: int, grp_name: str):
        with self.engine.begin() as conn:
            conn.execute(
                text("UPDATE subjects SET groups = :groups WHERE id = :_id"),
                _id=sub_id, groups=self.get_subject(sub_id, conn).with_group(grp_name).groups
            )

    def rm_from_group(self, sub_id: int, grp_name: str):
        with self.engine.begin() as conn:
            conn.execute(
                text("UPDATE subjects SET groups = :groups WHERE id = :_id"),
                _id=sub_id, groups=self.get_subject(sub_id, conn).without_group(grp_name).groups
            )


class SqlBuckets(BucketsClient):

    def __init__(self, engine: Engine):
        self.engine = engine
        upgrade_db(self.engine, entity='buckets')

    @classmethod
    def from_conf(cls, connection_url: str):
        return cls(create_engine(connection_url))

    def add_bucket(self) -> int:
        with self.engine.begin() as conn:
            conn.execute(text("INSERT INTO buckets (weight) VALUES (0)"))
            result = conn.execute(text("SELECT MAX(id) FROM buckets"))
        return get_scalar_or_raise(result, FailedToAddBucket())

    def get_bucket_weight(self, bucket_id: int) -> int:
        with self.engine.begin() as conn:
            result = conn.execute(
                text("SELECT weight FROM buckets WHERE id = :bucket_id"),
                bucket_id=bucket_id
            )
        return get_scalar_or_raise(result, BucketNotFound(bucket_id))

    def set_bucket_weight(self, bucket_id: int, weight: int):
        with self.engine.begin() as conn:
            conn.execute(
                text("UPDATE buckets SET weight = :weight WHERE id = :bucket_id"),
                bucket_id=bucket_id,
                weight=weight
            )

    def get_weighed_buckets(self) -> Dict[int, int]:
        with self.engine.begin() as conn:
            result = conn.execute(text("SELECT id, weight FROM buckets"))
        return parse_to_dict(result, lambda row: row[1])
