import sys, time
from concurrent.futures import ProcessPoolExecutor
from evalbench.core.cache import CachedEvaluator
from evalbench.problems.circle_packing.problem import CirclePacking
from evalbench.search.base import run_search
from evalbench.problems.circle_packing.local_search import multistart_slsqp
from evalbench.search.evolutionary import evolutionary
from evalbench.search.random_search import random_search

CONFIGS = {
    "random": (random_search, {}),
    "evo_block": (evolutionary, dict(crossover="block", block=2)),
    "evo_geom": (evolutionary, dict(crossover="geometric2d")),
    "evo_geom_lowmut": (evolutionary, dict(crossover="geometric2d", mutation_rate=0.05, sigma0=0.05)),
    "slsqp_it200": (multistart_slsqp, dict(maxiter=200)),
    "slsqp_it500": (multistart_slsqp, dict(maxiter=500)),
}

def job(args):
    name, seed = args
    algo, params = CONFIGS[name]
    r = run_search(algo, name, CachedEvaluator(CirclePacking()), budget=int(sys.argv[1]), seed=seed, **params)
    return name, seed, r.best_score, r.wall_seconds

if __name__ == "__main__":
    jobs = [(n, s) for n in sys.argv[2].split(",") for s in (100, 101, 102)]
    with ProcessPoolExecutor() as ex:
        for name, seed, best, wall in ex.map(job, jobs):
            print(f"{name:18s} seed={seed} best={best:.6f} wall={wall:.1f}s")
