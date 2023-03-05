import math
import random
from collections import defaultdict
from typing import Dict, List
from queue import Queue


def shuffle(_list: list) -> list:
    random.shuffle(_list)
    return _list


def shuffled_queue(_list: list) -> Queue:
    queue = Queue(len(_list))
    for x in shuffle(_list):
        queue.put(x)
    return queue


class keydefaultdict(defaultdict):
    def __missing__(self, key):
        if self.default_factory is None:
            raise KeyError(key)
        else:
            ret = self[key] = self.default_factory(key)
            return ret


def partition_by_weight(partition_proportions: List[float], *weighed_elements: (int, int)) -> List[List[int]]:
    num_partitions = len(partition_proportions)
    assert num_partitions >= 2
    total_weight = sum(e_wg for _, e_wg in weighed_elements)
    curr_weights = [0] * num_partitions
    target_weights = [math.floor(total_weight * proportion) for proportion in partition_proportions]
    assignments = [list()] * num_partitions
    queue = shuffled_queue(weighed_elements)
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
        if stuck:
            part_idx = random.randint(0, num_partitions - 1)
            element_id, element_weight = queue.get()
            assignments[part_idx].append(element_id)
            curr_weights[part_idx] += element_weight
    return assignments
