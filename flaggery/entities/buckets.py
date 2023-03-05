import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict
from typing import List


class BucketNotFound(Exception):
    def __int__(self, bucket_id: int):
        super().__init__(bucket_id)


@dataclass(eq=True, kw_only=True)
class Bucket:
    id: int
    weight: int


class BucketsClient(ABC):

    @abstractmethod
    def add_bucket(self) -> int:
        pass

    @abstractmethod
    def get_bucket_weight(self, bucket_id: int) -> int:
        pass

    @abstractmethod
    def set_bucket_weight(self, bucket_id: int, weight: int):
        pass

    @abstractmethod
    def get_weighed_buckets(self) -> Dict[int, int]:
        pass


class InMemoryBuckets(BucketsClient):

    def __init__(self, buckets: List[Bucket] = None):
        self.buckets = {b.id: b for b in buckets or []}

    def get_bucket(self, bucket_id: int) -> Bucket:
        if b := self.buckets.get(bucket_id):
            return b
        else:
            raise BucketNotFound(bucket_id)

    def add_bucket(self) -> int:
        while True:
            new_id = random.randint(1, 10 ** 6)
            if new_id not in self.buckets:
                self.buckets[new_id] = Bucket(id=new_id, weight=0)
                return new_id

    def get_bucket_weight(self, bucket_id: int) -> int:
        return self.get_bucket(bucket_id).weight

    def set_bucket_weight(self, bucket_id: int, weight: int):
        self.get_bucket(bucket_id).weight = weight

    def get_weighed_buckets(self) -> Dict[int, int]:
        return {b.id: b.weight for b in self.buckets.values()}
