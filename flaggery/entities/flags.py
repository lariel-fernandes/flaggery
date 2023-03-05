from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Set

from flaggery.utils import keydefaultdict


@dataclass(eq=True, kw_only=True)
class Flag:
    name: str
    active: bool
    deadline: Optional[datetime] = None

    @property
    def expired(self) -> bool:
        return self.deadline and datetime.now() < self.deadline


class FlagsClient(ABC):

    @abstractmethod
    def get_active_flags(self, bucket_id: int) -> List[str]:
        pass

    @abstractmethod
    def batch_set_flag(self, flag_name: str, activate: Set[int], deactivate: Set[int]):
        pass

    @abstractmethod
    def set_bucket_flags(self, bucket_id: int, activate: Set[str], deactivate: Set[str]):
        pass


class InMemoryFlags(FlagsClient):

    def __init__(self, flags: Dict[int, Dict[str, Flag]] = None):
        self.flags = defaultdict(lambda: keydefaultdict(lambda k: Flag(name=k, active=False)))
        self.flags.update(**flags or {})

    def get_active_flags(self, bucket_id: int) -> List[str]:
        return [f.name for f in self.flags[bucket_id].values() if f.active and not f.expired]

    def batch_set_flag(
        self,
        flag_name: str,
        active_buckets: Set[int],
        inactive_buckets: Set[int],
        deadline: Optional[datetime] = None
    ):
        for b_id in active_buckets:
            self.flags[b_id][flag_name].active = True
        for b_id in inactive_buckets:
            self.flags[b_id][flag_name].active = False
        if deadline:
            for b_id in active_buckets.union(inactive_buckets):
                self.flags[b_id][flag_name].deadline = deadline

    def set_bucket_flags(
        self,
        bucket_id: int,
        activate: Set[str],
        deactivate: Set[str],
        deadline: Optional[datetime] = None
    ):
        for flag_name in activate:
            self.flags[bucket_id][flag_name].active = True
        for flag_name in deactivate:
            self.flags[bucket_id][flag_name].active = False
        if deadline:
            for flag_name in activate.union(deactivate):
                self.flags[bucket_id][flag_name].deadline = deadline
