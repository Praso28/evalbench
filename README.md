# evalbench

[![CI](https://github.com/Praso28/evalbench/actions/workflows/ci.yml/badge.svg)](https://github.com/Praso28/evalbench/actions/workflows/ci.yml)

You give it a problem and an eval. It searches for candidate solutions against that eval and measures how much they improve over a baseline: random search, an evolutionary search and (for circle packing) multistart SLSQP and basin hopping, 5 seeds each, compared at equal evaluations or at measured compute, with an exact-replay check.

Two problems:

1. **Circle packing, n = 26**: place 26 circles in the unit square and maximise the sum of their radii. An independent validator checks every packing.
2. **Detector threshold tuning for [ns3-agentic](https://github.com/Praso28/ns3-agentic)** (my earlier project): tune the 11 anomaly thresholds of its fault detector. The eval runs the repo's own unmodified code, tunes on one set of scenarios and reports on scenarios the search never saw.

Every number below is copied from [`reports/REPORT.md`](reports/REPORT.md). That file is generated from the committed run in [`results/demo/`](results/demo) by `python -m evalbench demo`, at code commit `bc8399b`.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m evalbench demo           # both problems -> results/demo/ and reports/REPORT.md
python -m pytest                   # 117 tests
```

`demo` clones ns3-agentic at its pinned commit into `third_party/` if it isn't there already. Use `--no-fetch` to skip that, or set `NS3_AGENTIC_PATH` to use your own copy. If the repo isn't available, that problem is marked "Not run" in the report and its tests are skipped. `python -m evalbench demo --quick` runs the same pipeline with tiny budgets. The committed quick run took 29.9 s (`results/quick/manifest.json`).

On my laptop (18 logical CPUs, 16 worker processes) the committed demo run took **952.5 s** (from `results/demo/manifest.json`). That is much longer than the previous run (375.6 s at commit `cca43f5`): the ns3 problems took 489.8 s and 330.7 s this time, against 126.5 s and 128.7 s, with no ns3 code change. Most likely other load on the laptop; I didn't investigate further. Dependencies: numpy, scipy, matplotlib.

## Results

### 1. Circle packing, n = 26 (5 seeds per arm)

| | evaluator calls per run | mean seconds per run | mean best sum of radii | std | min | max |
|---|---:|---:|---:|---:|---:|---:|
| basin hopping (on SLSQP) | 100 | 37.3 | 2.628953 | 0.003115 | 2.624405 | 2.631937 |
| multistart SLSQP | 100 | 75.0 | 2.619815 | 0.003687 | 2.614794 | 2.624138 |
| evolutionary | 10000 | 83.0 | 2.417232 | 0.039314 | 2.350415 | 2.449521 |
| random | 10000 | 80.3 | 1.819074 | 0.035535 | 1.774717 | 1.856125 |

- **Fair comparison:** random and evolutionary get exactly equal evaluator calls. The two SLSQP-based arms do many solver steps per evaluator call, so they get equal *SLSQP runs* (100 each) and are compared with the others on measured time. Both use less time per run than evolutionary search here.
- Each arm beat the one below it on 5 of 5 seeds: basin hopping vs multistart SLSQP, SLSQP vs evolutionary, evolutionary vs random. Mann-Whitney U = 25.0, p = 0.007937 for each pair; with 5 runs per arm that is the smallest p-value the test can give.
- **Best packing found: sum of radii 2.631937** (basin hopping, seed 3).
- **Margin fix:** every score above is exactly 2.6e-5 higher than in the previous run (best was 2.631911). The evaluator used to shrink every radius by a fixed 1e-6; it now uses the smallest margin the zero-tolerance validator accepts. The searches made the same choices as before, so only the margin's cost disappeared. The independent validator confirms it is valid. Circles: [`results/demo/circle_packing/best_packing.json`](results/demo/circle_packing/best_packing.json).
- **This is not a record.** Published results for n = 26 are higher. They are listed with sources in [`experiments/REFERENCES.md`](experiments/REFERENCES.md), and I have not re-verified them.
- **What made the difference:** evolutionary search moves centres blindly and lets the LP pick radii. SLSQP follows the gradient of all centres and radii together until nothing can grow. Basin hopping then stops throwing that work away: it nudges the best layouts found so far and re-runs SLSQP from there, instead of always restarting from random.

![circle packing convergence](reports/figures/circle_packing_convergence.png)
![circle packing convergence vs time](reports/figures/circle_packing_convergence_time.png)

### 2. ns3-agentic detector tuning (500 evaluations per run, 5 seeds)

Score: macro-F1 per time step over {NONE, F1 node failure, F2 congestion, F3 link degradation}. The search only sees the train split.

| split | default thresholds | evolutionary, tuned (mean ± std) | random, tuned (mean ± std) |
|---|---:|---:|---:|
| train (searched on) | 0.7231 | 0.9981 ± 0.0012 | 0.9821 ± 0.0206 |
| held-out generated scenarios | 0.7551 | 0.9971 ± 0.0020 | 0.9833 ± 0.0190 |
| held-out: repo's own 4 scenarios × 5 new noise seeds | 0.7803 | 1.0000 ± 0.0000 | 0.9986 ± 0.0031 |

- **What changed:** the repo's README already notes that link degradation (F3) is often misread as congestion (F2). With the default thresholds, 185 of 250 F3 steps on the repo's scenarios are diagnosed as F2 (F3 F1-score 0.4127). With the best-on-train thresholds, all 250 are diagnosed as F3. The false-alarm rate stays at 0.0000.
- Evolutionary beat random on 4 of 5 seeds (p = 0.03615). Both reach close to the maximum score, so this problem doesn't separate the two methods well.
- **Closed loop** (the repo's full detect → act → verify pipeline, one noise seed per scenario): on `f3_network`, the defaults produce 3 escalated incidents. The tuned thresholds produce none. **This is not a fix:** the fault is now diagnosed correctly as F3, and the repo's planner only advises on F3 and never acts. On `combo`, it goes from 5 entries (2 resolved, 3 escalated) to 2 entries (2 resolved, 0 escalated).

### 2b. Harder test: stressed scenarios

Every episode in the simulator has the same healthy baseline (20 ms latency, 120 Mbps), so thresholds can be tuned to sit just above those constants. The *stressed* splits are evalbench's own perturbation of the simulator output, applied before the repo's parser; the repo itself is untouched ([`stress.py`](evalbench/problems/ns3_detector/stress.py)):
- each episode gets a different baseline: latency, throughput, jitter and loss are each scaled by a random factor;
- a slow drift that is not a fault, so flagging it counts as a false alarm;
- in 12 of the 48 stressed generated scenarios, an F3 fault overlaps an F2.

Macro-F1, mean ± std over 5 seeds (500 evaluations per run):

| split | default | tuned on fixed baseline: evolutionary | : random | tuned on stressed data: evolutionary | : random |
|---|---:|---:|---:|---:|---:|
| repo's 4 scenarios (unstressed) | 0.7803 | 1.0000 ± 0.0000 | 0.9986 ± 0.0031 | 0.9986 ± 0.0005 | 0.9614 ± 0.0825 |
| repo's 4 scenarios, **stressed** | 0.7845 | 0.9411 ± 0.0141 | 0.9209 ± 0.0749 | 0.9757 ± 0.0363 | 0.9567 ± 0.0300 |
| held-out generated, **stressed** | 0.8333 | 0.9214 ± 0.0057 | 0.9268 ± 0.0404 | 0.9354 ± 0.0040 | 0.9472 ± 0.0161 |

- **Part of the perfect score was overfitting:** thresholds tuned on the fixed baseline drop from 1.0000 to 0.9411 (evolutionary) on the same repo scenarios once the baseline varies. Their F3 F1-score drops from 1.0000 to 0.8936.
- **Training on varied data raised the mean on both stressed test sets, for both search methods.** The cost on unstressed scenarios was small for evolutionary search (0.9986) but larger and noisy for random search (0.9614 ± 0.0825).
- **Evolutionary search is not clearly better here.** On held-out stressed generated scenarios, random search had the higher mean (0.9472 vs 0.9354). When training on stressed data, evolutionary beat random on 4 of 5 seeds on the training split, p = 0.05933, which is not significant.
- **The best training run didn't transfer best.** The run with the highest score on stressed training data (evolutionary, seed 4: 0.9801) scored 0.9107 on the stressed repo scenarios, below the average of its own group. It had pushed the static floors up (`latency_ms_floor` 25 → 69.19, `jitter_floor` 4 → 20, the top of its search range). Picking the best on training data is not picking the best on held-out data.
- These are averages over 5 seeds with overlapping spreads, and I did not run a significance test between the two training setups. Treat it as a direction, not a proven difference.
- All tuned versions still beat the defaults on every split shown.
- **Checked and ruled out: "baseline lockout" under drift.** The detector's baseline only learns from steps it doesn't flag, so a drift could in principle freeze it. With default thresholds on fault-free episodes, I measured 0 false alarms at ±15% and ±30% drift, and even at 60% drift only 1–14% of the steps after the first false alarm were flagged. Script and raw output: [`experiments/BASELINE_LOCKOUT.md`](experiments/BASELINE_LOCKOUT.md). Not measured: lockout with tuned thresholds.

### Reproducibility

I replayed the demo config with the cache off. All 40 (problem, algorithm, seed) score traces were **identical** to the committed run (drift section of the report). The replay itself is not committed because it is 5 MB. Reproduce it with `make drift`. CI runs the quick config twice with no cache and fails unless the two runs match exactly.

## How it works

```
evalbench/core/       Evaluator interface (candidate in -> score + metrics out), on-disk cache,
                      JSONL store, drift check (compares two runs trace by trace)
evalbench/search/     budget-enforced loop, random search, evolutionary search
                      (tournament selection, crossover, shrinking Gaussian mutation, elitism)
evalbench/problems/   circle_packing/ (LP evaluator + stdlib validator), ns3_detector/ (adapter)
evalbench/report/     REPORT.md + figures, generated from the run files only
experiments/          how the evolutionary settings were chosen (on seeds not used for reporting)
```

- **Fair comparison:** every call to the objective counts against the budget, cache hits included, and a run aborts if it doesn't use exactly its budget. Random and evolutionary get equal evaluator calls; SLSQP is matched on measured time (see results).
- **Basin hopping** (same file): 10 SLSQP starts, then keep the best 3 layouts; repeatedly jitter one (every centre moves by N(0, 0.05)), re-run SLSQP, and keep the result if it beats the worst of the 3.
- **SLSQP arm** ([`local_search.py`](evalbench/problems/circle_packing/local_search.py)): random start → SLSQP over centres and radii with analytic Jacobians → only the refined centres are kept and scored by the normal evaluator. If SLSQP fails or collapses two circles onto one point (this happened during tuning; the evaluator scored it 0), the unrefined start is scored instead.
- **Circle eval:** a candidate is 26 centres. For fixed centres, the best radii come from a linear program (scipy HiGHS). Each radius is then shrunk by the smallest margin in {0, 1e-15, …, 1e-6} that the validator accepts, so the solver's tolerance can't cause an overlap (most candidates need 0 or 1e-15; occasionally up to 1e-8). A separate pure-stdlib validator, which shares no code with the evaluator, then checks containment and overlap with zero tolerance.
- **ns3 eval:** scenario → the repo's seeded `ScenarioRunner` → its `parse_raw_record` → its `Observer(thresholds=…)` + `Diagnoser`. It's open loop: no actions are taken, so the metric streams don't depend on the candidate. Labels come from the scenario files, and a test checks them against the simulator's internal state at every step. Data: 24 generated train scenarios, 24 held-out generated scenarios, and the repo's 4 scenarios with unseen noise seeds ([`data/ns3_scenarios/`](data/ns3_scenarios), from `scripts/generate_ns3_scenarios.py`).
- **Tests:** an independent validator test for each problem; LP results checked against hand-computed cases; 50 random evaluator outputs re-checked by the validator; labels and macro-F1 checked by hand; determinism, exact budgets, elitism, cache, drift, and the full pipeline from run to report.

## Limits (read these)

- **Simulation, not real ns-3.** All ns3 numbers come from the repo's simulation engine. Its README says the default thresholds were tuned for real ns-3, so the tuned thresholds could be worse there. Real ns-3 is **not measured**, and I no longer have Jetson hardware.
- **The simulator is easy.** Its faults are abrupt and large, and its healthy baseline is the same in every episode, so tuned macro-F1 reaches 0.99–1.00 on the unstressed splits. The stressed splits (section 2b) show part of that score came from fitting the fixed baseline.
- **I wrote the scenario generator, the labels and the stress transforms** (their ranges are my choice: baseline scales 0.5–2.0×, drift ±15%). Gains on generated or stressed scenarios may partly reflect those choices. The repo's own 4 scenarios are the most independent check, but they are only 4 fault patterns.
- **Labeling choice:** in the simulator, a node failure only clears on `restart_node`. In open loop, F1 therefore lasts until the end of the scenario, and the labels follow that.
- **Closed loop is a spot check:** one fixed noise seed (7) per scenario. Thresholds are injected by replacing `Observer` inside `src.agent.main`, because `AgentCore` doesn't take thresholds as a parameter.
- **Random search is a weak baseline** in 52 dimensions, so evolutionary search beating it on circle packing is expected. The point of the project is the harness: fair budgets, independent validation, held-out evaluation and exact replay.
- **Hyperparameters:** circle-packing settings (including SLSQP's number of starts) were picked on seeds 100–102 ([`experiments/TUNING_LOG.md`](experiments/TUNING_LOG.md)). The ns3 settings were not tuned. Not measured: other budgets, other population sizes, other values of n, structured starting layouts.
- **Tuning seeds were luckier than the reported ones.** Basin hopping reached 2.635957 on all three tuning seeds (TUNING_LOG run 4, measured with the old 1e-6 margin) but 2.624405–2.631937 on the reported seeds 0–4. The reported numbers are the ones above; the tuning numbers are kept in the log for transparency.
- **Time is noisy.** Seconds per run depend on the machine and on how many jobs ran at once (20 circle jobs shared 16 workers); in earlier runs on the same laptop, the same arms took anywhere from about half to about twice as long per run. The SLSQP-vs-evolutionary compute match holds in this run; it is not guaranteed on other hardware.
- **Low statistical power:** 5 seeds per arm.
- **Cross-platform replay** (the committed Windows run vs Linux CI) is **not verified**. CI compares them but doesn't fail on a mismatch, because float results from the LP solver may differ between platforms.
- **Cache hits vary between runs; scores don't.** For the same seed, evolutionary search's first 32 candidates are identical to random search's first 32, and jobs share the on-disk cache. So the number of hits depends on which job writes first: 176 in the committed run's circle packing. Hits still count against the budget, and the replay shows the scores are identical either way.
- No LLM is used anywhere, and no paid API calls were made.
