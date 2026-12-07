# How far is a found packing from the exact optimum of its basin?

A search returns a float packing near a local optimum. `experiments/basin_precision.py` finds which
constraints are tight (float slack below 1e-9), solves those equalities by Newton's method in 60-digit
decimal arithmetic, checks the KKT multipliers, then rounds the solution to floats and shrinks radii by
whole ulps until the exact validator accepts it. Method details are in the script's docstring.

Command (evaluator v3 results, commit `704cc64`):

```
python experiments/basin_precision.py results/demo/circle_packing/best_packing.json results/study/circle_packing/best_packing.json
```

Output:

```
### results\demo\circle_packing\best_packing.json

- input float sum of radii (fsum): 2.6319368975090747
- n: 26
- active_walls: 20
- active_pairs: 58
- unknowns: 78
- newton_iterations: 3
- max_residual: 8.000e-61
- max_move_from_float: 1.593e-14
- sum_radii_50_digits: 2.63193689750932285264271975344970482682593462141240
- min_radius: 6.730230e-2
- min_multiplier: 9.197567e-2
- kkt: all multipliers > 0: strict local maximum
- certified: {'ulps_shrunk': 4, 'float_sum_fsum': '2.631936897509321', 'exact_sum_of_float_radii': '2.631936897509321179877694873994', 'gap_to_basin_optimum': '1.673e-15'}

### results\study\circle_packing\best_packing.json

- input float sum of radii (fsum): 2.6359830849173482
- n: 26
- active_walls: 20
- active_pairs: 58
- unknowns: 78
- newton_iterations: 3
- max_residual: 8.000e-61
- max_move_from_float: 1.428e-14
- sum_radii_50_digits: 2.63598308491760778318656948544348173039667679827447
- min_radius: 6.918068e-2
- min_multiplier: 2.082560e-2
- kkt: all multipliers > 0: strict local maximum
- certified: {'ulps_shrunk': 4, 'float_sum_fsum': '2.6359830849176062', 'exact_sum_of_float_radii': '2.635983084917606175667792456352', 'gap_to_basin_optimum': '1.608e-15'}
```

The differences below were computed from these printed values with Python's `decimal` module.

## What this shows

- **Both packings are strict local maxima with a square active set:** 20 wall contacts + 58 pair contacts
  = 78 = 3 x 26 unknowns, Newton converges in 3 steps, and every KKT multiplier is positive. Both have 16
  circles touching the boundary and 10 inside.
- **Polishing is not where the score is.** The searched floats sit 2.48e-13 (demo) and 2.60e-13 (study)
  below their basin's exact optimum; the certified floats close that to 1.7e-15 and 1.6e-15. The gap
  *between* the two basins is 0.00404618740828 (study best minus demo best). Getting a better score is a
  question of reaching a better basin, not of finishing the one you are in.
- **Which seeds reach the better basin.** The study best is basin hopping seed 14 (2.6359830849173482).
  Seed 12 ended at 2.6359830849173465 and the three tuning seeds 100-102 (`results/tuning_check`) at
  2.635983084917343, ...352 and ...341: the same score to 13 significant digits, so very likely the same
  basin (possibly mirrored or rotated; I only analysed seed 14). The demo's five seeds (0-4) did not reach it.

## Comparison with published values (no record claim)

I read [Packomania's table of variable-size circles in a square, maximised sum of radii](https://packomania.com/csqv/csqv.html)
on 7 Dec 2026 (page last updated 17-Nov-2026). Its N = 26 row lists sum of radii **2.635983084919**, with 78
contacts, 16 circles on the boundary and 10 in the core. I did not download its coordinate file, so I have
not checked whether it is the same packing, and the page states no verification tolerance.

- The study best's basin optimum, 2.6359830849176078 (to 17 significant digits), is 1.39e-12 below the
  printed Packomania value. The contact counts (78 / 16 / 10) are the same, but that alone means little:
  at n = 32 a worse packing has exactly Packomania's counts too ([N32.md](N32.md)). The value agreeing to
  1.39e-12 is consistent with the same packing, but not a check of it; the last-digit difference is not explained (rounding or a verifier
  tolerance are possibilities I did not test).
- It is 5.38e-6 above ShinkaEvolve's reported 2.63597770931127 (checked there with atol 1e-7) and 1.20e-4
  above AlphaEvolve's 2.63586276 as cited in CodeEvolve. Both are listed in [REFERENCES.md](REFERENCES.md)
  and were not re-verified.

So evalbench's plain basin hopping, with no learned or LLM component, reaches the value Packomania lists
as best known on some seeds (2 of 20 in the study). That is a statement about this harness, not a new
result: the packing is already published.

Not checked: Packomania's coordinates under the exact validator (needs a download I did not make).
