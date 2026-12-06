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
