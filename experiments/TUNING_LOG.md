# Hyperparameter exploration (circle packing)

Settings for the evolutionary search were chosen here, on **tuning seeds 100–102**.
The reported runs use seeds 0–4, which were never used for tuning.

Machine: my Windows 11 laptop, 18 logical CPUs, Python 3.11.9. Raw output pasted unedited.

## Run 1: budget 2000, all four configs

Command: `python experiments/explore_circle_packing.py 2000 random,evo_block,evo_geom,evo_geom_lowmut`
(the first run used a hard-coded budget of 2000 and all configs; the script was then parameterised)

```
random             seed=100 best=1.776553 wall=9.4s
random             seed=101 best=1.699104 wall=9.7s
random             seed=102 best=1.789192 wall=8.7s
evo_block          seed=100 best=2.192075 wall=10.1s
evo_block          seed=101 best=2.191565 wall=9.3s
evo_block          seed=102 best=2.220594 wall=10.6s
evo_geom           seed=100 best=2.167202 wall=10.5s
evo_geom           seed=101 best=2.128295 wall=9.4s
evo_geom           seed=102 best=2.051813 wall=10.5s
evo_geom_lowmut    seed=100 best=2.166798 wall=9.6s
evo_geom_lowmut    seed=101 best=2.219977 wall=10.8s
evo_geom_lowmut    seed=102 best=2.310566 wall=10.9s
```

## Run 2: budget 10000, two finalists

Command: `python experiments/explore_circle_packing.py 10000 evo_block,evo_geom_lowmut`

```
evo_block          seed=100 best=2.431132 wall=35.6s
evo_block          seed=101 best=2.395314 wall=36.1s
evo_block          seed=102 best=2.419771 wall=35.2s
evo_geom_lowmut    seed=100 best=2.262901 wall=36.6s
evo_geom_lowmut    seed=101 best=2.302484 wall=35.6s
evo_geom_lowmut    seed=102 best=2.417405 wall=36.1s
```

## Decision

