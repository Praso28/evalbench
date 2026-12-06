import numpy as np
import pytest

from evalbench.core.evaluator import EvalResult, Evaluator


class Sphere(Evaluator):
    """Cheap toy problem: maximise -||x - 0.3||^2 on [0, 1]^d. Optimum score 0."""

    problem_id = "sphere"
    version = "1"

    def __init__(self, d: int = 5):
        self.d = d
        self.calls = 0

    @property
    def dim(self):
        return self.d

    @property
    def bounds(self):
        return np.zeros(self.d), np.ones(self.d)

    def evaluate(self, candidate, seed=0):
        self.calls += 1
        return EvalResult(-float(np.sum((np.asarray(candidate) - 0.3) ** 2)), True, {})


@pytest.fixture
def sphere():
    return Sphere()
