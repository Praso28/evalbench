# ns3: does a better training score carry to held-out data?

Two questions about the detector tuning trained on stressed data (`ns3_detector_robust`):

1. Across seeds: does the search that wins on training data also win on held-out data, and do runs
   with a higher training score have a higher held-out score?
2. Within a run: as the search keeps improving its training score, does the held-out score of its
   best-on-train candidate go up or down?

Both use only committed runs: the 20-seed study (`results/study`) and the 5-seed demo (`results/demo`),
code commit `3162d88`. Splits: `train_stress` is searched on; `train` (the unstressed generated
training scenarios), `test_generated`, `test_repo`, `test_stress` and `test_repo_stress` are never
searched on.

## 1. Across seeds

```
python experiments/ns3_transfer.py results/study
python experiments/ns3_transfer.py results/demo
```

```
results\study\ns3_detector_robust (trained on train_stress; 20 seeds per algorithm)

| split | evolutionary mean | random mean | MW U | p | mean diff [95% bootstrap] | Spearman train vs split, evolutionary | random |
|---|---:|---:|---:|---:|---|---:|---:|
| train_stress | 0.9710 | 0.9344 | 380.0 | 1.197e-06 | +0.0367 [+0.0279, +0.0449] | - | - |
| train | 0.9625 | 0.9429 | 272.0 | 0.0531 | +0.0196 [+0.0016, +0.0379] | +0.346 (p 0.136) | +0.552 (p 0.0116) |
| test_generated | 0.9709 | 0.9534 | 245.0 | 0.2286 | +0.0175 [+0.0001, +0.0358] | +0.214 (p 0.365) | +0.645 (p 0.00214) |
| test_repo | 0.9984 | 0.9889 | 142.0 | 0.1011 | +0.0094 [-0.0011, +0.0287] | +0.185 (p 0.434) | +0.254 (p 0.28) |
| test_stress | 0.9304 | 0.9242 | 202.0 | 0.9676 | +0.0063 [-0.0107, +0.0248] | +0.329 (p 0.157) | +0.265 (p 0.259) |
| test_repo_stress | 0.9592 | 0.9499 | 247.5 | 0.2035 | +0.0092 [-0.0192, +0.0378] | -0.126 (p 0.597) | -0.361 (p 0.118) |

results\demo\ns3_detector_robust (trained on train_stress; 5 seeds per algorithm)

| split | evolutionary mean | random mean | MW U | p | mean diff [95% bootstrap] | Spearman train vs split, evolutionary | random |
|---|---:|---:|---:|---:|---|---:|---:|
| train_stress | 0.9725 | 0.9389 | 22.0 | 0.05933 | +0.0336 [+0.0146, +0.0524] | - | - |
| train | 0.9645 | 0.9603 | 13.0 | 1 | +0.0041 [-0.0294, +0.0419] | +0.821 (p 0.0886) | +0.300 (p 0.624) |
| test_generated | 0.9711 | 0.9603 | 10.0 | 0.6752 | +0.0108 [-0.0251, +0.0621] | +0.975 (p 0.00482) | +0.616 (p 0.269) |
| test_repo | 0.9986 | 0.9614 | 10.0 | 0.6684 | +0.0372 [-0.0015, +0.1114] | -0.287 (p 0.64) | +0.894 (p 0.0405) |
| test_stress | 0.9354 | 0.9472 | 6.0 | 0.2222 | -0.0118 [-0.0239, +0.0020] | +0.872 (p 0.0539) | +0.300 (p 0.624) |
| test_repo_stress | 0.9757 | 0.9567 | 21.0 | 0.09369 | +0.0190 [-0.0199, +0.0534] | -0.053 (p 0.933) | -0.100 (p 0.873) |
```

Evolutionary vs random: Mann-Whitney U, two-sided; mean difference (evolutionary minus random) with a
percentile bootstrap 95% interval. Spearman: within one algorithm, across seeds, training score vs that
split's score.

- **On the training split, 20 seeds settle what 5 could not.** Evolutionary search beat random search
  with p = 1.197e-06 (mean difference +0.0367 [+0.0279, +0.0449]); with the demo's 5 seeds it was
  p = 0.05933.
- **On held-out data the advantage mostly disappears.** No held-out split reaches p < 0.05. The
  bootstrap intervals for the stressed held-out splits include zero: `test_stress` +0.0063
  [-0.0107, +0.0248] (p = 0.9676), `test_repo_stress` +0.0092 [-0.0192, +0.0378] (p = 0.2035). On the
  unstressed generated splits the interval's lower end is just above zero (`train` +0.0016,
  `test_generated` +0.0001), with Mann-Whitney p = 0.0531 and 0.2286.
