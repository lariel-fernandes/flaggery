from random import random


def random_bool(proportion: float = 0.5) -> bool:
    assert 0.0 <= proportion <= 1.0
    return random() < proportion or proportion == 1.0
