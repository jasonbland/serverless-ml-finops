#!/usr/bin/env python3
"""
Phase 5 — turn dashboards/*.csv into committed matplotlib PNG figures (no AWS).

Reproducible-from-code charts for the paper/README. Power BI is the separate manual
layer; these are the versioned, regenerable figures. Skips any chart whose CSV is
missing/empty so it is safe to run before cost data has landed.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # headless (CI)
import matplotlib.pyplot as plt  # noqa: E402

D = Path(__file__).resolve().parent.parent / "dashboards"


def read(name):
    p = D / name
    if not p.exists():
        return None
    with open(p) as f:
        return list(csv.DictReader(f))


def fig_cost_by_service():
    rows = read("cost_by_service.csv")
    if not rows:
        return
    rows = [r for r in rows if float(r["cost_usd"]) > 0] or rows
    svc = [r["service"] for r in rows]
    cost = [float(r["cost_usd"]) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(svc[::-1], cost[::-1], color="#2a78d6")
    ax.set_xlabel("Cost (USD)")
    ax.set_title("AWS cost by service (Project=capstone)")
    fig.tight_layout()
    fig.savefig(D / "cost_by_service.png", dpi=150)
    plt.close(fig)
    print("wrote cost_by_service.png")


def fig_cost_over_time():
    rows = read("cost_over_time.csv")
    if not rows:
        return
    series = defaultdict(dict)
    for r in rows:
        series[r["service"]][r["date"]] = float(r["cost_usd"])
    dates = sorted({r["date"] for r in rows})
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for svc, dmap in series.items():
        ax.plot(dates, [dmap.get(d, 0.0) for d in dates], marker="o", label=svc)
    ax.set_ylabel("Daily cost (USD)")
    ax.set_title("Daily cost by service")
    ax.legend(fontsize=8)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(D / "cost_over_time.png", dpi=150)
    plt.close(fig)
    print("wrote cost_over_time.png")


def fig_unit_cost():
    rows = read("unit_cost.csv")
    if not rows:
        return
    m = {r["metric"]: r["value_usd"] for r in rows}
    labels = ["actual billed", "list price"]
    vals = [float(m.get("actual_billed_per_1000", 0)), float(m.get("list_price_per_1000", 0))]
    fig, ax = plt.subplots(figsize=(5, 4.5))
    bars = ax.bar(labels, vals, color=["#9ec5f4", "#184f95"])
    ax.set_ylabel("USD per 1,000 requests")
    ax.set_title("Cost per 1,000 API requests")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"${v:.4f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(D / "unit_cost.png", dpi=150)
    plt.close(fig)
    print("wrote unit_cost.png")


# Okabe-Ito colorblind-safe palette.
CB = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "vermillion": "#D55E00"}


def fig_latency_vs_memory():
    """Execution latency (p50/p99/max) vs memory — line chart, position encoding."""
    rows = read("experiment_memory.csv")
    if not rows:
        return
    mems = sorted({int(r["memory_mb"]) for r in rows})
    x = list(range(len(mems)))
    series = {"exec_p50_ms": ("p50", CB["blue"]), "exec_p99_ms": ("p99", CB["orange"]),
              "exec_max_ms": ("max", CB["green"])}
    lookup = {(int(r["memory_mb"]), r["metric"]): float(r["value"]) for r in rows}
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for metric, (label, color) in series.items():
        ys = [lookup.get((m, metric)) for m in mems]
        if any(v is None for v in ys):
            continue
        ax.plot(x, ys, marker="o", color=color, linewidth=2, label=label)
        ax.annotate(f"{ys[-1]:.1f}", (x[-1], ys[-1]), textcoords="offset points",
                    xytext=(6, 0), color=color, fontsize=9, va="center")
    ax.set_xticks(x); ax.set_xticklabels([f"{m}" for m in mems])
    ax.set_xlabel("Lambda memory (MB)"); ax.set_ylabel("Execution latency (ms)")
    ax.set_title("More memory buys latency: p99 drops as memory rises")
    ax.set_ylim(bottom=0); ax.legend(title="percentile", fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(D / "latency_vs_memory.png", dpi=150); plt.close(fig)
    print("wrote latency_vs_memory.png")


def fig_cost_vs_memory():
    """Cost per 1,000 vs memory — zero-baseline bars (the point is it barely moves)."""
    rows = [r for r in (read("experiment_memory.csv") or []) if r["metric"] == "cost_per_1000_usd"]
    if not rows:
        return
    rows.sort(key=lambda r: int(r["memory_mb"]))
    mems = [f"{r['memory_mb']}" for r in rows]
    cost = [float(r["value"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(mems, cost, color=CB["blue"])
    ax.set_ylim(0, max(cost) * 1.25)  # zero baseline — honest: bars look flat
    ax.set_xlabel("Lambda memory (MB)"); ax.set_ylabel("Cost per 1,000 requests (USD)")
    ax.set_title("Memory is a latency lever, not a cost lever (~2% over 8x memory)")
    for b, v in zip(bars, cost):
        ax.text(b.get_x() + b.get_width() / 2, v, f"${v:.5f}", ha="center", va="bottom", fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(D / "cost_vs_memory.png", dpi=150); plt.close(fig)
    print("wrote cost_vs_memory.png")


def fig_throttle_vs_concurrency():
    """Throttle rate vs client concurrency — dot plot; the spread at c=8 is the finding."""
    rows = read("throttle_by_concurrency.csv")
    if not rows:
        return
    xs = [int(r["concurrency"]) for r in rows]
    ys = [float(r["throttle_pct"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(xs, ys, s=70, color=CB["vermillion"], zorder=3, edgecolor="white", linewidth=0.8)
    # Range bar where multiple runs share a concurrency (shows the variance).
    from collections import defaultdict
    grp = defaultdict(list)
    for x, y in zip(xs, ys):
        grp[x].append(y)
    for x, vals in grp.items():
        if len(vals) > 1:
            ax.plot([x, x], [min(vals), max(vals)], color=CB["vermillion"], alpha=0.4, linewidth=6, zorder=1)
    ax.set_xticks(sorted(set(xs)))
    ax.set_xlabel("Client concurrency"); ax.set_ylabel("Throttle rate (%)")
    ax.set_title("Throttling tracks concurrency vs. the quota (10), not memory")
    ax.set_ylim(bottom=-2); ax.grid(True, axis="y", alpha=0.3)
    ax.annotate("3 memory configs at c=8\n(spread = run-to-run variance)", (8, max(grp[8])),
                textcoords="offset points", xytext=(-150, -6), fontsize=8, color=CB["vermillion"])
    fig.tight_layout(); fig.savefig(D / "throttle_vs_concurrency.png", dpi=150); plt.close(fig)
    print("wrote throttle_vs_concurrency.png")


def main():
    csvs = ("cost_by_service.csv", "cost_over_time.csv", "unit_cost.csv",
            "experiment_memory.csv", "throttle_by_concurrency.csv")
    if not any((D / n).exists() for n in csvs):
        print("No dashboards/*.csv yet — run cost-query first. Nothing to plot.")
        return
    fig_cost_by_service()
    fig_cost_over_time()
    fig_unit_cost()
    fig_latency_vs_memory()
    fig_cost_vs_memory()
    fig_throttle_vs_concurrency()
    print(f"Figures written to {D}")


if __name__ == "__main__":
    main()
