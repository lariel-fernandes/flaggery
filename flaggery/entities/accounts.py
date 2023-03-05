from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


class AccountNotFound(Exception):
    def __int__(self, acc_id: int):
        super().__init__(acc_id)


class AccountExists(Exception):
    def __int__(self, acc_id: int):
        super().__init__(acc_id)


@dataclass(eq=True, kw_only=True)
class Account:
    id: int
    weight: int
    bucket_id: int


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
