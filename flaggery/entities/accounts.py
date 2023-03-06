from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Set

from flaggery.exceptions import AccountNotFound


@dataclass(eq=True, kw_only=True)
class Account:
    id: int
    weight: int
    bucket_id: int
    groups: Set[str]


class AccountsClient(ABC):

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


class InMemoryAccounts(AccountsClient):

    def __init__(self, accounts: List[Account] = None):
        self.accounts = {acc.id: acc for acc in accounts or []}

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
