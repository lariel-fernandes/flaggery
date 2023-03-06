import math
import random
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from queue import Queue, LifoQueue
from threading import Thread
from typing import Tuple, List, Any


def shuffle(_list: list) -> list:
    random.shuffle(_list)
    return _list


def shuffled_queue(_list: list, lifo: bool = False) -> Queue:
    if lifo:
        queue = LifoQueue(len(_list))
    else:
        queue = Queue(len(_list))
    for x in shuffle(_list):
        queue.put(x)
    return queue


def shuffled_stack(_list: list) -> Queue:
    return shuffled_queue(_list, lifo=True)


class keydefaultdict(defaultdict):
    def __missing__(self, key):
        if self.default_factory is None:
            raise KeyError(key)
        else:
            ret = self[key] = self.default_factory(key)
            return ret


def partition_by_weight(partition_proportions: List[float], weighed_elements: List[Tuple[int, int]]) -> List[List[int]]:
    num_partitions = len(partition_proportions)
    assert num_partitions >= 2
    assert sum(partition_proportions) == 1.0
    total_weight = sum(e_wg for _, e_wg in weighed_elements)
    curr_weights = [0] * num_partitions
    target_weights = [math.floor(total_weight * proportion) for proportion in partition_proportions]
    assignments = [list() for _ in range(num_partitions)]
    queue = shuffled_stack(weighed_elements)
    while queue.qsize() > 0:
        stuck = True
        for part_idx in range(num_partitions):
            element_id, element_weight = queue.get()
            if curr_weights[part_idx] + element_weight <= target_weights[part_idx]:
                assignments[part_idx].append(element_id)
                curr_weights[part_idx] += element_weight
                stuck = False
            else:
                queue.put((element_id, element_weight))
            if queue.qsize() <= 0:
                break
        if stuck and queue.qsize() >= 0:
            element_id, element_weight = queue.get()
            min_error = sys.maxsize
            chosen_part = None
            for part_idx in range(num_partitions):
                error = curr_weights[part_idx] + element_weight - target_weights[part_idx]
                if error < min_error:
                    min_error = error
                    chosen_part = part_idx
            assignments[chosen_part].append(element_id)
            curr_weights[chosen_part] += element_weight
    return assignments


@dataclass(eq=True, kw_only=True, frozen=True)
class CachedVal:
    value: Any
    expiration: datetime

    @property
    def expired(self) -> bool:
        return datetime.now() > self.expiration


class CacheTool:

    def __init__(self, expiry_sec: int, cleanup_interval_sec: int):
        self.expiry_sec = expiry_sec
        self.cleanup_interval_sec = cleanup_interval_sec
        self.cache = defaultdict(lambda: dict())
        self.cleanup_thread = Thread(target=self.cleanup_cycle)
        self.cleanup_thread.start()

    def cleanup_cycle(self):
        while True:
            time.sleep(self.cleanup_interval_sec)
            self.cleanup()

    def cleanup(self):
        for cache_space in self.cache.values():
            expired_keys = [k for k, v in cache_space.items() if v.expired]
            for key in expired_keys:
                cache_space.pop(key, None)

    def get_or_compute(self, keyspace: str, method: callable, args):
        cache = self.cache[keyspace]
        if (cached := cache.get(args)) and not cached.expired:
            return cached.value
        else:
            retval = method(*args)
            cache[args] = CachedVal(
                value=retval,
                expiration=datetime.now() + timedelta(seconds=self.expiry_sec)
            )
            return retval
