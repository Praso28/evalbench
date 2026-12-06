"""Matplotlib figures for the report (Agg backend, no display needed)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

COLORS = {"random": "#7a7a7a", "evolutionary": "#1f6feb", "multistart_slsqp": "#d1495b", "basin_hopping": "#2a9d8f"}


def convergence(traces: list[dict], title: str, ylabel: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    for algo in sorted({t["algorithm"] for t in traces}):
        curves = np.array([np.maximum.accumulate(t["scores"]) for t in traces if t["algorithm"] == algo])
        x = np.arange(1, curves.shape[1] + 1)
        c = COLORS.get(algo)
        ax.plot(x, np.median(curves, axis=0), color=c, label=f"{algo} (median of {len(curves)} seeds)")
        ax.fill_between(x, curves.min(axis=0), curves.max(axis=0), color=c, alpha=0.2, linewidth=0)
    ax.set_xscale("log")
    ax.set_xlabel("evaluations")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def convergence_time(traces: list[dict], title: str, ylabel: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    seen = set()
    for t in sorted(traces, key=lambda t: t["algorithm"]):
        if not t.get("elapsed"):
            continue
        a = t["algorithm"]
        ax.step(t["elapsed"], np.maximum.accumulate(t["scores"]), where="post", color=COLORS.get(a),
                alpha=0.8, linewidth=1, label=None if a in seen else a)
        seen.add(a)
    ax.set_xlabel("seconds since the run started")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def packing(circles: np.ndarray, title: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(5, 5))
    for x, y, r in circles:
        ax.add_patch(plt.Circle((x, y), r, fill=True, alpha=0.35, color="#1f6feb"))
        ax.add_patch(plt.Circle((x, y), r, fill=False, color="#0b3d91", linewidth=0.8))
    ax.plot([0, 1, 1, 0, 0], [0, 0, 1, 1, 0], color="black", linewidth=1)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_aspect("equal")
    ax.set_title(title)
    ax.axis("off")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)
