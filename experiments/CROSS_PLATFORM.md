# Windows vs Linux: where the runs part ways

The committed quick run was made on Windows. CI (Linux, GitHub Actions) reruns the same quick config. Each
platform replays itself exactly: CI runs the config twice and both runs match trace for trace. Across
platforms they don't: CI run 47707364912 (commit `c4d17d4`) reported 0 of 8 circle-packing traces identical,
with final best scores up to 0.00845 apart (py3.11) and 0.0474 apart (py3.12).

The traces behind this page are saved in [`data/cross_platform/`](data/cross_platform): the Windows quick run
as committed at `c4d17d4`, and the `results/ci_a` traces from that CI run's two artifacts
(`quick-report-py3.11`, `quick-report-py3.12`). That code is evaluator v2, the float validator.

Command:

```
python experiments/cross_platform.py experiments/data/cross_platform/windows experiments/data/cross_platform/linux_py311 experiments/data/cross_platform/linux_py312
```


### experiments/data/cross_platform/windows (Windows-10-10.0.26300-SP0, numpy 2.4.6, scipy 1.17.1) vs experiments/data/cross_platform/linux_py311 (Linux-7.0.0-1020-azure-x86_64-with-glibc2.43, numpy 2.4.6, scipy 1.17.1)

| problem | algorithm | seed | first differing call | diff there | max diff, same candidate | final best diff |
|---|---|---:|---:|---:|---:|---:|
| circle_packing | basin_hopping | 0 | 0 | 1.28 | 1.28 | 0.00845 |
| circle_packing | basin_hopping | 1 | 0 | 2.34e-12 | 2.34e-12 | 2.34e-12 |
| circle_packing | evolutionary | 0 | 2 | 2.2e-14 | 2.2e-14 | 0 |
| circle_packing | evolutionary | 1 | 4 | 2e-14 | 2e-14 | 0 |
| circle_packing | multistart_slsqp | 0 | 0 | 1.28 | 1.28 | 6.22e-15 |
| circle_packing | multistart_slsqp | 1 | 0 | 2.34e-12 | 2.34e-12 | 2.47e-12 |
| circle_packing | random | 0 | 2 | 2.2e-14 | 2.6e-14 | 0 |
| circle_packing | random | 1 | 4 | 2e-14 | 2.6e-14 | 2.22e-16 |
| ns3_detector | evolutionary | 0 | identical | - | - | 0 |
| ns3_detector | evolutionary | 1 | identical | - | - | 0 |
| ns3_detector | random | 0 | identical | - | - | 0 |
| ns3_detector | random | 1 | identical | - | - | 0 |
| ns3_detector_robust | evolutionary | 0 | identical | - | - | 0 |
| ns3_detector_robust | evolutionary | 1 | identical | - | - | 0 |
| ns3_detector_robust | random | 0 | identical | - | - | 0 |
| ns3_detector_robust | random | 1 | identical | - | - | 0 |

### experiments/data/cross_platform/windows (Windows-10-10.0.26300-SP0, numpy 2.4.6, scipy 1.17.1) vs experiments/data/cross_platform/linux_py312 (Linux-7.0.0-1020-azure-x86_64-with-glibc2.43, numpy 2.5.5, scipy 1.18.1)

