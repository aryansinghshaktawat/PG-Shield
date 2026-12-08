#!/usr/bin/env python3
"""Render the report's architecture / data-flow diagram (Figure 1)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "figures" / "architecture.png"

INK = "#0F1722"
MUTED = "#5B6B7C"
ARROW = "#475569"

BLUE_F, BLUE_L = "#E8EFFD", "#2563EB"
GREEN_F, GREEN_L = "#E7F7F1", "#047857"
RED_F, RED_L = "#FDECEC", "#DC2626"
AMBER_F, AMBER_L = "#FEF3D8", "#B45309"
SLATE_F, SLATE_L = "#EEF2F6", "#94A3B8"


def box(ax, x, y, w, h, title, sub, fill, line, sub_lines=1):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.0,rounding_size=0.09",
        facecolor=fill, edgecolor=line, linewidth=1.35,
    ))
    ty = y + h * (0.68 if sub_lines == 1 else 0.74)
    ax.text(x + w / 2, ty, title, ha="center", va="center",
            fontsize=10.6, fontweight="bold", color=INK)
    sy = y + h * (0.28 if sub_lines == 1 else 0.34)
    ax.text(x + w / 2, sy, sub, ha="center", va="center",
            fontsize=8.4, color=MUTED, linespacing=1.35)


def arrow(ax, a, b, dashed=False, color=ARROW):
    ax.add_patch(FancyArrowPatch(
        a, b, arrowstyle="-|>", mutation_scale=13, linewidth=1.5,
        color=color, linestyle="--" if dashed else "-",
        shrinkA=0, shrinkB=0,
    ))


def flabel(ax, x, y, text, color=BLUE_L):
    ax.text(x, y, text, fontsize=8.2, fontweight="bold", color=color,
            ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.16", facecolor="white",
                      edgecolor="none", alpha=0.95))


def main():
    fig, ax = plt.subplots(figsize=(14, 7.5), dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7.5)
    ax.set_aspect("equal")
    ax.axis("off")

    # containers / components
    box(ax, 0.30, 4.30, 2.00, 1.20, "Operator", "browser · terminal",
        SLATE_F, SLATE_L)
    box(ax, 3.20, 4.30, 2.90, 1.20, "dashboard :8080", "FastAPI console",
        BLUE_F, BLUE_L)
    box(ax, 7.20, 5.80, 3.30, 1.10, "db-insecure :5433",
        "intentionally weak baseline", RED_F, RED_L)
    box(ax, 7.20, 2.40, 3.30, 1.70, "db-hardened :5434",
        "TLS + SCRAM · RLS · RBAC\nmasking view · pgcrypto\n"
        "containment function (F6)", GREEN_F, GREEN_L, sub_lines=3)
    box(ax, 11.40, 2.60, 1.60, 1.10, "CSV audit log", "pg_audit_logs",
        SLATE_F, SLATE_L)
    box(ax, 11.00, 4.50, 2.50, 1.20, "dam-sentinel", "4 rules · JSONL alerts",
        AMBER_F, AMBER_L)
    box(ax, 7.20, 0.30, 3.30, 0.90, "AES-256 backup",
        "SHA-256 verified restore test", SLATE_F, SLATE_L)

    # F1 operator -> dashboard
    arrow(ax, (2.30, 4.90), (3.20, 4.90))
    flabel(ax, 2.75, 5.06, "F1")

    # F2 dashboard -> insecure (routed above hardened box)
    ax.plot([4.65, 4.65], [5.50, 6.35], color=ARROW, linewidth=1.5)
    arrow(ax, (4.65, 6.35), (7.20, 6.35))
    flabel(ax, 5.95, 6.52, "F2")

    # F2 dashboard -> hardened
    arrow(ax, (4.65, 4.30), (7.20, 3.25))
    flabel(ax, 5.95, 3.62, "F2")

    # F3 hardened -> logs
    arrow(ax, (10.50, 3.25), (11.40, 3.25))
    flabel(ax, 10.95, 3.41, "F3")

    # F4 logs -> sentinel
    arrow(ax, (12.20, 3.70), (12.20, 4.50))
    flabel(ax, 12.36, 4.10, "F4")

    # F5 containment callback (dashed)
    arrow(ax, (11.05, 4.50), (9.75, 4.10), dashed=True, color=RED_L)
    flabel(ax, 10.42, 4.42, "F5", RED_L)

    # F8 hardened -> backup
    arrow(ax, (8.85, 2.40), (8.85, 1.20))
    flabel(ax, 9.02, 1.80, "F8")

    # legend / notes
    ax.text(0.32, 0.82, "Solid: request and control flow  ·  "
            "Dashed: containment callback",
            fontsize=8.2, color=MUTED, ha="left", va="center")
    ax.text(0.32, 0.52, "F6 runs inside PostgreSQL  ·  "
            "F7 merges ledger and alerts into the console",
            fontsize=8.2, color=MUTED, ha="left", va="center")
    ax.text(12.30, 1.05, "localhost only\n127.0.0.1", fontsize=7.8,
            color=MUTED, ha="right", va="center", linespacing=1.3)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.12,
                facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
