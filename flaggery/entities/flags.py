from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True, eq=True, kw_only=True)
class Flag:
    name: str
    enabled: bool
    scope: str
    abtest_exp: Optional[int] = None
    abtest_grp: Optional[int] = None
    rollout_revision: Optional[int] = None

    def __post_init__(self):
        assert self.scope in ['abtest', 'rollout']
        if self.scope == 'abtest':
            assert isinstance(self.abtest_exp, int)
            assert isinstance(self.abtest_grp, int)
        elif self.scope == 'rollout':
            assert isinstance(self.rollout_revision, int)
        else:
            raise ValueError(f"Invalid scope: {self.scope}")


class FlagsClient(ABC):

    @abstractmethod
    def load_flags(self, client_id: int) -> Dict[str, Flag]:
        pass

    @abstractmethod
    def insert_flag(self, client_id: int, flag: Flag):
        pass


class InMemoryFlags(FlagsClient):

    def __int__(self, lookup: Dict[int, Dict[str, Flag]]):
        self.lookup = lookup

    def load_flags(self, client_id: int) -> Dict[str, Flag]:
        return self.lookup.get(client_id, {})

    def insert_flag(self, client_id: int, flag: Flag):
        self.lookup[client_id][flag.name] = flag
