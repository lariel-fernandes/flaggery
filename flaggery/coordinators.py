import math
import sys
from abc import ABC, abstractmethod
from collections import defaultdict
from typing import List, Set, Union, Type

from flaggery import utils
from flaggery.caching import get_cache_for
from flaggery.clients import BucketsClient, FlagsClient, GroupsClient, RolloutsClient, AbTestsClient, SubjectsClient
from flaggery.config import CoordinatorConf, Caching
from flaggery.entities import AbTest, Subject, Rollout
from flaggery.exceptions import AbTestNotFound, AbTestExists, SubjectNotFound, SubjectExists, RolloutNotFound, \
    RolloutExists, GroupExists, GroupNotFound, ConfigurationError
from flaggery.integrations import load_integration


class Coordinator(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, conf: CoordinatorConf):
        pass

    @abstractmethod
    def get_subject_flags(self, sub_id: int) -> Set[str]:
        pass

    @abstractmethod
    def add_subject(self, sub_id: int, weight: int) -> int:
        pass

    @abstractmethod
    def update_subject_weight(self, sub_id: int, new_weight: int):
        pass

    @abstractmethod
    def add_rollout(self, flag_name: str, proportion: float):
        pass

    @abstractmethod
    def update_rollout(self, flag_name: str, proportion: float):
        pass

    @abstractmethod
    def increase_buckets(self, n: int = 2) -> List[int]:
        pass

    @abstractmethod
    def add_abtest(self, test: AbTest) -> int:
        pass

    @abstractmethod
    def add_group(self, grp_name: str):
        pass

    @abstractmethod
    def add_to_group(self, subject_id: int, grp_name: str):
        pass

    @abstractmethod
    def rm_from_group(self, subject_id: int, grp_name: str):
        pass

    @abstractmethod
    def add_override(self, grp_name: str, flag_name: str, enable: bool):
        pass

    @abstractmethod
    def rm_override(self, grp_name: str, flag_name: str):
        pass

    @abstractmethod
    def get_group_overrides(self, grp_name: str) -> (Set[str], Set[str]):
        pass

    @staticmethod
    def maybe_cache(entity_type: str, client, def_cache: Union[Caching, bool], cache_spec: Union[Caching, bool]):
        if isinstance(cache_spec, Caching):
            return get_cache_for(entity_type, client, cache_spec)
        if cache_spec:
            if isinstance(def_cache, Caching):
                return get_cache_for(entity_type, client, def_cache)
            else:
                raise ConfigurationError(
                    f"No default cache configured, but integration of entity type '{entity_type}' requires caching"
                )
        return client


