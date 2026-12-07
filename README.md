# evalbench

[![CI](https://github.com/Praso28/evalbench/actions/workflows/ci.yml/badge.svg)](https://github.com/Praso28/evalbench/actions/workflows/ci.yml)

You give it a problem and an eval. It searches for candidate solutions against that eval and measures how much they improve over a baseline. The arms are random search, evolutionary search, CMA-ES and, for circle packing, multistart SLSQP and basin hopping. Arms are compared at equal evaluations or at measured compute, with an exact-replay check. The demo uses 5 seeds per arm; a separate study uses 20.

Two problems:

1. **Circle packing, n = 26**: place 26 circles in the unit square and maximise the sum of their radii. An independent validator checks every packing in exact arithmetic.
2. **Detector threshold tuning for [ns3-agentic](https://github.com/Praso28/ns3-agentic)** (my earlier project): tune the 11 anomaly thresholds of its fault detector. The eval runs the repo's own unmodified code, tunes on one set of scenarios and reports on scenarios the search never saw.

Every number below comes from one of three sources:
- [`reports/REPORT.md`](reports/REPORT.md): the demo, 5 seeds. Generated from [`results/demo/`](results/demo) by `python -m evalbench demo --no-cache --workers 6` at code commit `3162d88`.
- [`reports/study/REPORT.md`](reports/study/REPORT.md): 20 seeds. Generated from [`results/study/`](results/study) by `python -m evalbench run configs/study.json --workers 6 --out results/study` at the same commit.
- A write-up in [`experiments/`](experiments) that gives its own command.

Both reports were regenerated with `python -m evalbench report <run dir> --report-dir <dir>` after a wording change in the report builder. No numbers changed.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m evalbench demo           # both problems -> results/demo/ and reports/REPORT.md
python -m pytest                   # 129 tests
```

`demo` clones ns3-agentic at its pinned commit into `third_party/` if it isn't there already. Use `--no-fetch` to skip that, or set `NS3_AGENTIC_PATH` to use your own copy. If the repo isn't available, that problem is marked "Not run" in the report and its tests are skipped. `python -m evalbench demo --quick` runs the same pipeline with tiny budgets. The committed quick run took 34.8 s (`reports/quick/REPORT.md`).

On my laptop (18 logical CPUs, 6 worker processes) the committed demo took **1617.7 s** (`results/demo/manifest.json`). The previous demo (evaluator v2, no CMA-ES arm, 16 workers) took 952.5 s (`results/demo/manifest.json` at commit `c4d17d4`). These times can't be compared: during this session the laptop gave background processes only about two fast cores' worth of CPU ([TUNING_LOG run 5](experiments/TUNING_LOG.md)), which is also why I used 6 workers. Dependencies: numpy, scipy, matplotlib.

## Results

### 1. Circle packing, n = 26

| arm | evaluator calls per run | mean s per run (demo, 5 seeds, no cache) | mean best, 20 seeds | std | min | max | runs reaching 2.63 | runs reaching 2.635 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| basin hopping (on SLSQP) | 100 | 55.7 | 2.631119 | 0.002917 | 2.624405 | 2.635983 | 14/20 | 2/20 |
| multistart SLSQP | 100 | 107.5 | 2.622050 | 0.004605 | 2.614794 | 2.633035 | 2/20 | 0/20 |
| CMA-ES | 10000 | 178.0 | 2.520021 | 0.035686 | 2.443928 | 2.578513 | 0/20 | 0/20 |
| evolutionary | 10000 | 186.7 | 2.418824 | 0.036537 | 2.350415 | 2.483161 | 0/20 | 0/20 |
| random | 10000 | 219.3 | 1.789125 | 0.032252 | 1.738075 | 1.856125 | 0/20 | 0/20 |

Seeds 0–4 of the study repeat the demo's runs and give identical final scores. The demo's own 5-seed table is in `reports/REPORT.md`; its best is 2.631937.

- **Fair comparison:** random search, evolutionary search and CMA-ES get exactly equal evaluator calls. The two SLSQP-based arms do many solver steps per evaluator call, so they get equal *SLSQP runs* (100 each) and are compared with the others on measured time. Both took less time per run than the black-box arms in this demo; that did not hold at n = 32 (below).
- **Each arm beats the one below it** (20 seeds; Mann-Whitney U, two-sided; mean difference with a 95% bootstrap interval):

  | comparison | seeds won | p | mean difference [95% interval] |
  |---|---:|---:|---|
  | basin hopping vs multistart SLSQP | 18 of 20 | 5.166e-06 | +0.009070 [+0.006665, +0.011313] |
  | multistart SLSQP vs CMA-ES | 20 of 20 | 6.796e-08 | +0.102029 [+0.086637, +0.117186] |
  | CMA-ES vs evolutionary | 20 of 20 | 1.918e-07 | +0.101197 [+0.079436, +0.123632] |
  | evolutionary vs random | 20 of 20 | 6.796e-08 | +0.629699 [+0.607862, +0.650329] |

  In the 5-seed demo, every pair is 5 of 5 with p = 0.007937, the smallest p-value the test can give with 5 runs per arm.
- **Targets fixed before the study ran:** 2.63 and 2.635. Only basin hopping reached 2.635: on 2 of 20 seeds, at a median of 41.5 evaluator calls.
- **Best packing found: sum of radii 2.635983** (basin hopping, study seed 14). The independent validator accepts it. Circles: [`results/study/circle_packing/best_packing.json`](results/study/circle_packing/best_packing.json).
- **This is not a new record.** [Packomania](https://packomania.com/csqv/csqv.html) lists 2.635983084919 for n = 26 as the best known (read 7 Dec 2026). The exact optimum of our packing's basin is 2.6359830849176078, which is 1.39e-12 below that. It also has the same contact counts (78 contacts, 16 circles on the boundary, 10 inside), though that alone means little: at n = 32 a worse packing matches Packomania's counts too. I did not download Packomania's coordinates, so it is not checked that it is the same packing. See [`experiments/BASIN_PRECISION.md`](experiments/BASIN_PRECISION.md) and [`experiments/REFERENCES.md`](experiments/REFERENCES.md).
- **What made the difference:** the black-box arms move centres and let the LP pick radii. CMA-ES does this much better than my evolutionary search, so the evolutionary arm is not a strong black-box baseline; CMA-ES is. SLSQP follows the gradient of all centres and radii together until nothing can grow. Basin hopping then stops throwing that work away: it nudges the best layouts found so far and re-runs SLSQP from there, instead of always restarting from random.

- **n = 32, untuned** ([`experiments/N32.md`](experiments/N32.md), 5 seeds, the n = 26 settings unchanged): the same ordering, every pair 5 of 5. Best 2.933600 (basin hopping), 0.005972501 below the 2.939572771205 that Packomania lists. The time ordering did *not* carry over: there, the black-box arms took less time per run than multistart SLSQP.

![circle packing convergence, 20 seeds](reports/study/figures/circle_packing_convergence.png)
![best packing](reports/study/figures/circle_packing_best.png)

### 2. ns3-agentic detector tuning (500 evaluations per run, 5 seeds)

Score: macro-F1 per time step over {NONE, F1 node failure, F2 congestion, F3 link degradation}. The search only sees the train split.

| split | default thresholds | evolutionary, tuned (mean ± std) | random, tuned (mean ± std) |
|---|---:|---:|---:|
| train (searched on) | 0.7231 | 0.9981 ± 0.0012 | 0.9821 ± 0.0206 |
| held-out generated scenarios | 0.7551 | 0.9971 ± 0.0020 | 0.9833 ± 0.0190 |
| held-out: repo's own 4 scenarios × 5 new noise seeds | 0.7803 | 1.0000 ± 0.0000 | 0.9986 ± 0.0031 |

- **What changed:** the repo's README already notes that link degradation (F3) is often misread as congestion (F2). With the default thresholds, 185 of 250 F3 steps on the repo's scenarios are diagnosed as F2 (F3 F1-score 0.4127). With the best-on-train thresholds, all 250 are diagnosed as F3. The false-alarm rate stays at 0.0000.
- Evolutionary search beat random search on 4 of 5 seeds: p = 0.03615, mean difference +0.0160, 95% bootstrap interval [+0.0030, +0.0340]. Both get close to the maximum score, so this problem doesn't separate the two methods well.
- **Closed loop** (the repo's full detect → act → verify pipeline, one noise seed per scenario): on `f3_network`, the defaults produce 3 escalated incidents and the tuned thresholds produce none. **This is not a fix.** The fault is now diagnosed correctly as F3, and the repo's planner only advises on F3, never acts. On `combo`, the count goes from 5 entries (2 resolved, 3 escalated) to 2 entries (2 resolved, 0 escalated).

### 2b. Harder test: stressed scenarios

Every episode in the simulator has the same healthy baseline (20 ms latency, 120 Mbps), so thresholds can be tuned to sit just above those constants. The *stressed* splits are evalbench's own perturbation of the simulator output, applied before the repo's parser. The repo itself is untouched ([`stress.py`](evalbench/problems/ns3_detector/stress.py)):
- each episode gets a different baseline: latency, throughput, jitter and loss are each scaled by a random factor;
- a slow drift that is not a fault, so flagging it counts as a false alarm;
- in 12 of the 48 stressed generated scenarios, an F3 fault overlaps an F2.

Macro-F1, mean ± std over 5 seeds (demo, 500 evaluations per run):

| split | default | tuned on fixed baseline: evolutionary | : random | tuned on stressed data: evolutionary | : random |
|---|---:|---:|---:|---:|---:|
| repo's 4 scenarios (unstressed) | 0.7803 | 1.0000 ± 0.0000 | 0.9986 ± 0.0031 | 0.9986 ± 0.0005 | 0.9614 ± 0.0825 |
| repo's 4 scenarios, **stressed** | 0.7845 | 0.9411 ± 0.0141 | 0.9209 ± 0.0749 | 0.9757 ± 0.0363 | 0.9567 ± 0.0300 |
| held-out generated, **stressed** | 0.8333 | 0.9214 ± 0.0057 | 0.9268 ± 0.0404 | 0.9354 ± 0.0040 | 0.9472 ± 0.0161 |

- **Part of the perfect score was overfitting.** On the same repo scenarios, thresholds tuned on the fixed baseline drop from 1.0000 to 0.9411 (evolutionary) once the baseline varies. Their F3 F1-score drops from 1.0000 to 0.8936.
- **Training on varied data raised the mean on both stressed test sets, for both search methods.** The cost on unstressed scenarios was small for evolutionary search (0.9986) but larger and noisy for random search (0.9614 ± 0.0825).
- **With 20 seeds, the better search mostly buys a better training score** ([`experiments/NS3_TRANSFER.md`](experiments/NS3_TRANSFER.md), study run). On the stressed training split, evolutionary search beat random search on 18 of 20 seeds (p = 1.197e-06, mean difference +0.0367 [+0.0279, +0.0449]). The 5-seed demo gave p = 0.05933 there, so that was a power problem. On the held-out splits the gap shrinks and no Mann-Whitney test reaches p < 0.05:
  - stressed generated: +0.0063 [−0.0107, +0.0248], p = 0.9676;
  - repo's scenarios, stressed: +0.0092 [−0.0192, +0.0378], p = 0.2035.
- **A higher training score did not predict a higher held-out score.** The study's best training run (evolutionary, seed 14: 0.9855) scored 0.8927 on the stressed repo scenarios, below its group's mean of 0.9592. The demo showed the same thing (seed 4: 0.9801 → 0.9107). Across the 20 evolutionary seeds, the Spearman correlation between training score and stressed-repo score is −0.126 (p = 0.597): no detectable relation, rather than a significant negative one.
- **More search stops helping held-out data, but on average doesn't hurt it** ([figure](reports/study/figures/ns3_overfitting.png), 20 seeds). Between call 200 and call 500, evolutionary search raised its training score by 0.0106 (0.9604 → 0.9710). The held-out means moved by +0.0022 (stressed generated) and +0.0023 (stressed repo scenarios). In single runs, about 4 in 10 training improvements lowered the held-out score (157 and 132 of 399).
- All tuned versions still beat the defaults on every split shown.
- **Checked and ruled out: "baseline lockout" under drift.** The detector's baseline only learns from steps it doesn't flag, so in principle a drift could freeze it. With default thresholds on fault-free episodes, I measured 0 false alarms at ±15% and ±30% drift. Even at 60% drift, only 1–14% of the steps after the first false alarm were flagged. Script and raw output: [`experiments/BASELINE_LOCKOUT.md`](experiments/BASELINE_LOCKOUT.md). Not measured: lockout with tuned thresholds.

## What the harness caught

Problems found while running and checking the harness, most of them only visible because it replays, validates and compares everything. Each links to its write-up and command.

- **The float validator let overlapping packings through** ([`VALIDATOR_HOLE.md`](experiments/VALIDATOR_HOLE.md)). Evaluator v2 checked overlaps in floating point. In a sample, 5 of 60 margin-0 packings passed it while overlapping by about 1e-17 in exact arithmetic. Re-scoring the whole v2 demo with the exact validator (v3) lowered **16,820 of 101,000 scores (16.7%)**, by at most 2.62e-14. No search decision changed, and the headline is unchanged. Only two final bests moved (random seeds 1 and 2, −2.51e-14).
- **Circle packing is not reproducible across platforms, and that is inherent to the SLSQP arms** ([`CROSS_PLATFORM.md`](experiments/CROSS_PLATFORM.md)). Linux CI with the same numpy and scipy as my Windows laptop matched 0 of 8 circle-packing traces; ns3 matched exactly. The LP radii differ in the last bits. That flips SLSQP's success flag on borderline starts, and basin hopping carries the flip forward. A local test nudged every LP radius by one ulp: 11 of 15 basin-hopping runs then ended elsewhere, with a mean move of 0.00256 against a seed-to-seed std of 0.003115. The black-box arms did not move. Separately, 8 of 40 SLSQP refinements from random starts fail with status 4 and are wasted.
- **The tuning seeds were lucky, not mismatched** ([TUNING_LOG follow-up](experiments/TUNING_LOG.md)). Basin hopping's settings were picked because they reached the best basin on all 3 tuning seeds. Through the real runner those seeds reproduce exactly (2.635983 on all three), so the code isn't the cause. On 100 unseen seeds (0–99), only 13 reached that basin, and 3 of 3 at that rate has probability 0.00274 (Fisher exact p = 0.003167). Success doesn't show in the starting layouts either (p = 0.3378). Three seeds cannot estimate a 13% success rate.
- **The run manifest recorded the git state at the end of a run, not at the start.** A commit made while a run was going would have been recorded as the code that ran. It now records the state at the start, plus a `git_changed_during_run` flag; a test covers it. No committed run was affected: every committed manifest since the flag was added shows a clean tree, and I made no commits during those runs.
- **The "evolutionary" arm was a weak baseline.** A standard CMA-ES, tuned only on seeds 100–102 ([TUNING_LOG run 5](experiments/TUNING_LOG.md)), beats it on 20 of 20 seeds by +0.101197. The gradient-based arms still beat CMA-ES by +0.102029.
- **The best packing is polished; the gap is which basin** ([`BASIN_PRECISION.md`](experiments/BASIN_PRECISION.md)). Both best packings are strict local maxima: 78 active constraints for 78 unknowns, all KKT multipliers positive. Each float packing sits within 2.60e-13 of its basin's exact optimum. The two basins are 0.004046 apart.
- **ns3: 5 seeds were not enough** to separate the two searches on stressed training data (p = 0.05933). 20 seeds do (p = 1.197e-06), and they also show that the advantage mostly doesn't carry to held-out data (section 2b).

### Reproducibility

- **Same platform: exact.** I replayed the demo config with the cache off, and all 45 (problem, algorithm, seed) score traces were **identical** to the committed run (drift section of the report). The replay itself is not committed because of its size. Reproduce it with `make drift`. CI runs the quick config twice with no cache and fails unless the two runs match exactly.
- **Across platforms: ns3 exact with the same package versions (1.11e-16 apart with newer numpy), circle packing not.** CI also compares its Linux run with the committed Windows quick run, and prints where the traces first differ (`experiments/cross_platform.py`). This step is informational and doesn't fail the build. The CI change was made after the last push, so it has not run yet. Single SLSQP or basin-hopping scores will differ on another machine. Claims about those arms rest on 20 seeds, not on any one run.

## How it works

```
evalbench/core/       Evaluator interface (candidate in -> score + metrics out), on-disk cache,
                      JSONL store, drift check (compares two runs trace by trace)
evalbench/search/     budget-enforced loop, random search, evolutionary search
                      (tournament selection, crossover, shrinking Gaussian mutation, elitism), CMA-ES
evalbench/problems/   circle_packing/ (LP evaluator + exact stdlib validator), ns3_detector/ (adapter)
evalbench/report/     REPORT.md + figures, generated from the run files only
experiments/          how settings were chosen (on seeds not used for reporting) and the
                      investigations above, each with its command and output
```

- **Fair comparison:** every call to the objective counts against the budget, cache hits included, and a run aborts if it doesn't use exactly its budget. The black-box arms get equal evaluator calls. The SLSQP arms are matched on measured time (see results).
- **CMA-ES** ([`cmaes.py`](evalbench/search/cmaes.py)): my own (μ/μ_w, λ)-CMA-ES in numpy, following Hansen's tutorial. It searches the unit cube with clip-repair and restarts when the step size or the conditioning collapses. Settings: σ0 = 0.2, population 15.
- **Basin hopping:** 10 SLSQP starts, then keep the best 3 layouts. Repeatedly jitter one of them (every centre moves by N(0, 0.05)), re-run SLSQP, and keep the result if it beats the worst of the 3.
- **SLSQP arm** ([`local_search.py`](evalbench/problems/circle_packing/local_search.py)): random start → SLSQP over centres and radii with analytic Jacobians → only the refined centres are kept and scored by the normal evaluator. If SLSQP fails, or collapses two circles onto one point (this happened during tuning, and the evaluator scored it 0), the unrefined start is scored instead.
- **Circle eval (v3):** a candidate is 26 centres. For fixed centres, the best radii come from a linear program (scipy HiGHS). Each radius is then shrunk by the smallest margin in {0, 1e-15, …, 1e-6} that the validator accepts, so the solver's tolerance can't cause an overlap.
- **Validator:** separate, pure stdlib, and shares no code with the evaluator. It decides every containment and overlap constraint exactly. A constraint whose float slack is more than 1e-9 from zero is decided in floats, where rounding error is far below that. The rest are decided with `fractions.Fraction`. A test checks this against an all-Fraction check on 2000 near-tangent pairs.
- **ns3 eval:** scenario → the repo's seeded `ScenarioRunner` → its `parse_raw_record` → its `Observer(thresholds=…)` + `Diagnoser`. It's open loop: no actions are taken, so the metric streams don't depend on the candidate. Labels come from the scenario files, and a test checks them against the simulator's internal state at every step. Data: 24 generated train scenarios, 24 held-out generated scenarios, and the repo's 4 scenarios with unseen noise seeds ([`data/ns3_scenarios/`](data/ns3_scenarios), from `scripts/generate_ns3_scenarios.py`).
- **Tests:**
  - an independent validator test for each problem, including a packing that the old float check accepted;
  - LP results checked against hand-computed cases, and 50 random evaluator outputs re-checked by the validator;
  - labels and macro-F1 checked by hand;
  - CMA-ES on a sphere;
  - determinism, exact budgets, elitism, cache and drift;
  - the experiment scripts' core functions;
  - the full pipeline from run to report.

## Limits (read these)

- **Simulation, not real ns-3.** All ns3 numbers come from the repo's simulation engine. Its README says the default thresholds were tuned for real ns-3, so the tuned thresholds could be worse there. Real ns-3 is **not measured**, and I no longer have Jetson hardware.
- **The simulator is easy.** Its faults are abrupt and large, and its healthy baseline is the same in every episode, so tuned macro-F1 reaches 0.99–1.00 on the unstressed splits. The stressed splits (section 2b) show that part of that score came from fitting the fixed baseline.
- **I wrote the scenario generator, the labels and the stress transforms.** Their ranges are my choice (baseline scales 0.5–2.0×, drift ±15%), so gains on generated or stressed scenarios may partly reflect those choices. The repo's own 4 scenarios are the most independent check, but they are only 4 fault patterns.
- **Labeling choice:** in the simulator, a node failure only clears on `restart_node`. In open loop, F1 therefore lasts until the end of the scenario, and the labels follow that.
- **Closed loop is a spot check:** one fixed noise seed (7) per scenario. Thresholds are injected by replacing `Observer` inside `src.agent.main`, because `AgentCore` doesn't take thresholds as a parameter.
- **Random search is a weak baseline** in 52 dimensions, and my evolutionary search is weaker than CMA-ES. The point of the project is the harness: fair budgets, independent validation, held-out evaluation and exact replay.
- **Hyperparameters:** circle-packing settings, including SLSQP's number of starts and CMA-ES's σ0 and population, were picked on seeds 100–102 ([`experiments/TUNING_LOG.md`](experiments/TUNING_LOG.md)). The ns3 settings were not tuned. Not measured: other budgets, other values of n beyond one untuned n = 32 run, structured starting layouts.
- **Single runs of the SLSQP arms are not portable.** A one-ulp change in the LP radii changes where most basin-hopping runs end (above). Same-platform replay is exact; cross-platform replay of these arms is not, and can't be made so without changing the method.
- **SLSQP fails on about 1 start in 5** (8 of 40 measured) with "Inequality constraints incompatible", and that refinement is wasted. Not measured: a formulation that avoids it.
- **Time is noisy.** Seconds per run depend on the machine, on how many jobs ran at once (25 circle jobs on 6 workers in the demo) and, this session, on the laptop throttling background processes. In the study, seeds 0–4 were served entirely from the disk cache, left by an earlier run with the cache on: in `results/study/circle_packing/summary.json` their cache hits equal their budgets. So the study's seconds per run understate an uncached run. Use the demo's seconds, which were measured with no cache, for the time comparison. The SLSQP-vs-black-box compute match holds in the n = 26 demo but not in the n = 32 run ([N32.md](experiments/N32.md)), so treat it as true for one run on one machine state. The per-call budgets are the stable part.
- **Basin hopping's settings were chosen on three lucky seeds** (see "What the harness caught"). They were not re-tuned on more seeds, so a different setting might do better on average.
- **Statistical power:** 5 seeds per arm in the demo. The held-out comparisons in `NS3_TRANSFER.md` are several uncorrected tests (none reached p < 0.05, so a correction would not change the conclusion). The 20-seed study covers circle packing and the stressed ns3 problem only, not the fixed-baseline ns3 problem.
- **Cache hits vary between runs; scores don't.** With the cache off (the committed demo), hits only come from a run repeating its own candidate: 0 for circle packing, 5 and 12 for the two ns3 problems. With the disk cache on, jobs share it, so the number of hits depends on what ran before. Hits still count against the budget, and the replay shows the scores are identical either way.
- No LLM is used anywhere, and no paid API calls were made.

## License

MIT, see [`LICENSE`](LICENSE). The ns3-agentic code that `demo` clones into `third_party/` is not part of this repo and keeps its own license.
