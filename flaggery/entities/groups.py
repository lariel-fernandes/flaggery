from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Set

from flaggery.exceptions import GroupNotFound


@dataclass(eq=True, kw_only=True)
class Group:
    name: str
    enable_flags: Set[str]
    disable_flags: Set[str]


class GroupsClient(ABC):

    @classmethod
    @abstractmethod
    def from_conf(cls, **kwargs):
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


class InMemoryGroups(GroupsClient):

    def __init__(self, groups: List[Group] = None):
        self.groups = {g.name: g for g in groups or []}

    @classmethod
    def from_conf(cls, **kwargs):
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
