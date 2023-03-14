from typing import List, Tuple

import pytest

from flaggery import utils


@pytest.mark.parametrize(
    ['proportions', 'elements'],
    [
        (
            [0.6, 0.4],
            [(i, i % 20) for i in range(100)]
        ),
        (
            [0.33, 0.33, 0.34],
            [(i, i % 20) for i in range(100)]
        )
    ]
)
def test_partition_by_weight(proportions: List[float], elements: List[Tuple[int, int]]):
    weight_lookup = dict(elements)
    total_weight = sum(weight_lookup.values())
    assignments = utils.partition_by_weight(proportions, elements)
    for element_ids, expected_proportion in zip(assignments, proportions):
        actual_proportion = sum((weight_lookup.pop(e_id) for e_id in element_ids)) / total_weight
        assert abs(expected_proportion - actual_proportion) < 0.05
    assert len(weight_lookup) == 0
