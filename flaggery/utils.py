import random
from collections import defaultdict


def shuffle(_list: list) -> list:
    random.shuffle(_list)
    return _list


class keydefaultdict(defaultdict):
    def __missing__(self, key):
        if self.default_factory is None:
            raise KeyError(key)
        else:
            ret = self[key] = self.default_factory(key)
            return ret