- **A higher training score is not a reliable sign of a better detector here.** For evolutionary search,
  the Spearman correlations between training score and held-out score are between -0.126 and +0.346,
  none with p < 0.05. On the most independent split, the repo's own scenarios stressed, both are
  negative (evolutionary -0.126, p = 0.597; random -0.361, p = 0.118) but not significant. For random
  search the correlation is positive and significant on two unstressed splits (`train` +0.552,
  `test_generated` +0.645).
- In the demo, 5 seeds give correlations of +0.975 and -0.287 for the same algorithm on different splits:
  5 seeds are too few to read anything into them.

## 2. Within a run: held-out score as the search goes on

```
python experiments/ns3_overfitting.py results/study --out reports/study/figures/ns3_overfitting.png
```

Each of the 40 study runs is replayed through the shared disk cache. Every replay matched its committed
trace. Each time the best-on-train score improved, that candidate is also scored on the two stressed
held-out splits. The script prints a per-run table (in the output, not copied here) and these summaries:

```
- test_stress: final is below the run's own peak in 31 of 40 runs; mean drop 0.0185, max drop 0.0938.
- test_repo_stress: final is below the run's own peak in 26 of 40 runs; mean drop 0.0285, max drop 0.1331.
- test_stress: of 399 train improvements, held-out went up in 228, down in 157, unchanged in 14.
- test_repo_stress: of 399 train improvements, held-out went up in 204, down in 132, unchanged in 63.
```

Held-out macro-F1 of the best-on-train candidate at fixed evaluator-call checkpoints (mean over the 20
seeds; `train` = the training split, `train_stress`):

| algorithm | split | call 10 | call 25 | call 50 | call 100 | call 200 | call 300 | call 400 | call 500 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| evolutionary | train | 0.8480 | 0.8641 | 0.9036 | 0.9355 | 0.9604 | 0.9680 | 0.9696 | 0.9710 |
| evolutionary | test_stress | 0.8446 | 0.8562 | 0.8821 | 0.9045 | 0.9282 | 0.9297 | 0.9300 | 0.9304 |
| evolutionary | test_repo_stress | 0.8135 | 0.8439 | 0.9070 | 0.9437 | 0.9569 | 0.9574 | 0.9594 | 0.9592 |
| random | train | 0.8480 | 0.8606 | 0.8820 | 0.9025 | 0.9232 | 0.9268 | 0.9317 | 0.9344 |
| random | test_stress | 0.8446 | 0.8504 | 0.8992 | 0.9075 | 0.9166 | 0.9160 | 0.9286 | 0.9242 |
| random | test_repo_stress | 0.8135 | 0.8423 | 0.9220 | 0.9380 | 0.9451 | 0.9446 | 0.9499 | 0.9499 |

![held-out score along the search](../reports/study/figures/ns3_overfitting.png)

- **On average, more search does not make held-out scores worse; it stops making them better.** For
  evolutionary search, the training score rises by 0.0106 between call 200 and call 500 (0.9604 to
  0.9710), while the held-out means move by +0.0022 (`test_stress`) and +0.0023 (`test_repo_stress`).
  Most of the held-out gain is made in the first 200 calls.
- **Single runs do drift down.** In 31 of 40 runs the final `test_stress` score is below the best that
  run had reached along the way (26 of 40 on `test_repo_stress`). That peak is picked with hindsight on
  held-out data, so it is optimistic, and some drop below it is expected from noise alone. The largest
  drops (0.0938 and 0.1331) are real losses for those runs.
- **More training gain is not more held-out gain.** At call 50, random search's best-on-train candidates
  scored higher on both held-out splits than evolutionary search's (0.8992 vs 0.8821 and 0.9220 vs
  0.9070), although their training score was lower (0.8820 vs 0.9036).
- About 4 in 10 training improvements lowered the held-out score (157 and 132 of 399).

## What this means for the README's claims

Evolutionary search is the better *optimiser* of this training score: it won on 18 of 20 seeds. Whether it gives a better *detector* is not shown: on held-out stressed data its
advantage is within noise at 20 seeds. A cheap fix that this suggests, not tested here: pick the
returned thresholds on a validation split rather than by training score, or stop around 200 calls.
