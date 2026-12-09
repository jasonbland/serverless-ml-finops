# Architecture & Design Decisions

This document explains *why* the pipeline is built the way it is — the trade-offs behind the
serverless design, the FinOps measurement approach, and the operational instrumentation. For *how*
to run it, see the [README](README.md).

## Table of Contents

- [The research question](#the-research-question)
- [System design](#system-design)
- [Key design decisions](#key-design-decisions)
- [The FinOps narrative](#the-finops-narrative)
- [Observability](#observability)
- [Security posture](#security-posture)
- [Limitations & future work](#limitations--future-work)

---

## The research question

> **What does it cost to serve a machine-learning model on a serverless AWS stack, and how is that
> cost distributed across services?**

The model itself is intentionally trivial — a logistic-regression Hall-of-Fame classifier. Holding
the model constant keeps the study focused on the **serving pipeline's cost and operations**, which is
where the Cloud Engineering value lies. A "better" model would change nothing about the cost structure
this project measures.

---

## System design

A request path with no always-on compute:

```
Client → API Gateway (HTTP API) → Lambda (hof-inference) → JSON response
```

Supporting infrastructure, all Terraform-managed and tagged `Project=capstone`:

- **S3** (versioned) — stores the model artifact; versioning supports the MLOps "model lineage" story.
- **CloudWatch** — log group (14-day retention), a dashboard, and saved Logs Insights queries.
- **IAM** — a least-privilege Lambda execution role and a GitHub OIDC role for CI.
- **Cost Explorer + a cost-allocation tag** — the FinOps measurement surface.

---

## Key design decisions

### Pure-Python inference (no ML libraries at runtime)

Packaging scikit-learn/numpy into a Lambda is the classic serverless-ML pain point (layer size,
cold-start weight, build complexity). Instead, training exports just the model's coefficients, scaler
mean/scale, and intercept to `model_params.json`. The Lambda re-implements scoring in ~10 lines of
standard-library Python:

```
p = sigmoid( Σ coefᵢ · (xᵢ − meanᵢ) / scaleᵢ  +  intercept )
```

**Trade-off:** this only works for models reducible to a small parameter set (linear/logistic models,
small trees). For a deep net you'd accept a container image or a layer. For this workload it means a
**2-file deployment package, no layer, minimal cold start** — and a unit test asserts the pure-Python
path matches the scikit-learn pipeline to 1e-5, so the shortcut is provably equivalent.

### Serverless over a container/instance

API Gateway + Lambda means **zero cost at idle** and no capacity to manage — the right default for
spiky, low-volume inference. The trade-off is per-request latency (cold starts) and a per-request
pricing model, both of which this project *measures* rather than assumes.

### Cost Explorer over CUR

The Cost and Usage Report (CUR) is higher fidelity but requires an S3 bucket with a specific policy, a
`us-east-1`-pinned provider, and a delivery lag. Cost Explorer's `GetCostAndUsage` API — filtered by the
`Project` tag, grouped by `SERVICE` + `USAGE_TYPE` — is sufficient for per-service and per-1,000-prediction
figures with far less setup. CUR remains the backstop if line-item fidelity is ever needed.

### Terraform for everything

The entire stack is `apply`/`destroy`-able. This is both good hygiene (nothing lingers to bill) and
part of the thesis: **reproducible-from-code** infrastructure is what lets the cost measurement be
re-run and trusted.

### OIDC for CI → AWS

GitHub Actions assumes a scoped IAM role via web-identity federation — **no long-lived access keys**
stored as secrets. The CI role grants only Cost Explorer read and `cloudwatch:GetMetricData`.

---

## The FinOps narrative

The most interesting finding is a FinOps lesson, not an engineering one.

**Measured on a post-free-tier (paid) account, the bill is 100% API Gateway — Lambda compute cost \$0.**
Cost Explorer (`Project=capstone`) over the load tests: API Gateway \$0.269, Lambda \$0.000, S3/CloudWatch
≈\$0. Two services sit in the same request path yet bill completely differently, and the reason is their
**different free-tier models**:

- **Lambda = \$0** — Lambda has a **perpetual always-free tier** (1M requests + 400,000 GB-seconds per
  month, every account, never expires). The entire inference workload fits under it.
- **API Gateway = \$0.269** — its free allowance is the **12-month** type, which has **expired** on this
  matured account, so it bills from the first request.

The measured unit cost backs out to **\$0.001 per 1,000 requests** — which *exactly* equals the API
Gateway HTTP API list price (\$1.00/M). The actual bill validates the published-price model to the dollar.
All-in at list price is **≈\$0.0012/1,000** (the extra \$0.0002 is Lambda's request charge, itself \$0 here
under always-free). The takeaway: at serverless volumes you pay for **request plumbing, not inference** —
compute is <0.5% of the theoretical cost and \$0 of the actual one.

The **Lambda memory experiment** (128 → 1024 MB) confirms this directly: an **8× memory increase moves
total cost ~2%** because compute is noise. Memory is a *latency* lever (p99 execution 13.7 → 3.7 ms), not
a cost lever — counter to the common "tune Lambda memory to save money" advice, which only applies when
compute is a meaningful share of the bill.

### When is serverless the right call? (break-even)

Cost alone doesn't decide architecture — the decision is **serverless vs. always-on**. Modeling the
measured marginal cost (\$1.20/M requests) against always-on alternatives (`scripts/breakeven.py`):

| Always-on option | Fixed \$/mo | Serverless cheaper below |
|---|--:|--:|
| t4g.nano | \$3.07 | **~2.5M req/mo (~85k/day)** |
| Fargate (0.25 vCPU) | \$8.88 | ~7.4M req/mo |
| t4g.small | \$12.26 | ~10.2M req/mo |

Below ~2.5M requests/month, pay-per-request serverless is cheaper; above it, a \$3 always-on instance
wins. (An always-on public endpoint also needs a load balancer, ~\$16/mo, which pushes the crossover
far higher — serverless wins longer.) This is the decision rule the whole cost study produces.

### Finding: cold-start churn throttles at a constrained concurrency quota

Load tests surfaced throttling that at first looks like a simple concurrency-limit hit but is actually
a **cold-start × low-quota interaction** — a more interesting result. The account's **Lambda
concurrent-execution quota is 10** (AWS now starts new accounts well below the historical 1,000).

- A high-burst run (~40k requests): **25,071 reached Lambda (0 errors), 14,926 throttled** → exactly
  14,926 API Gateway 5xx.
- A *throttled-should-be-impossible* run at **client concurrency 8** (under the quota of 10): **still
  36% throttled** (12,835 / 20,000), at only **147 req/s**.

That second run is the tell. At ~94 successful inferences/sec and 1.6 ms execution, **steady-state
concurrency is ≈ 0.4** — it cannot exceed a quota of 10 on execution alone. Backing out the per-request
time, each successful request took **~82 ms end-to-end vs. 1.6 ms of execution**: the ~80 ms gap is
**cold-start initialization**, and Lambda counts an environment as busy for the *entire* init. At 128 MB
the function cold-starts constantly, so the 8 in-flight requests are 8 concurrency slots parked in init,
bursting against the 10-slot ceiling and throttling a steady fraction. Lowering client concurrency
doesn't help, because throttled 5xx return in ~5 ms — the client just cycles faster and keeps the
pressure on.

**FinOps implication:** throttled requests still incur **API Gateway request charges but zero Lambda
compute cost** — an under-provisioned serverless endpoint *pays for its own failures*. The levers are
(a) run under the quota with low client concurrency, (b) raise the quota via Service Quotas, or
(c) **increase memory** — which shortens cold-start init, freeing slots sooner and *reducing* throttling
(the memory experiment is expected to show this cross-effect: memory as a lever on cost, latency, *and*
throttle rate). For cost-per-1,000, the unit cost is normalized by **actual served predictions** (Lambda
invocations), not total requests, so throttled 5xx don't dilute the headline number.

---

## Observability

Operational instrumentation, defined in `terraform/observability.tf`:

- **Structured JSON logging** — one line per invocation (`event, request_id, cold_start, latency_ms,
  prediction, hof_probability, status`). CloudWatch Logs Insights auto-discovers the fields, so latency
  percentiles and prediction distributions are queryable without a parse step.
- **CloudWatch dashboard** (`capstone-mlfinops`) — one pane: invocations/errors/throttles, Duration
  percentiles, concurrency, and the API Gateway request/latency/error metrics.
- **Saved Logs Insights queries** — latency-by-cold-start, predictions-breakdown, recent-errors.
- **In-pipeline metrics** — the CI `load-test` action pulls the same metrics via `GetMetricData` and
  writes them to the Actions job summary, so the pipeline reports its own health.

This maps directly to real-world ops practice: dashboards for the at-a-glance view, structured logs for
drill-down, and metrics surfaced where the work happens (the CI run) instead of only in a console.

---

## Security posture

- **No stored cloud credentials in CI** — OIDC web-identity federation; the role trust is scoped to this repo.
- **Least privilege** — the CI role is read-only (Cost Explorer + CloudWatch metrics); the Lambda role is `AWSLambdaBasicExecutionRole` only.
- **Secrets hygiene** — `*.tfstate`, `*.tfvars`, `.env`, keys, and the trained `*.joblib` are gitignored; only the parameter JSON is committed.
- **Cost guardrail** — a \$5 AWS Budget alarm bounds blast radius.

**Known gap (Tier-3 future work):** the *deploy* identity is still a local admin key. A production setup
would replace it with a least-privilege deploy role and move Terraform state to a remote backend (S3 + DynamoDB lock).

---

## Limitations & future work

- **Billing latency (24–48h)** drives the whole schedule — cost can't be read in the same run that
  generates load; the pipeline polls and notifies instead.
- **Tier-dependent bill** — actual cost depends on the account's free-tier status (here, post-free-tier:
  Lambda \$0 via always-free, API Gateway billing); the list-price unit cost is the generalizable figure.
- **Single-region, single-function** — no multi-region or canary story; out of scope for a cost study.
- **Break-even uses planning-number capacities** — the always-on req/month capacities are conservative
  estimates, not benchmarks; the crossover is driven by fixed monthly cost ÷ serverless per-request.
- **Snapshot vs. live-data guard (planned).** The committed `dashboards/*.csv` are a point-in-time
  *measurement snapshot* from the load tests, but the scheduled pipeline treated them as a live artifact:
  with no active load, daily runs queried near-empty cost windows and committed ~\$0 data over the real
  snapshot. Interim fix — the daily `schedule` trigger was removed (manual `workflow_dispatch` only).
  **Planned hardening:** gate the commit step on a validity threshold so a run only overwrites the snapshot
  when it clears a minimum bar (e.g. measured API requests ≥ a floor and non-trivial billed cost);
  sub-threshold runs are treated as no-ops (artifact-only, no commit), so a quiet window can never clobber
  a real measurement. Better still, write dated snapshots (`dashboards/history/<date>/`) and keep the
  canonical capstone snapshot immutable.
- **Future work:** remote Terraform state; a least-privilege deploy role; X-Ray tracing for per-request
  spans; a published static cost report; a quota-increase run to show the throttle-free high-volume regime.
