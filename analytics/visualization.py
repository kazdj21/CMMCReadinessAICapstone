"""Matplotlib charts generated from the deterministic analytics result."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any


def save_family_coverage_chart(metrics: dict[str, Any], output: str | Path) -> Path:
    """Save a horizontal bar chart for all corpus families, including zeroes."""
    # Keep Matplotlib's cache out of user-profile folders in managed environments.
    os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "crai-matplotlib"))
    import matplotlib
    matplotlib.use("Agg")  # headless report generation works without a desktop
    import matplotlib.pyplot as plt

    families = metrics["by_family"]
    labels = [f"{code} ({row['accepted_objective_count']}/{row['objective_count']})" for code, row in families.items()]
    values = [row["reviewed_coverage_percent"] for row in families.values()]
    fig, ax = plt.subplots(figsize=(9, 5.8))
    ax.barh(labels, values, color="#2878a5")
    ax.set_xlabel("Objectives with accepted evidence associations (%)")
    ax.set_title("Readiness preparation coverage by reference family")
    ax.set_xlim(0, max(100, max(values, default=0)))
    ax.grid(axis="x", alpha=0.25)
    ax.invert_yaxis()
    fig.tight_layout()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=160)
    plt.close(fig)
    return target


def save_mapping_state_chart(metrics: dict[str, Any], output: str | Path) -> Path:
    """Save review-state counts as a simple bar chart."""
    os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "crai-matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    counts = metrics["mapping_status_counts"]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(list(counts), list(counts.values()), color=["#26804b", "#d79c00", "#bd3333", "#6c63a8"])
    ax.set_ylabel("Mapping records")
    ax.set_title("Current mapping review states")
    ax.tick_params(axis="x", rotation=18)
    fig.tight_layout()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=160)
    plt.close(fig)
    return target
