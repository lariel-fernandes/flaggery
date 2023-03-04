from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List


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
    def get_bucket_id(self, acc_id: int) -> int:
        pass

    @abstractmethod
    def get_weight(self, acc_id: int) -> int:
        pass

    @abstractmethod
    def add_account(self, acc_id: int, weight: int, bucket_id: int):
        pass

    @abstractmethod
    def update_account_weight(self, acc_id: int, weight: int):
        pass

    @abstractmethod
    def update_account_bucket(self, acc_id: int, bucket_id: int):
        pass

    @abstractmethod
    def get_bucket_accounts(self, bucket_id: int) -> List[int]:
        pass


class InMemoryAccounts(AccountsClient):

    def __int__(self, accounts: Dict[int, Account]):
        self.accounts = accounts

    def get_account(self, acc_id: int) -> Account:
        if acc := self.accounts.get(acc_id):
            return acc
        else:
            raise AccountNotFound(acc_id)

    def get_bucket_id(self, acc_id: int) -> int:
        return self.get_account(acc_id).bucket_id

    def get_weight(self, acc_id: int) -> int:
        return self.get_account(acc_id).weight

    def add_account(self, acc_id: int, weight: int, bucket_id: int):
        if acc_id in self.accounts:
            raise AccountExists(acc_id)
        self.accounts[acc_id] = Account(id=acc_id, weight=weight, bucket_id=bucket_id)

    def update_account_weight(self, acc_id: int, weight: int):
        self.get_account(acc_id).weight = weight

    def update_account_bucket(self, acc_id: int, bucket_id: int):
        self.get_account(acc_id).bucket_id = bucket_id

    def get_bucket_accounts(self, bucket_ids: List[int]) -> List[int]:
        return [acc.id for acc in self.accounts.values() if acc.bucket_id in bucket_ids]
