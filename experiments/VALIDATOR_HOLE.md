# The float validator accepted overlapping packings

Found on 7 Dec 2026 while planning the exploration round, after the margin change (evaluator v2)
started trying margin 0 first.

The validator used to compare `math.hypot(dx, dy) < ri + rj` in floats. Rounding in `hypot` and in
`ri + rj` can hide an overlap of about 1e-17. Evaluator v2 shrank the LP radii by the *smallest*
margin the validator accepted, starting at 0, so it could keep a packing that overlaps.

Command: `python experiments/check_float_hole.py` (LP radii with margin 0, i.e. what v2 tried first):

```
kind    n  old_float_ok  exact_ok  old_ok_but_overlaps
random  30             4         0                    4
slsqp   30             1         0                    1
current validator agreed with the all-Fraction reference on all 60
```

So 5 of 60 margin-0 packings passed the old float check while overlapping in exact arithmetic, and
**none** of the 60 is exactly valid at margin 0. One of them is kept as a regression fixture
(`tests/data/float_hole_packing.json`, test `test_float_hole_packing_is_rejected`).

The committed v2 best packing (2.6319368975090747) was checked separately with all-Fraction
arithmetic and is exactly valid (0 violations), so the v2 headline number was not affected. Other
v2 scores may have been, by at most the margin difference (about 1e-15 per circle).

Fix (validator v2, evaluator v3): the validator decides every constraint exactly. Constraints whose
float slack is more than 1e-9 from zero are decided in floats (rounding error is far smaller than
that); the rest are decided with `fractions.Fraction`. A test checks that this agrees with an
all-Fraction check on 2000 near-tangent pairs.

## How many demo scores did the hole affect?

After the v3 demo was committed (run at code commit `3162d88`), every score in its circle-packing traces
was compared with the v2 demo (committed at `c4d17d4`, run at `bc8399b`). Same arms, seeds and candidates;
CMA-ES only exists in v3 and is left out.

```
python experiments/v2_vs_v3.py c4d17d4
```

Last line of the output (the per-run table is printed above it):

```
Total: 101000 scores, 16820 changed (16.7%), 16820 lower in v3, 0 higher; largest change 2.62e-14.
```

- **16,820 of 101,000 v2 scores (16.7%) belonged to packings that overlap or cross a wall in exact
  arithmetic** at the margin v2 accepted. v3 needed a slightly larger margin for each of them, so every
  change is downward, by at most 2.62e-14 (26 circles x 1e-15 = 2.6e-14 is one step of the margin ladder).
- The searches made the same decisions: every final best is unchanged except random search seeds 1 and
  2, which dropped by 2.51e-14. The v2 headline (2.631937) is unchanged.
- The SLSQP-based arms were affected least (1 to 8 of 100 scores per run), random and evolutionary search
  most (1,385 to 1,826 of 10,000 per run).
