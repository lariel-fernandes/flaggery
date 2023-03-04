from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List


@dataclass(eq=True, kw_only=True)
class Flag:
    pass


class FlagsClient(ABC):

    @abstractmethod
    def get_active_flags(self, bucket_id: int) -> List[str]:
        pass

    @abstractmethod
    def batch_set_flag(self, flag_name: str, activate: List[int], deactivate: List[int]):
        pass

    @abstractmethod
    def set_bucket_flags(self, bucket_id: int, activate: List[str], deactivate: List[str]):
        pass


class InMemoryFlags(FlagsClient):

    def __int__(self, flags: Dict[int, Dict[str, bool]]):
        self.flags = defaultdict(lambda: defaultdict(lambda: False))
        self.flags.update(**flags)

    def get_active_flags(self, bucket_id: int) -> List[str]:
        pass

    def batch_set_flag(self, flag_name: str, active_buckets: List[int], inactive_buckets: List[int]):
        pass

    def set_bucket_flags(self, bucket_id: int, activate: List[str], deactivate: List[str]):
        pass
