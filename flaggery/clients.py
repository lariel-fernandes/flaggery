from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Set, Optional, List

from flaggery.entities import Rollout, AbTest, Account


class BucketsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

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


class FlagsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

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


class GroupsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

    @abstractmethod
    def has_group(self, group_name: str) -> bool:
        pass

    @abstractmethod
    def add_group(self, group_name: str):
        pass

    @abstractmethod
    def get_group_overrides(self, group_name: str) -> (List[str], List[str]):
        pass

    @abstractmethod
    def enable_flag(self, group_name: str, flag_name: str):
        pass

    @abstractmethod
    def disable_flag(self, group_name: str, flag_name: str):
        pass

    @abstractmethod
    def rm_override(self, group_name: str, flag_name: str):
        pass


class RolloutsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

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


class AbTestsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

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


class AccountsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **__):
        pass

    @abstractmethod
    def get_account(self, acc_id: int) -> Account:
        pass

    @abstractmethod
    def upsert_account(self, acc: Account):
        pass

    def has_account(self, acc_id: int) -> bool:
        pass

    @abstractmethod
    def get_bucket_accounts(self, bucket_id: int) -> List[int]:
        pass

    @abstractmethod
    def add_to_group(self, acc_id: int, grp_name: str):
        pass

    @abstractmethod
    def rm_from_group(self, acc_id: int, grp_name: str):
        pass
