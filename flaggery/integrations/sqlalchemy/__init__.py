from typing import Dict, Optional

from sqlalchemy import Engine, text, create_engine

from flaggery.clients import BucketsClient
from flaggery.exceptions import BucketNotFound, FailedToAddBucket
from flaggery.integrations.sqlalchemy.db_migrations import upgrade_db


def get_one_or_raise(result, exception: Exception):
    if (one := result.one()) and len(one) == 1:
        return one[0]
    else:
        raise exception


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
        return get_one_or_raise(result, FailedToAddBucket())

    def get_bucket_weight(self, bucket_id: int) -> int:
        with self.engine.begin() as conn:
            result = conn.execute(
                text("SELECT weight FROM buckets WHERE id = :bucket_id"),
                bucket_id=bucket_id
            )
        return get_one_or_raise(result, BucketNotFound(bucket_id))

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
