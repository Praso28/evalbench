"""Light checks for the experiment scripts in experiments/ (they are not part of the package)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import basin_precision as bp  # noqa: E402
import cross_platform as xp  # noqa: E402
import ns3_overfitting as ov  # noqa: E402


def test_basin_precision_single_circle():
    """One circle near the centre: 4 active walls for 3 unknowns (Gauss-Newton path).
    The exact optimum is r = 0.5, a strict local maximum."""
    res = bp.analyse([(0.5 + 1e-12, 0.5, 0.5 - 2e-12)])
    assert res["sum_radii_50_digits"].startswith("0.5000000000000000000000000000000000")
    assert res["kkt"].startswith("all multipliers > 0")
    assert res["certified"]["float_sum_fsum"] == "0.5"


def test_basin_precision_reports_non_rigid_packings():
    # a circle with no contacts: nothing pins it down
    res = bp.analyse([(0.5, 0.5, 0.1)])
    assert res["status"].startswith("under-determined")


def test_cross_platform_identical_runs(tmp_path):
    for name in ("a", "b"):
        d = tmp_path / name / "p"
        d.mkdir(parents=True)
        (d / "traces.jsonl").write_text(json.dumps({"algorithm": "random", "seed": 0, "scores": [1.0, 2.0]}) + "\n")
    rows = xp.compare(tmp_path / "a", tmp_path / "b")
    assert rows == [("p", "random", 0, "identical", "-", "-", "0")]


def test_cross_platform_first_difference(tmp_path):
    for name, scores in (("a", [1.0, 2.0, 3.0]), ("b", [1.0, 2.5, 3.5])):
        d = tmp_path / name / "p"
        d.mkdir(parents=True)
        (d / "traces.jsonl").write_text(json.dumps({"algorithm": "evo", "seed": 1, "scores": scores}) + "\n")
    (problem, algo, seed, first, diff, _, best_diff), = xp.compare(tmp_path / "a", tmp_path / "b")
    assert (first, diff, best_diff) == ("1", "0.5", "0.5")


def test_overfitting_checkpoint_is_best_so_far_at_that_call():
    pts = [{"call": 1, "train": 0.5, "h": 0.4}, {"call": 7, "train": 0.6, "h": 0.3},
           {"call": 30, "train": 0.7, "h": 0.9}]
    assert [ov.at(pts, c, "h") for c in (1, 6, 7, 29, 30, 500)] == [0.4, 0.4, 0.3, 0.3, 0.9, 0.9]
