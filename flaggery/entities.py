from dataclasses import dataclass
from datetime import datetime
from typing import Set, List, Optional


@dataclass(eq=True, kw_only=True)
class AbGroup:
    name: str
    flags: Set[str]
    proportion: float
    buckets: Set[int]


@dataclass(eq=True, kw_only=True)
class AbTest:
    id: int
    name: str
    groups: List[AbGroup]
    launch: datetime
    deadline: datetime

    def __post_init__(self):
        assert len(self.groups) >= 2
        props = [g.proportion for g in self.groups]
        if set(props) == {None}:
            for g in self.groups:
                g.proportion = 1.0 / len(self.groups)
        else:
            assert None not in props, "Either all or none of the groups must have a specified proportion"
        assert sum(props) == 1.0, "Group proportions must sum to 1.0"

    @property
    def affected_flags(self) -> List[str]:
        flags = set()
        for g in self.groups:
            flags.update(g.flags)
        return list(flags)

    @property
    def expired(self) -> bool:
        return datetime.now() > self.deadline

    @property
    def launched(self) -> bool:
        return datetime.now() > self.launch

    @property
    def valid(self) -> bool:
        return self.launched and not self.expired


@dataclass(eq=True, kw_only=True)
class Subject:
    id: int
    weight: int
    bucket_id: int
    groups: Set[str]

    def with_group(self, grp_name: str):
        self.groups.add(grp_name)
        return self

    def without_group(self, grp_name: str):
        self.groups.discard(grp_name)
        return self


@dataclass(eq=True, kw_only=True)
class Bucket:
    id: int
    weight: int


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


@dataclass(eq=True, kw_only=True)
class Group:
    name: str
    enable_flags: Set[str]
    disable_flags: Set[str]


@dataclass(eq=True, kw_only=True)
class Rollout:
    flag_name: str
    proportion: float
    active: Set[int]
    inactive: Set[int]
