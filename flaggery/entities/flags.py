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
    launch: Optional[datetime] = None
    deadline: Optional[datetime] = None

    @property
    def expired(self) -> bool:
        return self.deadline and datetime.now() > self.deadline

    @property
    def launched(self) -> bool:
        return self.launch is None or datetime.now() > self.launch

    @property
    def valid(self) -> bool:
        return self.launched and not self.expired


class FlagsClient(ABC):

    @abstractmethod
    def get_active_flags(self, bucket_id: int) -> Set[str]:
        pass

    @abstractmethod
    def batch_set_flag(
        self,
        flag_name: str,
        active_buckets: Set[int],
        inactive_buckets: Set[int],
        deadline: Optional[datetime] = None
    ):
        pass

    @abstractmethod
    def set_bucket_flags(
        self,
        bucket_id: int,
        activate: Set[str],
        deactivate: Set[str],
        launch: Optional[datetime] = None,
        deadline: Optional[datetime] = None
    ):
        pass


class InMemoryFlags(FlagsClient):

    def __init__(self, flags: Dict[int, Dict[str, Flag]] = None):
        self.flags = defaultdict(lambda: keydefaultdict(lambda k: Flag(name=k, active=False)))
        self.flags.update(**flags or {})

    def get_active_flags(self, bucket_id: int) -> Set[str]:
        return set([f.name for f in self.flags[bucket_id].values() if f.active and f.valid])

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
        launch: Optional[datetime] = None,
        deadline: Optional[datetime] = None
    ):
        active_pairs = list(zip(activate, [True]*len(activate)))
        inactive_pairs = list(zip(deactivate, [False]*len(deactivate)))
        for flag_name, status in active_pairs + inactive_pairs:
            self.flags[bucket_id][flag_name] = Flag(
                name=flag_name,
                active=status,
                launch=launch,
                deadline=deadline
            )
