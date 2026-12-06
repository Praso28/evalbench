"""Simple evolutionary search: tournament selection, crossover, Gaussian
mutation with a shrinking step size, and elitism.

Crossover options:
- "block": uniform crossover over gene blocks of `block` coordinates
  (block=2 keeps each circle's (x, y) together).
- "geometric2d": for point sets in the unit square. A random line splits the
  square; the child takes parent A's points on one side and fills the rest with
  parent B's points from the other side (nearest to the line first). Index order
  of circles is arbitrary, so this is more meaningful than index-wise mixing.
"""

from __future__ import annotations

import numpy as np


def _block_crossover(a, b, rng, block):
    mask = np.repeat(rng.random(len(a) // block) < 0.5, block)
    return np.where(mask, a, b)


def _geometric2d_crossover(a, b, rng):
    pa, pb = a.reshape(-1, 2), b.reshape(-1, 2)
    n = len(pa)
    theta = rng.uniform(0, np.pi)
    normal = np.array([np.cos(theta), np.sin(theta)])
    offset = rng.uniform(0.2, 0.8) * normal  # line passes through a random point
    sa = (pa - offset) @ normal
    sb = (pb - offset) @ normal
    take_a = pa[sa >= 0]
    need = n - len(take_a)
    order = np.argsort(sb)  # most negative side first, then the closest positive ones
    child = np.vstack([take_a, pb[order[:need]]]) if need > 0 else take_a[:n]
    return child.reshape(-1)


def evolutionary(
    objective,
    lower: np.ndarray,
    upper: np.ndarray,
    rng: np.random.Generator,
    pop_size: int = 32,
    elites: int = 2,
    tournament: int = 3,
    crossover: str = "block",
    block: int = 1,
    crossover_rate: float = 0.7,
    mutation_rate: float = 0.2,
    sigma0: float = 0.1,
    sigma_min: float = 0.002,
    sigma_decay: float = 0.97,
    initial_population: list[np.ndarray] | None = None,
    on_generation=None,
) -> None:
    span = upper - lower
    dim = len(lower)
    pop = [np.asarray(x, dtype=float) for x in (initial_population or [])][:pop_size]
    while len(pop) < pop_size:
        pop.append(lower + rng.random(dim) * span)
    fit = np.array([objective(x) for x in pop])

    gen = 0
    while True:
        gen += 1
        sigma = max(sigma_min, sigma0 * sigma_decay**gen)
        order = np.argsort(-fit, kind="stable")
        new_pop = [pop[i] for i in order[:elites]]
        new_fit = [fit[i] for i in order[:elites]]

        def select():
            idx = rng.choice(pop_size, size=tournament, replace=False)
            return pop[idx[np.argmax(fit[idx])]]

        while len(new_pop) < pop_size:
            p1, p2 = select(), select()
            if rng.random() < crossover_rate:
                if crossover == "geometric2d":
                    child = _geometric2d_crossover(p1, p2, rng)
                else:
                    child = _block_crossover(p1, p2, rng, block)
            else:
                child = p1.copy()
            mask = rng.random(dim) < mutation_rate
            if not mask.any():
                mask[rng.integers(dim)] = True
            child = child + mask * rng.normal(0.0, sigma, dim) * span
            child = np.clip(child, lower, upper)
            new_pop.append(child)
            new_fit.append(objective(child))
        pop, fit = new_pop, np.array(new_fit)
        if on_generation is not None:
            on_generation(gen, pop, fit)