| problem | algorithm | seed | first differing call | diff there | max diff, same candidate | final best diff |
|---|---|---:|---:|---:|---:|---:|
| circle_packing | basin_hopping | 0 | 0 | 1.28 | 1.28 | 0.0474 |
| circle_packing | basin_hopping | 1 | 0 | 5.33e-15 | 5.33e-15 | 5.33e-15 |
| circle_packing | evolutionary | 0 | 2 | 2.2e-14 | 2.2e-14 | 0 |
| circle_packing | evolutionary | 1 | 4 | 2e-14 | 2e-14 | 0 |
| circle_packing | multistart_slsqp | 0 | 0 | 1.28 | 1.28 | 2.35e-12 |
| circle_packing | multistart_slsqp | 1 | 0 | 5.33e-15 | 5.33e-15 | 2.5e-12 |
| circle_packing | random | 0 | 2 | 2.2e-14 | 2.6e-14 | 0 |
| circle_packing | random | 1 | 4 | 2e-14 | 2.6e-14 | 2.22e-16 |
| ns3_detector | evolutionary | 0 | 5 | 1.11e-16 | 1.11e-16 | 1.11e-16 |
| ns3_detector | evolutionary | 1 | 1 | 1.11e-16 | 1.11e-16 | 0 |
| ns3_detector | random | 0 | 5 | 1.11e-16 | 1.11e-16 | 1.11e-16 |
| ns3_detector | random | 1 | 1 | 1.11e-16 | 1.11e-16 | 0 |
| ns3_detector_robust | evolutionary | 0 | 2 | 1.11e-16 | 1.11e-16 | 1.11e-16 |
| ns3_detector_robust | evolutionary | 1 | 2 | 1.11e-16 | 1.11e-16 | 0 |
| ns3_detector_robust | random | 0 | 2 | 1.11e-16 | 1.11e-16 | 1.11e-16 |
| ns3_detector_robust | random | 1 | 2 | 1.11e-16 | 1.11e-16 | 0 |

## What this shows

- **Not a package-version effect.** The py3.11 job had the same numpy 2.4.6 and scipy 1.17.1 as the Windows
  machine and still differs. The py3.12 job (numpy 2.5.5, scipy 1.18.1) differs in the same places.
- **ns3 is bitwise portable across operating systems** with the same package versions (py3.11: all
  identical). With newer numpy (py3.12) its scores differ by 1.11e-16, one rounding step of the macro-F1
  average, and the final best scores by at most that.
- **Circle packing, random search:** the candidates are identical on both platforms (numpy's generator is
  platform-independent), but 51 to 60 of the 300 scores per run differ, by at most 2.6e-14. That is the LP radii
  differing in the last bits, which can change the margin the validator accepts (26 circles x 1e-15
  = 2.6e-14). The final best differed by at most 2.22e-16.
- **Evolutionary search** sees the same tiny differences, but in these short quick runs (300 calls) they
  never changed a selection decision: the final best is identical.
- **The SLSQP arms differ from the first call, sometimes by a lot.** Multistart SLSQP seed 0, first
  refinement: 2.548245 on Windows, 1.265407 on Linux. Seed 1, second refinement: 1.579403 on Windows,
  2.570384 on Linux. The low numbers are the *unrefined start*: `slsqp_refine` falls back to the start when
  SLSQP reports failure. So SLSQP's success flag flipped between platforms, in both directions. Last-bit
  differences inside the solver change its path, and on borderline starts that decides success or failure.
- **Basin hopping carries the flip forward.** It builds on its pool, so a different first refinement
  changes everything after it: final best 2.611604 vs 2.603154 (py3.11) and 2.564245 (py3.12) for seed 0.
  Multistart SLSQP restarts from scratch each time, so its final best happened to agree within 2.5e-12.

The run-by-run values come from the saved traces, e.g.
`python -c "import json;[print(t['algorithm'],t['seed'],[round(s,6) for s in t['scores']]) for t in map(json.loads,open('experiments/data/cross_platform/windows/circle_packing/traces.jsonl')) if 'slsqp' in t['algorithm'] or 'basin' in t['algorithm']]"`.

## Is another platform just another seed?

Command (evaluator v3, run after the final demo; reference = `results/demo`, commit `3162d88`):

```
python experiments/ulp_amplification.py results/demo
```

The script imitates the platform difference locally: every LP radius is nudged by one ulp, up or down,
the direction taken from a hash of the centres and a salt (salts 1, 2, 3). Each circle-packing arm of the
demo is rerun on seeds 0-4 with no cache, and its final best is compared with the committed run. "Runs
changed" counts final bests that moved by more than 1e-9.

| algorithm | seed std (reference) | mean abs diff, nudged vs reference | max abs diff | runs changed | mean (reference) | mean (nudged, all salts) |
|---|---:|---:|---:|---:|---:|---:|
| random | 0.035535 | 4.44e-17 | 2.22e-16 | 0/15 | 1.819074 | 1.819074 |
| evolutionary | 0.039314 | 8.88e-17 | 4.44e-16 | 0/15 | 2.417232 | 2.417232 |
| cmaes | 0.040827 | 0 | 0 | 0/15 | 2.519596 | 2.519596 |
| multistart_slsqp | 0.003687 | 0.000449 | 0.00257 | 6/15 | 2.619815 | 2.619660 |
| basin_hopping | 0.003115 | 0.00256 | 0.00753 | 11/15 | 2.628953 | 2.631026 |