class GranularCoordinator(Coordinator):

    def __init__(
        self,
        sub_cli: SubjectsClient,
        buckets_cli: BucketsClient,
        rollouts_cli: RolloutsClient,
        abtest_cli: AbTestsClient,
        flags_cli: FlagsClient,
        groups_cli: GroupsClient
    ):
        self.sub_cli = sub_cli
        self.buckets_cli = buckets_cli
        self.rollouts_cli = rollouts_cli
        self.abtest_cli = abtest_cli
        self.flags_cli = flags_cli
        self.groups_cli = groups_cli

    @classmethod
    def from_conf(cls, conf: CoordinatorConf):
        def_int = conf.default_integration
        def_cache = conf.default_caching
        kwargs = {}
        for entity_type, arg_name in {
            'subjects': 'sub_cli',
            'buckets': 'buckets_cli',
            'rollouts': 'rollouts_cli',
            'abtest': 'abtest_cli',
            'flags': 'flags_cli',
            'groups': 'groups_cli',
        }.items():
            if integration := conf.integrations.get(entity_type, def_int):
                client = load_integration(entity_type, integration.type, integration.config)
                kwargs[arg_name] = cls.maybe_cache(entity_type, client, def_cache, integration.caching)
            else:
                raise ConfigurationError(f"No integration configured for entities of type '{entity_type}'")
        return cls(**kwargs)

    def get_subject_flags(self, sub_id: int) -> Set[str]:
        try:
            sub = self.sub_cli.get_subject(sub_id)
        except SubjectNotFound:
            return set([r.flag_name for r in self.rollouts_cli.get_rollouts() if r.proportion > 0.5])
        else:
            flags = self.flags_cli.get_active_flags(sub.bucket_id)
            for grp in sub.groups:
                enable, disable = self.groups_cli.get_group_overrides(grp)
                flags.update(enable)
                flags.difference_update(disable)
            return flags

    def add_subject(self, sub_id: int, weight: int) -> int:
        if self.sub_cli.has_subject(sub_id):
            raise SubjectExists(sub_id)
        min_weigh = sys.maxsize
        arg_min = None
        for b_id, b_wg in self.buckets_cli.get_weighed_buckets().items():
            if b_wg < min_weigh:
                min_weigh = b_wg
                arg_min = b_id
        self.sub_cli.upsert_subject(Subject(id=sub_id, weight=weight, bucket_id=arg_min, groups=set()))
        self.buckets_cli.set_bucket_weight(bucket_id=arg_min, weight=min_weigh + weight)
        return arg_min

    def update_subject_weight(self, sub_id: int, new_weight: int):
        sub = self.sub_cli.get_subject(sub_id)
        assert new_weight != sub.weight, f"Weight for subject {sub_id} is already at {new_weight}"
        self.buckets_cli.set_bucket_weight(
            sub.bucket_id,
            self.buckets_cli.get_bucket_weight(sub.bucket_id) - sub.weight + new_weight
        )
        sub.weight = new_weight
        self.sub_cli.upsert_subject(sub)

    def add_rollout(self, flag_name: str, proportion: float):
        assert 0.0 <= proportion <= 1.0
        try:
            rollout = self.rollouts_cli.get_rollout(flag_name)
        except RolloutNotFound:
            pass
        else:
            raise RolloutExists.for_requested_rollout(flag_name, rollout.proportion)
        try:
            test = self.abtest_cli.get_abtest_by_flag(flag_name)
        except AbTestNotFound:
            pass
        else:
            if not test.expired:
                raise AbTestExists.for_requested_rollout(flag_name, test.id, test.name, test.deadline)
        weighed_buckets = self.buckets_cli.get_weighed_buckets()
        if proportion >= 1.0:
            active = list(weighed_buckets.keys())
            inactive = []
        elif proportion <= 0.0:
            active = []
            inactive = list(weighed_buckets.keys())
        else:
            active, inactive = utils.partition_by_weight(
                partition_proportions=[proportion, 1.0 - proportion],
                weighed_elements=list(weighed_buckets.items())
            )
        rollout = Rollout(
            flag_name=flag_name,
            proportion=proportion,
            active=set(active),
            inactive=set(inactive)
        )
        self.flags_cli.batch_set_flag(flag_name, active, inactive)
        self.rollouts_cli.upsert_rollout(rollout)

    def update_rollout(self, flag_name: str, proportion: float):
        rollout = self.rollouts_cli.get_rollout(flag_name)
        if rollout.proportion <= 0.0:
            try:
                test = self.abtest_cli.get_abtest_by_flag(flag_name)
            except AbTestNotFound:
                pass
            else:
                if not test.expired:
                    raise AbTestExists.for_requested_rollout_increase(flag_name, test.id, test.name, test.deadline)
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
        activated, deactivated = defaultdict(lambda: set()), defaultdict(lambda: set())
        for rollout in self.rollouts_cli.get_rollouts():
            if rollout.proportion >= 1.0:
                rollout.active.update(b_ids)
                for b_id in b_ids:
                    activated[b_id].add(rollout.flag_name)
            elif rollout.proportion <= 0.0:
                rollout.inactive.update(b_ids)
                for b_id in b_ids:
                    deactivated[b_id].add(rollout.flag_name)
            else:
                assignments = utils.partition_by_weight(
                    partition_proportions=[rollout.proportion, 1.0 - rollout.proportion],
                    weighed_elements=list(zip(b_ids, [1]*len(b_ids)))
                )
                rollout.active.update(assignments[0])
                rollout.inactive.update(assignments[1])
                for b_id in assignments[0]:
                    activated[b_id].add(rollout.flag_name)
                for b_id in assignments[1]:
                    deactivated[b_id].add(rollout.flag_name)
            self.rollouts_cli.upsert_rollout(rollout)
        for b_id in b_ids:
            self.flags_cli.set_bucket_flags(b_id, activated[b_id], deactivated[b_id])
        return b_ids

    def add_abtest(self, test: AbTest) -> int:
        for flag in test.affected_flags:
            try:
                rollout = self.rollouts_cli.get_rollout(flag)
            except RolloutNotFound:
                continue
            else:
                if rollout.proportion > 0.0:
                    raise RolloutExists.for_requested_abtest(flag, rollout.proportion)
            try:
                prev_test = self.abtest_cli.get_abtest_by_flag(flag)
            except AbTestNotFound:
                continue
            else:
                if not prev_test.expired:
                    raise AbTestExists.for_requested_abtest(flag, prev_test.id, prev_test.name, prev_test.deadline)
        buckets = self.buckets_cli.get_weighed_buckets()
        assignments = utils.partition_by_weight(
            partition_proportions=[grp.proportion for grp in test.groups],
            weighed_elements=list(buckets.items())
        )
        for grp_idx, group in enumerate(test.groups):
            group.buckets = set(assignments[grp_idx])
            for bucket_id in group.buckets:
                self.flags_cli.set_bucket_flags(bucket_id, group.flags, set(), test.launch, test.deadline)
        return self.abtest_cli.add_abtest(test)

    def add_group(self, grp_name: str):
        if self.groups_cli.has_group(grp_name):
            raise GroupExists(grp_name)
        else:
            self.groups_cli.add_group(grp_name)

    def add_to_group(self, subject_id: int, grp_name: str):
        if not self.groups_cli.has_group(grp_name):
            raise GroupNotFound(grp_name)
        self.sub_cli.add_to_group(subject_id, grp_name)

    def rm_from_group(self, subject_id: int, grp_name: str):
        self.sub_cli.rm_from_group(subject_id, grp_name)

    def add_override(self, grp_name: str, flag_name: str, enable: bool):
        method = self.groups_cli.enable_flag if enable else self.groups_cli.disable_flag
        method(group_name=grp_name, flag_name=flag_name)

    def rm_override(self, grp_name: str, flag_name: str):
        self.groups_cli.rm_override(grp_name, flag_name)

    def get_group_overrides(self, grp_name: str) -> (Set[str], Set[str]):
        return self.groups_cli.get_group_overrides(grp_name)


def load_coordinator(conf: CoordinatorConf) -> Coordinator:
    coo_cls: Type[Coordinator] = utils.find_plugin(
        group='flaggery.coordinators',
        name=conf.type,
        exc_factory_none=lambda _, name: ConfigurationError(f"No coordinator for type {conf.type}"),
        exc_factory_multi=lambda _, name: ConfigurationError(f"Multiple coordinators for type {conf.type}")
    )
    return coo_cls.from_conf(conf)
