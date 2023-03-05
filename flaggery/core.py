import math
import sys
from collections import defaultdict
from typing import List

from flaggery import utils
from flaggery.entities.accounts import AccountsClient, AccountNotFound, Account, AccountExists
from flaggery.entities.buckets import BucketsClient
from flaggery.entities.flags import FlagsClient
from flaggery.entities.rollouts import RolloutsClient, Rollout, RolloutExists


class Coordinator:

    def __init__(
        self,
        acc_cli: AccountsClient,
        buckets_cli: BucketsClient,
        rollouts_cli: RolloutsClient,
        flags_cli: FlagsClient
    ):
        self.acc_cli = acc_cli
        self.buckets_cli = buckets_cli
        self.rollouts_cli = rollouts_cli
        self.flags_cli = flags_cli

    def get_acc_flags(self, acc_id: int) -> List[str]:
        # TODO: consider group overrides
        try:
            acc = self.acc_cli.get_account(acc_id)
        except AccountNotFound:
            return [r.flag_name for r in self.rollouts_cli.get_rollouts() if r.proportion > 0.5]
        else:
            return self.flags_cli.get_active_flags(acc.bucket_id)

    def add_account(self, acc_id: int, weight: int) -> int:
        if self.acc_cli.has_account(acc_id):
            raise AccountExists(acc_id)
        min_weigh = sys.maxsize
        arg_min = None
        for b_id, b_wg in self.buckets_cli.get_weighed_buckets().items():
            if b_wg < min_weigh:
                min_weigh = b_wg
                arg_min = b_id
        self.acc_cli.upsert_account(Account(id=acc_id, weight=weight, bucket_id=arg_min))
        self.buckets_cli.set_bucket_weight(bucket_id=arg_min, weight=min_weigh + weight)
        return arg_min

    def update_acc_weight(self, acc_id: int, new_weight: int):
        acc = self.acc_cli.get_account(acc_id)
        assert new_weight != acc.weight, f"Weight for account {acc_id} is already at {new_weight}"
        self.buckets_cli.set_bucket_weight(
            acc.bucket_id,
            self.buckets_cli.get_bucket_weight(acc.bucket_id) - acc.weight + new_weight
        )
        acc.weight = new_weight
        self.acc_cli.upsert_account(acc)

    def add_rollout(self, flag_name: str, proportion: float):
        if self.rollouts_cli.has_rollout(flag_name):
            raise RolloutExists(flag_name)
        weighed_buckets = self.buckets_cli.get_weighed_buckets()
        if proportion >= 1.0:
            active = set(weighed_buckets.keys())
            inactive = set()
        elif proportion <= 0.0:
            active = set()
            inactive = set(weighed_buckets.keys())
        else:
            active, inactive = set(), set()
            total_weight = sum(weighed_buckets.values())
            tgt_active_weight = math.floor(total_weight * proportion)
            active_weight = 0
            for b_id, weight in utils.shuffle(list(weighed_buckets.items())):
                if active_weight + weight <= tgt_active_weight:
                    active.add(b_id)
                    active_weight += weight
                else:
                    inactive.add(b_id)
        rollout = Rollout(
            flag_name=flag_name,
            proportion=proportion,
            active=active,
            inactive=inactive
        )
        self.flags_cli.batch_set_flag(flag_name, active, inactive)
        self.rollouts_cli.upsert_rollout(rollout)

    def update_rollout(self, flag_name: str, proportion: float):
        rollout = self.rollouts_cli.get_rollout(flag_name)
        assert proportion != rollout.proportion, f"Rollout proportion of flag {flag_name} is already at {proportion}"
        weighed_buckets = self.buckets_cli.get_weighed_buckets()
        activated, deactivated = set(), set()
        if proportion >= 1.0:
            activated = rollout.inactive
            rollout.active.update(rollout.inactive)
            rollout.inactive = set()
        elif proportion <= 0.0:
            deactivated = rollout.active
            rollout.inactive.update(rollout.active)
            rollout.active = set()
        else:
            tgt_active_weight = math.floor(sum(weighed_buckets.values()) * proportion)
            curr_active_weight = sum([weighed_buckets.get(b_id, 0) for b_id in rollout.active])
            if proportion > rollout.proportion:
                for b_id in rollout.inactive:
                    b_wg = weighed_buckets.get(b_id, 0)
                    if curr_active_weight + b_wg <= tgt_active_weight:
                        activated.add(b_id)
                        curr_active_weight += b_wg
                rollout.active.update(activated)
                rollout.inactive -= activated
            if proportion < rollout.proportion:
                for b_id in rollout.active:
                    b_wg = weighed_buckets.get(b_id, 0)
                    if curr_active_weight - b_wg >= tgt_active_weight:
                        deactivated.add(b_id)
                        curr_active_weight -= b_wg
                rollout.active -= deactivated
                rollout.inactive.update(deactivated)
        rollout.proportion = proportion
        self.flags_cli.batch_set_flag(rollout.flag_name, activated, deactivated)
        self.rollouts_cli.upsert_rollout(rollout)

    def increase_buckets(self, n: int = 2) -> List[int]:
        assert n % 2 == 0, "Buckets must be increased in even amounts"
        b_ids = [self.buckets_cli.add_bucket() for _ in range(n)]
        activated, deactivated = defaultdict(lambda: list()), defaultdict(lambda: list())
        for rollout in self.rollouts_cli.get_rollouts():
            if rollout.proportion >= 1.0:
                rollout.active.update(b_ids)
                for b_id in b_ids:
                    activated[b_id].append(rollout.flag_name)
            elif rollout.proportion <= 0.0:
                rollout.inactive.update(b_ids)
                for b_id in b_ids:
                    deactivated[b_id].append(rollout.flag_name)
            else:
                rollout.active.update(b_ids[:int(n/2)])
                rollout.inactive.update(b_ids[int(n/2):])
                for b_id in b_ids[:int(n/2)]:
                    activated[b_id].append(rollout.flag_name)
                for b_id in b_ids[int(n/2):]:
                    deactivated[b_id].append(rollout.flag_name)
            self.rollouts_cli.upsert_rollout(rollout)
        for b_id in b_ids:
            self.flags_cli.set_bucket_flags(b_id, activated[b_id], deactivated[b_id])
        return b_ids
