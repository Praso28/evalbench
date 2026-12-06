import sys, time
from concurrent.futures import ProcessPoolExecutor
from evalbench.core.cache import CachedEvaluator
from evalbench.problems.circle_packing.problem import CirclePacking
from evalbench.search.base import run_search
from evalbench.problems.circle_packing.local_search import basin_hopping, multistart_slsqp
from evalbench.search.evolutionary import evolutionary
from evalbench.search.random_search import random_search
from evalbench.search.cmaes import cmaes

CONFIGS = {
    "random": (random_search, {}),
    "evo_block": (evolutionary, dict(crossover="block", block=2)),
    "evo_geom": (evolutionary, dict(crossover="geometric2d")),
    "evo_geom_lowmut": (evolutionary, dict(crossover="geometric2d", mutation_rate=0.05, sigma0=0.05)),
    "slsqp_it200": (multistart_slsqp, dict(maxiter=200)),
    "slsqp_it500": (multistart_slsqp, dict(maxiter=500)),
    "slsqp": (multistart_slsqp, {}),
    "bh_mix": (basin_hopping, dict(perturb="mix")),
    "bh_jitter02": (basin_hopping, dict(perturb="jitter", sigma=0.02)),
    "bh_jitter05": (basin_hopping, dict(perturb="jitter", sigma=0.05)),
    "bh_relocate2": (basin_hopping, dict(perturb="relocate", relocate=2)),
    "cma_s01": (cmaes, dict(sigma0=0.1)),
    "cma_s02": (cmaes, dict(sigma0=0.2)),
    "cma_s03": (cmaes, dict(sigma0=0.3)),
    "cma_s02_pop32": (cmaes, dict(sigma0=0.2, popsize=32)),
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