Per run (final best score):

| algorithm | seed | reference | salt 1 | salt 2 | salt 3 |
|---|---:|---:|---:|---:|---:|
| multistart_slsqp | 0 | 2.614794 | 2.614794 | 2.614794 | 2.614794 |
| multistart_slsqp | 1 | 2.617525 | 2.617525 | 2.617567 | 2.617567 |
| multistart_slsqp | 2 | 2.621920 | 2.621920 | 2.621920 | 2.619347 |
| multistart_slsqp | 3 | 2.620700 | 2.620700 | 2.622816 | 2.620700 |
| multistart_slsqp | 4 | 2.624138 | 2.624138 | 2.622763 | 2.623558 |
| basin_hopping | 0 | 2.630588 | 2.630788 | 2.633035 | 2.634292 |
| basin_hopping | 1 | 2.630730 | 2.631350 | 2.635983 | 2.627107 |
| basin_hopping | 2 | 2.624405 | 2.631937 | 2.624405 | 2.629585 |
| basin_hopping | 3 | 2.631937 | 2.631937 | 2.631937 | 2.631937 |
| basin_hopping | 4 | 2.627107 | 2.630328 | 2.631937 | 2.628825 |

(The random, evolutionary and CMA-ES rows are all equal to the reference to six decimals; the full table
is printed by the command.)

- **The black-box arms are immune here.** Random search never looks at the scores to choose candidates.
  For evolutionary search and CMA-ES the nudge did not change where any of the 30 runs ended: the final
  best moved by at most 4.44e-16, which is the nudge itself.
- **For basin hopping a one-ulp nudge acts like a new seed.** 11 of 15 nudged runs ended somewhere else;
  the mean move (0.00256) is about the size of the spread across seeds (std 0.003115). The nudged runs
  include one at 2.635983, the best basin seen in the study, from a seed whose reference run ended at
  2.630730.
- **Multistart SLSQP is in between:** 6 of 15 runs moved, mean move 0.000449, about an eighth of the seed
  spread.

So for the SLSQP-based arms, a single run's final score is not a property of the code and the seed alone;
it also depends on the last bits of the floating-point arithmetic. A claim about one of these arms should
rest on several seeds (see `reports/study/REPORT.md`, 20 seeds), not on one run, and an exact-replay check
of these arms is only meaningful on one platform.

## How often does one SLSQP refinement fail?

Command:

```
python experiments/slsqp_failures.py
```

40 uniform random starts (numpy seed 123), each refined once exactly as in `local_search.slsqp_refine`,
except that the starting radii are the LP radii times a scale. A failure makes `slsqp_refine` fall back
to the unrefined start, so that refinement is wasted.

| starting radii | fallbacks / 40 | SLSQP status of failures | mean score | median | max |
|---|---:|---|---:|---:|---:|
| LP radii x 1.0 | 8 | 4: 8 | 2.3182 | 2.5857 | 2.615926 |
| LP radii x 0.9 | 11 | 4: 11 | 2.2366 | 2.5792 | 2.616947 |
| LP radii x 0.5 | 9 | 4: 9 | 2.3047 | 2.5831 | 2.618315 |
| LP radii x 0.0 | 18 | 4: 18 | 1.9991 | 2.5313 | 2.610874 |

SLSQP status 4 = "Inequality constraints incompatible" (scipy).

- With the starting radii the arms use (LP radii x 1.0), **8 of 40 refinements fail**, every one with
  status 4. That is the branch that flipped between Windows and Linux above.
- Shrinking the starting radii does not help: the current start (x 1.0) has the fewest failures and the
  highest mean of the four tried, and zero radii fail most often (18 of 40). I did not change the arms.
- Not measured: whether a different SLSQP formulation (for example squared-distance constraints scaled
  differently, or a feasibility pre-pass) would remove the failures.
