# Power BI build guide — capstone figures

Build these four figures in Power BI from the CSVs in this folder, then export each as PNG
for the capstone Final. Power BI is the manual presentation layer; the matplotlib PNGs here
are the reproducible mirror (same data, same conclusions).

**Palette (Okabe-Ito, colorblind-safe — use these exact hexes):**
blue `#0072B2` · orange `#E69F00` · green `#009E73` · vermillion `#D55E00`

**Setup:** copy this `dashboards/` folder into the VM. In Power BI Desktop → *Get Data →
Text/CSV* → load each CSV below. One `.pbix`, one report page per figure. Screenshot each
visual at a readable size (optionally with the taskbar clock showing, per the DATA-505 habit).

---

## Text & font standard (apply to EVERY figure)

Power BI font sizes are relative to the report canvas, and the figure shrinks again when
placed in the Final — so size text to look *slightly too big* on screen. Set these on each
visual (Format pane → the matching element):

| Element | Size | Weight |
|---------|------|--------|
| Title | **18–20 pt** | Bold |
| Axis titles (X and Y) | **13–14 pt** | Regular |
| Axis values (ticks) | **12 pt** | Regular |
| Data labels | **12–14 pt** | Regular |
| Legend | **12–13 pt** | Regular |

- **Font family:** use **Segoe UI** (Power BI's default) on *every* element of *every* figure —
  one typeface across all four figures so the set looks consistent in the paper. Don't mix in
  DIN, Arial, or Calibri.
- **Proportion fix:** if text still looks small, the visual is too big for the canvas. Either
  shrink the visual to ~60–70% of the page and crop to it when screenshotting, **or** set
  Canvas settings → Page size → Custom ≈ **700×450 px** (the ~7×4.5 ratio these figures use)
  and let the visual fill it.
- **Color:** titles/labels/axis text stay in default dark ink — never the series color.

---

## Figure 1 — Break-even (HERO) · `breakeven_series.csv`

- **Visual:** Line chart.
- **X axis:** `requests_per_month` (format: millions, e.g. "2.5M"). Type = Continuous.
- **Values (4 lines):** `serverless_usd`, `t4g_nano_usd`, `fargate_usd`, `t4g_small_usd`.
- **Colors:** serverless = **blue `#0072B2`**, make its line **thickest (4–5px)** — it's the hero;
  t4g.nano = orange `#E69F00`, Fargate = green `#009E73`, t4g.small = vermillion `#D55E00`.
- **Y axis:** "Monthly cost (USD)", **start at 0**.
- **Title:** *"Serverless is cheapest below ~2.5M requests/month"*
- The three always-on lines are flat; serverless slopes up and crosses nano at 2.56M,
  Fargate at 7.4M, small at 10.2M.
- **Mark the crossovers with a hierarchy — don't weight all three equally.** The nano
  crossover (~2.5M) is the headline (cheapest alternative, primary decision threshold);
  the other two are secondary reference points.
  - **Nano (~2.5M):** prominent. Analytics pane → X-Axis Constant Line → value `2558333` →
    dashed, darker grey → Data label on, text `Break-even ~2.5M`.
  - **Fargate (7.4M) and t4g.small (10.2M):** light touch. Add a small **text box** at each
    intersection with just the number (`7.4M`, `10.2M`) — not full vertical lines, so they
    read as secondary and don't fight the data lines.
  - Avoid giving all three equal-weight vertical rules — that flattens the hierarchy and the
    reader loses which threshold matters.
- **Legend:** on (4 series).

## Figure 2 — Cost by service · `cost_by_service.csv`

- **Visual:** Clustered **bar** chart (horizontal). Not a pie.
- **Y (axis):** `service` · **X (values):** `cost_usd`.
- **One color:** blue `#0072B2` (single series — no legend; the title names it).
- **Data labels:** on, format `$0.000`. Keep all four services (three sit at ~$0 — that's the point).
- **Title:** *"API Gateway is 100% of the bill; compute is $0"*

## Figure 3 — Latency + cost vs memory · `experiment_memory.csv`
**Two visuals side by side — never a dual axis.**

**3a (left) — Latency lines**
- **Visual:** Line chart.
- **X:** `memory_mb` · **Values:** `value` · **Legend:** `metric`.
- **Visual-level filter:** `metric` is in (`exec_p50_ms`, `exec_p99_ms`, `exec_max_ms`).
- **Colors:** p50 blue, p99 orange, max green. **Y starts at 0.**
- **Title:** *"More memory buys latency: p99 drops 20 → 3.7 ms"*

**3b (right) — Cost columns**
- **Visual:** Clustered **column** chart.
- **X:** `memory_mb` · **Values:** `value` · **Visual filter:** `metric` = `cost_per_1000_usd`.
- **One color** blue. **Y starts at 0** (critical — the bars should look nearly flat).
- **Data labels** `$0.00000`.
- **Title:** *"But memory barely moves cost (~2% over 8× memory)"*

## Figure 4 — Throttle vs concurrency · `throttle_by_concurrency.csv`

- **Visual:** Scatter chart.
- **X:** `concurrency` · **Y:** `throttle_pct` · **Details:** `note`
  (Details = `note` is required so the three runs at concurrency 8 render as separate dots
  instead of collapsing into one.)
- **Color:** vermillion `#D55E00`. Marker size ~10. **Y starts at 0.**
- **Title:** *"Throttling tracks concurrency vs. the quota (10), not memory"*
- Text box near the c=8 cluster: "3 memory configs at c=8 — 4.9% to 37.2% (run-to-run variance)".

---

## Export
Screenshot/export each visual → name them to match the Final's placeholders:
`fig1-breakeven.png`, `fig2-cost-by-service.png`, `fig3a-latency-memory.png`,
`fig3b-cost-memory.png`, `fig4-throttle-concurrency.png`. Send them over and they go
straight into the Week 7 Final, replacing the four `[!example]` placeholders.
