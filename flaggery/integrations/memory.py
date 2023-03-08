import random
from collections import defaultdict
from datetime import datetime
from typing import List, Dict, Set, Optional

from flaggery.entities import AbTest, Account, Bucket, Flag, Group, Rollout
from flaggery.clients import BucketsClient, FlagsClient, GroupsClient, RolloutsClient, AbTestsClient, AccountsClient
from flaggery.exceptions import AbTestNotFound, AccountNotFound, BucketNotFound, GroupNotFound, RolloutNotFound
from flaggery.utils import keydefaultdict


class InMemoryAbTests(AbTestsClient):

    def __init__(self, abtests: List[AbTest] = None):
        self.abtests = {test.id: test for test in abtests or []}

    @classmethod
    def from_conf(cls):
        return cls()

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


class InMemoryAccounts(AccountsClient):

    def __init__(self, accounts: List[Account] = None):
        self.accounts = {acc.id: acc for acc in accounts or []}

    @classmethod
    def from_conf(cls):
        return cls()

    def get_account(self, acc_id: int) -> Account:
        if acc := self.accounts.get(acc_id):
            return acc
        else:
            raise AccountNotFound(acc_id)

    def upsert_account(self, acc: Account):
        self.accounts[acc.id] = acc

    def has_account(self, acc_id: int) -> bool:
        return acc_id in self.accounts

    def get_bucket_accounts(self, bucket_ids: List[int]) -> List[int]:
        return [acc.id for acc in self.accounts.values() if acc.bucket_id in bucket_ids]

    def add_to_group(self, acc_id: int, grp_name: str):
        self.get_account(acc_id).groups.add(grp_name)

    def rm_from_group(self, acc_id: int, grp_name: str):
        self.get_account(acc_id).groups.discard(grp_name)


class InMemoryBuckets(BucketsClient):

    def __init__(self, buckets: List[Bucket] = None):
        self.buckets = {b.id: b for b in buckets or []}

    @classmethod
    def from_conf(cls):
        return cls()

    def get_bucket(self, bucket_id: int) -> Bucket:
        if b := self.buckets.get(bucket_id):
            return b
        else:
            raise BucketNotFound(bucket_id)

    def add_bucket(self) -> int:
        while True:
            new_id = random.randint(1, 10 ** 6)
            if new_id not in self.buckets:
                self.buckets[new_id] = Bucket(id=new_id, weight=0)
                return new_id

    def get_bucket_weight(self, bucket_id: int) -> int:
        return self.get_bucket(bucket_id).weight

    def set_bucket_weight(self, bucket_id: int, weight: int):
        self.get_bucket(bucket_id).weight = weight

    def get_weighed_buckets(self) -> Dict[int, int]:
        return {b.id: b.weight for b in self.buckets.values()}


class InMemoryFlags(FlagsClient):

    def __init__(self, flags: Dict[int, Dict[str, Flag]] = None):
        self.flags = defaultdict(lambda: keydefaultdict(lambda k: Flag(name=k, active=False)))
        self.flags.update(**flags or {})

    @classmethod
    def from_conf(cls):
        return cls()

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


class InMemoryGroups(GroupsClient):

    def __init__(self, groups: List[Group] = None):
        self.groups = {g.name: g for g in groups or []}

    @classmethod
    def from_conf(cls):
        return cls()

    def has_group(self, group_name: str) -> bool:
        return group_name in self.groups

    def add_group(self, group_name: str):
        self.groups[group_name] = Group(name=group_name, enable_flags=set(), disable_flags=set())

    def get_group(self, group_name: str):
        if grp := self.groups.get(group_name):
            return grp
        else:
            raise GroupNotFound(group_name)

    def get_group_overrides(self, group_name: str) -> (Set[str], Set[str]):
        grp = self.get_group(group_name)
        return grp.enable_flags, grp.disable_flags

    def enable_flag(self, group_name: str, flag_name: str):
        grp = self.get_group(group_name)
        grp.enable_flags.add(flag_name)
        grp.disable_flags.discard(flag_name)

    def disable_flag(self, group_name: str, flag_name: str):
        grp = self.get_group(group_name)
        grp.disable_flags.add(flag_name)
        grp.enable_flags.discard(flag_name)

    def rm_override(self, group_name: str, flag_name: str):
        grp = self.get_group(group_name)
        grp.disable_flags.discard(flag_name)
        grp.enable_flags.discard(flag_name)


class InMemoryRollouts(RolloutsClient):

    def __init__(self, rollouts: List[Rollout] = None):
        self.rollouts = {r.flag_name: r for r in rollouts or []}

    @classmethod
    def from_conf(cls):
        return cls()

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
