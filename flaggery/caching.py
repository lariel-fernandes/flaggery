import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Thread
from typing import Dict, Any, List

from flaggery.clients import BucketsClient, SubjectsClient
from flaggery.config import Caching
from flaggery.entities import Subject
from flaggery.exceptions import ConfigurationError


@dataclass(eq=True, kw_only=True, frozen=True)
class CachedVal:
    value: Any
    expiration: datetime

    @property
    def expired(self) -> bool:
        return datetime.now() > self.expiration


class CacheTool:

    def __init__(self, expiry_sec: int, cleanup_interval_sec: int):
        self.expiry_sec = expiry_sec
        self.cleanup_interval_sec = cleanup_interval_sec
        self.cache = defaultdict(lambda: dict())
        self.cleanup_thread = Thread(target=self.cleanup_cycle)
        self.cleanup_thread.start()

    def cleanup_cycle(self):
        while True:
            time.sleep(self.cleanup_interval_sec)
            self.cleanup()

    def cleanup(self):
        for cache_space in self.cache.values():
            expired_keys = [k for k, v in cache_space.items() if v.expired]
            for key in expired_keys:
                cache_space.pop(key, None)

    def get_or_compute(self, keyspace: str, method: callable, args):
        cache = self.cache[keyspace]
        if (cached := cache.get(args)) and not cached.expired:
            return cached.value
        else:
            retval = method(*args)
            cache[args] = CachedVal(
                value=retval,
                expiration=datetime.now() + timedelta(seconds=self.expiry_sec)
            )
            return retval


class CachedSubjects(SubjectsClient):

    def __init__(self, subs_cli: SubjectsClient, expiry_sec: int, cleanup_sec: int):
        self.subs_cli = subs_cli
        self.cache = CacheTool(expiry_sec, cleanup_sec)

    @classmethod
    def from_conf(cls, **__):
        raise ConfigurationError(f"{cls.__name__} requires a pre-configured client")

    def get_subject(self, _id: int) -> Subject:
        return self.cache.get_or_compute(
            keyspace='get_subject',
            method=self.subs_cli.get_subject,
            args=_id
        )

    def upsert_subject(self, sub: Subject):
        self.subs_cli.upsert_subject(sub)

    def get_bucket_subjects(self, bucket_id: int) -> List[int]:
        return self.cache.get_or_compute(
            keyspace='get_bucket_subjects',
            method=self.subs_cli.get_bucket_subjects,
            args=bucket_id
        )

    def add_to_group(self, sub_id: int, grp_name: str):
        self.subs_cli.add_to_group(sub_id, grp_name)

    def rm_from_group(self, sub_id: int, grp_name: str):
        self.subs_cli.rm_from_group(sub_id, grp_name)


class CachedBuckets(BucketsClient):

    def __init__(self, buckets_cli: BucketsClient, expiry_sec: int, cleanup_sec: int):
        self.buckets_cli = buckets_cli
        self.cache = CacheTool(expiry_sec, cleanup_sec)

    @classmethod
    def from_conf(cls, **__):
        raise ConfigurationError(f"{cls.__name__} requires a pre-configured client")

    def add_bucket(self) -> int:
        return self.buckets_cli.add_bucket()

    def get_bucket_weight(self, bucket_id: int) -> int:
        return self.cache.get_or_compute(
            keyspace='get_bucket_weight',
            method=self.buckets_cli.get_bucket_weight,
            args=bucket_id
        )

    def set_bucket_weight(self, bucket_id: int, weight: int):
        self.buckets_cli.set_bucket_weight(bucket_id, weight)

    def get_weighed_buckets(self) -> Dict[int, int]:
        return self.cache.get_or_compute(
            keyspace='get_weighed_buckets',
            method=self.buckets_cli.get_weighed_buckets,
            args=None
        )


def get_cache_for(entity_type: str, entity_cli, conf: Caching):
    return {
        'subjects': 'acc_cli',
        'buckets': CachedBuckets,
        'rollouts': 'rollouts_cli',
        'abtest': 'abtest_cli',
        'flags': 'flags_cli',
        'groups': 'groups_cli',
    }[entity_type](entity_cli, conf.expiry_sec, conf.cleanup_sec)