`evo_block` (block crossover keeping each circle's (x, y) together, mutation rate 0.2, sigma0 0.1)
was best on all three tuning seeds at 10000 evaluations, so the demo uses it. The geometric
crossover is kept in the code but is not used in the demo.

## Run 3: multistart SLSQP, 150 starts, maxiter 200 vs 500

Command: `python experiments/explore_circle_packing.py 150 slsqp_it200,slsqp_it500`
(6 runs in parallel; "budget" here is the number of SLSQP starts)

```
slsqp_it200        seed=100 best=2.620255 wall=73.5s
slsqp_it200        seed=101 best=2.621863 wall=69.6s
slsqp_it200        seed=102 best=2.622055 wall=83.6s
slsqp_it500        seed=100 best=2.620255 wall=73.9s
slsqp_it500        seed=101 best=2.621863 wall=70.4s
slsqp_it500        seed=102 best=2.622055 wall=83.6s
```

maxiter made no difference (SLSQP converged in under 200 iterations every time). 150 starts took
70-84 s per run here, longer than an evolutionary run in the committed demo (about 61 s, from
results/demo at commit ae27c9e), so the demo gives SLSQP **100 starts** with maxiter 500. Its
measured seconds per run are reported next to the other arms.

## Run 4: basin hopping vs multistart SLSQP, 100 refinements each

Command: `python experiments/explore_circle_packing.py 100 slsqp,bh_mix,bh_jitter02,bh_jitter05,bh_relocate2`
(15 runs in parallel; budget = SLSQP refinements, one evaluator call each)

```
slsqp              seed=100 best=2.620255 wall=46.2s
slsqp              seed=101 best=2.621863 wall=42.4s
slsqp              seed=102 best=2.622055 wall=47.0s
bh_mix             seed=100 best=2.630946 wall=33.8s
bh_mix             seed=101 best=2.635957 wall=28.9s
bh_mix             seed=102 best=2.629811 wall=32.2s
bh_jitter02        seed=100 best=2.631704 wall=28.0s
bh_jitter02        seed=101 best=2.630805 wall=25.0s
bh_jitter02        seed=102 best=2.623405 wall=31.0s
bh_jitter05        seed=100 best=2.635957 wall=40.5s
bh_jitter05        seed=101 best=2.635957 wall=37.9s
bh_jitter05        seed=102 best=2.635957 wall=38.5s
bh_relocate2       seed=100 best=2.630687 wall=38.4s
bh_relocate2       seed=101 best=2.628496 wall=40.3s
bh_relocate2       seed=102 best=2.625919 wall=40.3s
```

`bh_jitter05` (perturb = jitter every centre by N(0, 0.05), pool of 3, 10 initial starts) reached
the same value, 2.635957, on all three tuning seeds, and was not slower than plain multistart, so the
demo uses it with 100 refinements.

## Run 5: CMA-ES settings, 10,000 evaluations (evaluator v3)

Command: `python experiments/explore_circle_packing.py 10000 cma_s01,cma_s02,cma_s03,cma_s02_pop32,evo_block`
(15 runs in parallel)

```
cma_s01            seed=100 best=2.541143 wall=502.4s
cma_s01            seed=101 best=2.536350 wall=501.3s
cma_s01            seed=102 best=2.513685 wall=500.0s
cma_s02            seed=100 best=2.529447 wall=499.5s
cma_s02            seed=101 best=2.531653 wall=503.1s
cma_s02            seed=102 best=2.562042 wall=497.7s
cma_s03            seed=100 best=2.537996 wall=505.1s
cma_s03            seed=101 best=2.566730 wall=504.3s
cma_s03            seed=102 best=2.507427 wall=504.0s
cma_s02_pop32      seed=100 best=2.530558 wall=500.1s
cma_s02_pop32      seed=101 best=2.548586 wall=500.0s
cma_s02_pop32      seed=102 best=2.515334 wall=500.4s
evo_block          seed=100 best=2.431158 wall=504.0s
evo_block          seed=101 best=2.395340 wall=504.2s
evo_block          seed=102 best=2.419797 wall=504.4s
```

All four CMA-ES settings land between 2.507 and 2.567, well above the evolutionary search (2.395 to
2.431) and below multistart SLSQP (run 4: 2.620 to 2.622). The differences between CMA-ES settings are
within the seed spread, so the demo uses the plainest one: `sigma0 = 0.2`, default population
(4 + floor(3 ln 52) = 15).

The wall times are **not** comparable with runs 1 to 4. During this run the laptop gave background
processes about two fast cores' worth of CPU: one random-search run of 1,000 evaluations took 2.3 s alone
but 25.5 s each with 12 in parallel (measured with a throwaway script, same night). Evaluator v3 itself
costs 2.2 to 2.5 ms per call in a single process, about the same as before.

## Follow-up: were the tuning seeds lucky? (evaluator v3)

Run 4 picked `bh_jitter05` because it reached 2.635957 (2.635983 with the v3 margin) on all three tuning
seeds. On the reported seeds 0-4 it reached at most 2.631937. Two checks:

1. **Not a code mismatch.** `configs/tuning_check.json` runs seeds 100-102 through the real runner:
   2.635983084917343, 2.635983084917352 and 2.635983084917341 (`results/tuning_check`). That is the run 4
   result plus the 26 x 1e-6 margin that v3 no longer subtracts.
2. **How often do unseen seeds get there?** `configs/bh_seeds.json` runs basin hopping on seeds 20-99,
   never used before (`python -m evalbench run configs/bh_seeds.json --workers 6 --out results/bh_seeds`,
   commit `704cc64`). Together with the study's seeds 0-19 that is 100 unseen seeds.

```
python experiments/tuning_seeds.py results/tuning_check results/study results/bh_seeds
```

```
| seeds | runs | reached 2.63 | reached 2.635 | mean best | best after the 10 initial starts (mean) |
|---|---:|---:|---:|---:|---:|
| tuning (100-102) | 3 | 3 | 3 | 2.635983 | 2.611275 |
| unseen | 100 | 78 | 14 | 2.631636 | 2.610232 |

unseen seeds by run directory: study: 2/20, bh_seeds: 12/80

unseen-seed rate of reaching 2.635: 14/100 = 0.1400, Clopper-Pearson 95% [0.0787, 0.2237]
P(3 of 3 tuning seeds) at that rate: 0.00274; at the interval's upper end: 0.0112
Fisher exact, tuning 3/3 vs unseen 14/100: two-sided p = 0.003845
the 2.635983 basin itself (best >= 2.63598): tuning 3/3, unseen 13/100; Fisher exact two-sided p = 0.003167
most common final bests, unseen seeds: 2.634292 x19, 2.635983 x13, 2.632342 x9, 2.633035 x5, 2.630972 x4, 2.630060 x4

best after 10 initial starts, unseen seeds: runs that reached 2.635 mean 2.613006 (n=14), runs that did not 2.609781 (n=86); Mann-Whitney U = 699.0, p = 0.3378
tuning seeds, best after 10 initial starts: 100: 2.608006, 101: 2.616308, 102: 2.609511
```

- **The tuning seeds were unusually lucky.** 13 of 100 unseen seeds reached the 2.635983 basin, against 3
  of 3 tuning seeds (Fisher exact p = 0.003167). At the unseen rate, 3 of 3 happens with probability
  0.00274. Picking the best of four basin-hopping settings on those same three seeds (run 4) makes such
  a result more likely to be the one picked, but it remains unusual. I found no mismatch that explains it.
- **Success is not decided by the starting layouts.** The best score among the 10 initial SLSQP starts
  does not differ between runs that reached 2.635 and runs that did not (Mann-Whitney p = 0.3378).
  This fits the one-ulp experiment in [CROSS_PLATFORM.md](CROSS_PLATFORM.md): which basin a run ends in
  is decided by small differences along the way, so it behaves like a coin flip per seed.
- **The final scores cluster in a few basins.** The most common final best is 2.634292 (19 of 100), then
  2.635983 (13 of 100). One run (2.635328) passed 2.635 in a different basin.
- **Lesson for tuning:** three seeds cannot estimate a 13% success rate. A setting should be judged on
  enough seeds to see its success rate, or on a continuous measure (mean best) rather than on
  hitting the best basin.
- The run's wall time (23,519 s) is not meaningful: the laptop went into Modern Standby from 07:28 to
  13:52, waking only for a moment at 07:43 (Windows System log, Kernel-Power events 506/507) while it ran.
