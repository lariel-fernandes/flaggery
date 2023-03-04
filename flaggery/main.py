import math
import sys

from flaggery import utils
from flaggery.entities.accounts import AccountsClient
from flaggery.entities.buckets import BucketsClient
from flaggery.entities.flags import FlagsClient
from flaggery.entities.rollouts import RolloutsClient, Rollout, RolloutExists


class Database:

    def __int__(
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

    def update_rollout(self, flag_name: str, proportion: float):
        rollout = self.rollouts_cli.get_rollout(flag_name)
        assert proportion != rollout.proportion
        weighed_buckets = self.buckets_cli.get_weighed_buckets()
        activated, deactivated = [], []
        if proportion >= 1.0:
            activated = rollout.inactive
            rollout.active += rollout.inactive
            rollout.inactive = []
        elif proportion <= 0.0:
            deactivated = rollout.active
            rollout.inactive += rollout.active
            rollout.active = []
        else:
            tgt_active_weight = math.floor(sum(weighed_buckets.values()) * proportion)
            curr_active_weight = sum([weighed_buckets.get(b_id, 0) for b_id in rollout.active])
            if proportion > rollout.proportion:
                for b_id in rollout.inactive:
                    b_wg = weighed_buckets.get(b_id, 0)
                    if curr_active_weight + b_wg <= tgt_active_weight:
                        activated.append(b_id)
                rollout.active += activated
                rollout.inactive -= activated
            if proportion < rollout.proportion:
                for b_id in rollout.active:
                    b_wg = weighed_buckets.get(b_id, 0)
                    if curr_active_weight - b_wg >= tgt_active_weight:
                        deactivated.append(b_id)
                rollout.active -= deactivated
                rollout.inactive += deactivated
        self.flags_cli.batch_set_flag(rollout.flag_name, activated, deactivated)
        self.rollouts_cli.upsert_rollout(rollout)

    def add_rollout(self, flag_name: str, proportion: float):
        if self.rollouts_cli.has_rollout(flag_name):
            raise RolloutExists(flag_name)
        weighed_buckets = self.buckets_cli.get_weighed_buckets()
        if proportion >= 1.0:
            active = list(weighed_buckets.keys())
            inactive = []
        elif proportion <= 0.0:
            active = []
            inactive = list(weighed_buckets.keys())
        else:
            active, inactive = [], []
            total_weight = sum(weighed_buckets.values())
            tgt_active_weight = math.floor(total_weight * proportion)
            active_weight = 0
            for b_id, weight in utils.shuffle(list(weighed_buckets.items())):
                if active_weight + weight <= tgt_active_weight:
                    active.append(b_id)
                    active_weight += weight
                else:
                    inactive.append(b_id)
        rollout = Rollout(
            flag_name=flag_name,
            proportion=proportion,
            active=active,
            inactive=inactive
        )
        self.flags_cli.batch_set_flag(flag_name, active, inactive)
        self.rollouts_cli.upsert_rollout(rollout)

    def add_account(self, acc_id: int, weight: int) -> int:
        min_weigh = sys.maxsize
        arg_min = None
        for b_id, b_wg in self.buckets_cli.get_weighed_buckets().items():
            if b_wg < min_weigh:
                min_weigh = b_wg
                arg_min = b_id
        self.acc_cli.add_account(acc_id, weight, bucket_id=arg_min)
        self.buckets_cli.set_bucket_weight(bucket_id=arg_min, weight=min_weigh + weight)
        return arg_min

    def add_bucket(self) -> int:
        b_id = self.buckets_cli.add_bucket()
        activated, deactivated = [], []
        for rollout in self.rollouts_cli.get_rollouts():
            if rollout.proportion > 0.5:
                rollout.active.append(b_id)
                activated.append(rollout.flag_name)
            else:
                rollout.inactive.append(b_id)
                deactivated.append(rollout.flag_name)
            self.rollouts_cli.upsert_rollout(rollout)
        self.flags_cli.set_bucket_flags(b_id, activated, deactivated)
        return b_id
