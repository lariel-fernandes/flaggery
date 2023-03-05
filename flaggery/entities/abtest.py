import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Set


class AbTestNotFound(Exception):

    @classmethod
    def by_id(cls, test_id: int):
        return cls(f"No ab-test for id {test_id}")

    @classmethod
    def by_flag(cls, flag_name: str):
        return cls(f"No ab-test for flag {flag_name}")


class AbTestExists(Exception):

    @classmethod
    def for_requested_abtest(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot create ab-test on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )

    @classmethod
    def for_requested_rollout(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot create rollout on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )

    @classmethod
    def for_requested_rollout_increase(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot increase rollout on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )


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


class AbTestsClient(ABC):

    @abstractmethod
    def add_abtest(self, abtest: AbTest) -> int:
        pass

    @abstractmethod
    def get_abtests(self) -> List[AbTest]:
        pass

    @abstractmethod
    def get_abtest_by_id(self, abtest_id: int) -> AbTest:
        pass

    @abstractmethod
    def get_abtest_by_flag(self, flag_name: str) -> AbTest:
        pass

    @abstractmethod
    def upsert_abtest(self, abtest: AbTest):
        pass

    @abstractmethod
    def has_abtest(self, flag_name: str) -> bool:
        pass


class InMemoryAbTests(AbTestsClient):

    def __int__(self, abtests: List[AbTest]):
        self.abtests = {test.id: test for test in abtests}

    def add_abtest(self, abtest: AbTest) -> int:
        while True:
            new_id = random.randint(1, 10 ** 6)
            if new_id not in self.abtests:
                abtest.id = new_id
                self.upsert_abtest(abtest)
                return new_id

    def get_abtests(self) -> List[AbTest]:
        return list(self.abtests.values())

    def get_abtest_by_id(self, abtest_id: int) -> AbTest:
        if abtest_id in self.abtests:
            return self.abtests[abtest_id]
        else:
            raise AbTestNotFound.by_id(abtest_id)

    def get_abtest_by_flag(self, flag_name: str) -> AbTest:
        for test in self.abtests.values():
            if flag_name in test.affected_flags:
                return test
        else:
            raise AbTestNotFound.by_flag(flag_name)

    def upsert_abtest(self, abtest: AbTest):
        self.abtests[abtest.id] = abtest

    def has_abtest(self, flag_name: str) -> bool:
        try:
            self.get_abtest_by_flag(flag_name)
        except AbTestNotFound:
            return False
        else:
            return True
