from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Set


class RolloutNotFound(Exception):
    def __int__(self, flag_name: str):
        super().__init__(f"No rollout for flag {flag_name}")


class RolloutExists(Exception):

    @classmethod
    def for_requested_abtest(cls, flag_name: str, proportion: float):
        return cls(
            f"Cannot create ab-test on flag '{flag_name}', already rolled-out at {round(proportion * 100)}%"
        )

    @classmethod
    def for_requested_rollout(cls, flag_name: str, proportion: float):
        return cls(
            f"Cannot create new rollout on flag '{flag_name}', already rolled-out at {round(proportion * 100)}%"
        )


@dataclass(eq=True, kw_only=True)
class Rollout:
    flag_name: str
    proportion: float
    active: Set[int]
    inactive: Set[int]


class RolloutsClient(ABC):

    @abstractmethod
    def get_rollouts(self) -> List[Rollout]:
        pass

    @abstractmethod
    def get_rollout(self, flag_name: str) -> Rollout:
        pass

    @abstractmethod
    def upsert_rollout(self, rollout: Rollout):
        pass

    @abstractmethod
    def has_rollout(self, flag_name: str) -> bool:
        pass


class InMemoryRollouts(RolloutsClient):

    def __init__(self, rollouts: List[Rollout] = None):
        self.rollouts = {r.flag_name: r for r in rollouts or []}

    def get_rollouts(self) -> List[Rollout]:
        return list(self.rollouts.values())

    def get_rollout(self, flag_name: str) -> Rollout:
        if b := self.rollouts.get(flag_name):
            return b
        else:
            raise RolloutNotFound(flag_name)

    def upsert_rollout(self, rollout: Rollout):
        self.rollouts[rollout.flag_name] = rollout

    def has_rollout(self, flag_name: str) -> bool:
        return flag_name in self.rollouts
