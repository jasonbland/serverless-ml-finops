#!/usr/bin/env python3
"""
FinOps break-even: serverless (per-request, no fixed cost) vs. always-on alternatives
(fixed monthly cost, "free" marginal requests until saturated). Finds the monthly request
volume where each always-on option becomes cheaper than serverless, and writes a CSV +
a chart for the capstone.

Serverless marginal cost is measured/confirmed in this project: API Gateway HTTP API
$1.00/M requests dominates; Lambda request $0.20/M; compute is <0.5%. Default
SERVERLESS_PER_REQUEST below reflects that (list price). Always-on prices are us-east-2
on-demand list prices (no 1-yr/3-yr commitment) — adjust in ALWAYS_ON.

Usage:
  python breakeven.py                 # default assumptions → CSV + PNG
  python breakeven.py --per-request 0.0000012
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dashboards"

# Serverless marginal cost per request (list price). API Gateway $1.00/M + Lambda req
# $0.20/M + negligible compute ≈ $1.20/M = $0.0000012/request.
SERVERLESS_PER_REQUEST = 1.2e-6

# Always-on options: fixed $/month (on-demand, 730 h) + capacity (req/month it can serve
# before you'd need a second instance). Capacity is a conservative planning number for a
# trivial-inference workload, not a benchmark.
ALWAYS_ON = [
    {"name": "t4g.nano (0.5 GB)", "monthly_usd": 3.07, "capacity_per_month": 50_000_000},
    {"name": "t4g.small (2 GB)", "monthly_usd": 12.26, "capacity_per_month": 200_000_000},
    {"name": "Fargate 0.25vCPU/0.5GB", "monthly_usd": 8.88, "capacity_per_month": 50_000_000},
]
# Note: always-on options also need a load balancer for a public HTTPS endpoint; an ALB is
# ~$16.20/mo base. Set ADD_ALB=True to include it (makes serverless win far longer).
ADD_ALB = False
ALB_MONTHLY = 16.20


def breakeven_requests(fixed_monthly: float, per_request: float) -> float:
    """Monthly request volume where serverless cost == the option's fixed cost."""
    return fixed_monthly / per_request if per_request else float("inf")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-request", type=float, default=SERVERLESS_PER_REQUEST,
                    help="serverless marginal $/request (default from measured list price)")
    ap.add_argument("--add-alb", action="store_true", help="add an ALB base cost to always-on options")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    per_req = args.per_request
    add_alb = args.add_alb or ADD_ALB

    rows = []
    for opt in ALWAYS_ON:
        fixed = opt["monthly_usd"] + (ALB_MONTHLY if add_alb else 0.0)
        be = breakeven_requests(fixed, per_req)
        rows.append({
            "option": opt["name"],
            "fixed_monthly_usd": round(fixed, 2),
            "serverless_per_request_usd": per_req,
            "breakeven_requests_per_month": round(be),
            "breakeven_requests_per_day": round(be / 30.0),
        })

    with open(OUT / "breakeven.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"Serverless marginal cost: ${per_req:.7f}/request  (${per_req*1e6:.2f}/million)"
          + ("  [+ALB on always-on]" if add_alb else ""))
    print(f"{'Option':28s} {'Fixed $/mo':>11s} {'Break-even req/mo':>18s} {'req/day':>12s}")
    for r in rows:
        print(f"{r['option']:28s} {r['fixed_monthly_usd']:>11.2f} "
              f"{r['breakeven_requests_per_month']:>18,.0f} {r['breakeven_requests_per_day']:>12,.0f}")

    _chart(per_req, add_alb, rows)
    print(f"\nWrote breakeven.csv + breakeven.png to {OUT}")


def _chart(per_req: float, add_alb: bool, rows: list) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib not installed — skipping chart; CSV still written)")
        return

    # Monthly cost vs volume: serverless line through origin + a flat line per always-on option.
    max_req = max(r["breakeven_requests_per_month"] for r in rows) * 1.6
    xs = [i * max_req / 100 for i in range(101)]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot([x / 1e6 for x in xs], [x * per_req for x in xs],
            label=f"Serverless (${per_req*1e6:.2f}/M req)", linewidth=2.2, color="#1f77b4")

    for opt, color in zip(ALWAYS_ON, ["#d62728", "#2ca02c", "#9467bd"]):
        fixed = opt["monthly_usd"] + (ALB_MONTHLY if add_alb else 0.0)
        ax.axhline(fixed, linestyle="--", linewidth=1.3, color=color,
                   label=f"{opt['name']} (${fixed:.2f}/mo)")
        be = fixed / per_req
        ax.plot(be / 1e6, fixed, "o", color=color, markersize=6)
        ax.annotate(f"{be/1e6:.1f}M/mo", (be / 1e6, fixed),
                    textcoords="offset points", xytext=(6, 6), fontsize=8, color=color)

    ax.set_xlabel("Requests per month (millions)")
    ax.set_ylabel("Cost per month (USD)")
    ax.set_title("Break-even: serverless vs. always-on" + (" (+ALB)" if add_alb else ""))
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "breakeven.png", dpi=150)
    print("wrote breakeven.png")


if __name__ == "__main__":
    main()
