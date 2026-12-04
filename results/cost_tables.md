# Per-task cost tables

**Method:** Provider list prices (`litellm` `model_cost`, matching Google/OpenAI model cards) applied to per-run usage telemetry from the submitted traces; 5-task suite cost = sum across the five verified non-BSM tasks of mean per-run cost (`results/suite_costs.json`).
**Caching accounting:** Explicit `cached_input_tokens` were `0` on the Gemini suites, while **Mubit · GPT-5.4** recorded `3,654,502` cached tokens (`51.8%` of 5-task input) and **Mubit · GPT-5.4 Mini** recorded `6,020,864` cached tokens (`60.3%` of 5-task input) priced at `cache_read` rates. **Mubit · Gemini 3.1 Pro** recorded `0` explicit cached tokens in trace telemetry while Google billing applied implicit-cache accounting (`$17.00` across the 5 non-BSM tasks vs `$38.31` uncached list-rate upper bound).
**BSM status:** `blind_spectrum_monitoring` rows produced by `mubit_bsm` (non-Mubit solver) were removed pending a fresh 5-run Mubit-backed BSM suite. The verified 3-run `mubit_genai` BSM artifact (`results/blind_spectrum_monitoring/mubit-bsm-3.5flash.json.gz`, `g_b = 11.6%`) remains in `results/`.

All figures are mean per-run cost in USD (5 stateful runs per task). Suite total = sum of the five verified non-BSM task means.

---

## Core Mubit Unit Economics

The token costs below reflect **upstream LLM inference** when running CL-Bench with **opt-in `Learnings`** enabled:

- **`Pure Proxy` default (`learnings_enabled: false`):** Core Mubit forwards requests with **`0` modified prompt tokens** and captures telemetry asynchronously — adding zero prompt-token overhead.
- **Opt-in `Learnings` (`learnings_enabled: true`):** Activated explicitly per **Workspace**, per **Task**, or via `X-Mubit-Learnings: on`. CL-Bench assistive evaluations enable **Learnings** to measure `remember()` / `recall()` continual-learning gains.
- **`billing_mode` (`"contract" | "payg"`):** Enterprise `contract` accounts remain untouched on custom agreements. Self-serve `payg` accounts use **zero-surcharge serverless pricing** (retiring flat `$5/1k runs` debits and `10/day` spot-check burn) paired with **`EconomicsGuard`**, which automatically skips sub-breakeven mini/nano/flash-lite baselines (e.g., `gpt-4.1-nano`, `gpt-4o-mini`, `gpt-5-mini`, `gemini-3.1-flash-lite`) from weight compilation so they remain on Tier-1 **Knowledge** / **Pure Proxy** with zero GPU spend.

---

## Mubit · Gemini 3.7 Flash — 5-task total $17.84

Rates: input `$0.75/M` · output `$3.75/M` · cache-read `$0.075/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 2,095,266 | 0 | 103,371 | $1.96 |
| DB | 2,726,738 | 0 | 24,422 | $2.14 |
| Codebase | 10,350,348 | 0 | 67,134 | $8.01 |
| Poker *(mubit_poker hybrid)* | 6,519,728 | 0 | 21,346 | $4.97 |
| Cohort | 666,746 | 0 | 68,130 | $0.76 |
| **5-Task Total** | **22,358,826** | **0 (0.0%)** | **284,403** | **$17.84** |

## Mubit · Gemini 3.5 Flash — 5-task total $41.72

Rates: input `$1.50/M` · output `$9.00/M` · cache-read `$0.15/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 3,783,043 | 0 | 107,958 | $6.65 |
| DB | 3,841,819 | 0 | 24,653 | $5.98 |
| Codebase | 9,113,107 | 0 | 59,381 | $14.20 |
| Poker | 5,934,730 | 0 | 17,885 | $9.06 |
| Cohort | 3,338,097 | 0 | 91,044 | $5.83 |
| **5-Task Total** | **26,010,796** | **0 (0.0%)** | **300,921** | **$41.72** |

## Mubit · GPT-5.4 — 5-task total $13.55

Rates: input `$2.50/M` · output `$15.00/M` · cache-read `$0.25/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 1,505,229 | 723,354 | 73,716 | $3.24 |
| DB | 978,489 | 414,054 | 15,712 | $1.75 |
| Codebase | 2,009,728 | 1,321,011 | 50,704 | $2.81 |
| Poker | 360,119 | 717 | 35,607 | $1.43 |
| Cohort | 2,197,268 | 1,195,366 | 100,905 | $4.32 |
| **5-Task Total** | **7,050,833** | **3,654,502 (51.8%)** | **276,644** | **$13.55** |

## Mubit · GPT-5.4 Mini — 5-task total $4.66

Rates: input `$0.75/M` · output `$4.50/M` · cache-read `$0.075/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 1,299,320 | 757,914 | 54,282 | $0.71 |
| DB | 1,041,234 | 268,237 | 19,080 | $0.69 |
| Codebase | 4,969,375 | 3,816,755 | 73,057 | $1.48 |
| Poker | 420,042 | 38,758 | 41,462 | $0.48 |
| Cohort | 2,261,162 | 1,139,200 | 84,703 | $1.31 |
| **5-Task Total** | **9,991,133** | **6,020,864 (60.3%)** | **272,584** | **$4.66** |

## Mubit · Gemini 3.1 Flash-Lite — 5-task total $3.94

Rates: input `$0.25/M` · output `$1.50/M` · cache-read `$0.025/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 1,116,273 | 0 | 54,049 | $0.36 |
| DB | 950,003 | 0 | 9,221 | $0.25 |
| Codebase | 5,629,223 | 0 | 76,959 | $1.52 |
| Poker | 6,230,582 | 0 | 18,208 | $1.58 |
| Cohort | 463,558 | 0 | 67,236 | $0.22 |
| **5-Task Total** | **14,389,639** | **0 (0.0%)** | **225,673** | **$3.94** |

## Mubit · Gemini 3 Flash Preview — 5-task total $11.12

Rates: input `$0.50/M` · output `$3.00/M` · cache-read `$0.05/M`

| Task | Input tok/run | Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 2,105,962 | 0 | 59,155 | $1.23 |
| DB | 2,207,703 | 0 | 17,051 | $1.16 |
| Codebase | 6,677,168 | 0 | 93,983 | $3.62 |
| Poker | 7,646,970 | 0 | 29,006 | $3.91 |
| Cohort | 1,907,533 | 0 | 84,480 | $1.21 |
| **5-Task Total** | **20,545,336** | **0 (0.0%)** | **283,675** | **$11.12** |

## Mubit · Gemini 3.1 Pro — 5-task total $17.00 (implicit-cache accounting)

Rates: input `$2.00/M` · output `$12.00/M` · implicit-cache discount reflected in provider billing (`$17.00` vs `$38.31` uncached list-rate upper bound; trace telemetry logged `0` explicit cached tokens)

| Task | Input tok/run | Explicit Cached tok/run | Output tok/run | Cost/run |
|---|---:|---:|---:|---:|
| Sales | 611,078 | 0 | 66,530 | $1.27 |
| DB | 3,276,776 | 0 | 22,167 | $2.81 |
| Codebase | 5,350,256 | 0 | 72,074 | $5.02 |
| Poker | 6,291,170 | 0 | 27,187 | $5.21 |
| Cohort | 1,883,097 | 0 | 102,204 | $2.69 |
| **5-Task Total** | **17,412,377** | **0** | **290,162** | **$17.00** |
