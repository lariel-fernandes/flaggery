import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from threading import Thread
from typing import Dict

from flaggery.entities.flags import Flag


@dataclass(frozen=True, eq=True, kw_only=True)
class Rollout:
    flag_name: str
    revision: int
    proportion: float

    def __post_init__(self):
        assert 0 <= self.proportion <= 1

    def overrides(self, flag: Flag) -> bool:
        return flag.scope == 'abtest' or flag.rollout_revision < self.revision


class RolloutsClient(ABC):

    def __int__(self, update_time_sec: int = 60):
        self.update_time_sec = update_time_sec
        self.rollouts = {}
        self.update()
        self.updater = Thread(target=self.update_cycle)
        self.updater.start()

    def update(self):
        self.rollouts = self.load_rollouts()

    def update_cycle(self):
        while True:
            time.sleep(self.update_time_sec)
            self.update()

    @abstractmethod
    def load_rollouts(self) -> Dict[str, Rollout]:
        pass


class InMemoryRollouts(RolloutsClient):

    def __int__(self, **kwargs):
        self.next_rollouts = {}
        super().__int__(**kwargs)

    def load_rollouts(self) -> Dict[str, Rollout]:
        if self.next_rollouts is None:
            return self.rollouts
        else:
            retval = self.next_rollouts
            self.next_rollouts = None
            return retval
