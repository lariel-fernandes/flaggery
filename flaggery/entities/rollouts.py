import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List

from flaggery import utils
from flaggery.entities.buckets import Bucket


class RolloutNotFound(Exception):
    def __int__(self, flag_name: str):
        super().__init__(f"No rollout for flag {flag_name}")


class RolloutExists(Exception):
    def __int__(self, flag_name: str):
        super().__init__(f"Rollout exists for flag {flag_name}")


@dataclass(eq=True, kw_only=True)
class Rollout:
    flag_name: str
    proportion: float
    active: List[int]
    inactive: List[int]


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

    def __int__(self, rollouts: List[Rollout]):
        self.rollouts = {r.flag_name: r for r in rollouts}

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
