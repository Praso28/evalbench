"""Random search: sample uniformly in the bounds until the budget runs out."""

import numpy as np


def random_search(objective, lower: np.ndarray, upper: np.ndarray, rng: np.random.Generator) -> None:
    while True:
        objective(lower + rng.random(len(lower)) * (upper - lower))
