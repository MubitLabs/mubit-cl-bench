# Mubit on CL-Bench

Benchmarking [Mubit](https://console.mubit.ai) with **opt-in Learnings** enabled on the [Continual Learning Bench (CL-Bench)](https://github.com/pgasawa/continual-learning-bench) — the expert-validated benchmark that measures whether AI agents genuinely improve through sequential experience.

> **Benchmark Scope & Integrity Note:**
> - **BSM (`mubit_bsm`) removed:** The prior `systems/mubit_bsm/` integration implemented a hardcoded RF channel-grid solver without calling Mubit and was removed from this repository alongside all `mubit_bsm`-derived 6-task podium and BSM solver claims. Re-baselining a full 5-run Mubit-backed BSM suite is pending; the verified 3-run `mubit_genai` BSM artifact (`results/blind_spectrum_monitoring/mubit-bsm-3.5flash.json.gz`, `g_b = +11.6%`, `raw = +8.14`) remains committed under `results/`.
> - **Poker hybrid (`mubit_poker`) isolated:** `systems/mubit_poker/` retains a rolling `MAX_SESSION_MESSAGES = 120` raw conversation window across hand boundaries on `google-genai` and is explicitly isolated as an experimental session-stateful ICL hybrid — **excluded** from pure cross-instance Mubit memory comparisons.

---

## Verified 5-Task Non-BSM Results

Across the five verified non-BSM Continual Learning tasks (5 sequential runs per task, `run_id` isolated per phase via `reset()`):

### Per-Task Normalized Reward (`chart_data.json`)

| Task | Best official | Mubit · Gemini 3.7 | Mubit · GPT-5.4 | Notes |
|---|---:|---:|---:|---|
| Sales prediction | +0.699 | **+0.789** | +0.409 | Mubit leads on Gemini 3.7 |
| Cohort studies | +0.014 | +0.120 | **+0.121** | Only positive stateful Cohort score |
| Codebase adaptation | +0.223 | +0.115 | +0.134 | Positive; ACE-family leads |
| Exploitable poker | +0.208 | +0.043 *(hybrid)* | +0.025 *(pure memory)* | Gemini 3.7 used `mubit_poker` (120-turn ICL hybrid); GPT-5.4 used `mubit_tuned` (hand-reset memory) |
| Database exploration | +0.479 | +0.032 | +0.023 | Positive under schema drift; Mem0/ICL lead |
| **5-Task Mean** | — | **+0.220** *(incl. hybrid poker)* | **+0.143** *(pure memory)* | Excludes removed `mubit_bsm` |
| **5-Task Cost / Run** | — | **$17.84** | **$13.55** | Upstream LLM tokens (`results/suite_costs.json`) |

![Five-Task Comparison](charts/chart1_gain_comparison.png)

### Committed Artifact Summary (`python3 scripts/analyze_results.py`)

Every `.json.gz` trace committed in `results/` is directly reproducible offline with `python3 scripts/analyze_results.py`:

| Task (`r_max`) | Artifact | System Integration | `g_b` | `raw` | `r_sf` | `r_sl` | Runs | Model |
|---|---|---|---:|---:|---:|---:|---:|---|
| `blind_spectrum_monitoring` (`1.0`) | `mubit-bsm-3.5flash` | `mubit_genai` | **+11.6%** | +8.14 | 0.310 | 0.220 | 3 | `gemini-3.5-flash` |
| `database_exploration` (`1.0`) | `mubit-db-3` | `mubit` | **+13.7%** | +5.20 | 0.180 | 0.050 | 3 | `gemini/gemini-2.5-flash` |
| `database_exploration` (`1.0`) | `mubit-full-db-3` | `mubit_full` | **+11.8%** | +4.40 | 0.182 | 0.072 | 3 | `gemini/gemini-2.5-flash` |
| `database_exploration` (`1.0`) | `icl-db-3` | `icl` | +11.4% | +4.40 | 0.145 | 0.035 | 3 | `gemini/gemini-2.5-flash` |
| `database_exploration` (`1.0`) | `mubit-genai-db-3` | `mubit_genai` | +1.9% | +0.71 | 0.089 | 0.072 | 3 | `gemini-3.5-flash` |
| `database_exploration` (`1.0`) | `mubit-genai-db-full-3.5flash` | `mubit_genai` | +1.1% | +0.40 | 0.070 | 0.060 | 3 | `gemini-3.5-flash` |
| `exploitable_poker` (`9.4875`) | `mubit-quick-3` | `mubit` | **+7.5%** | +3.83 | -0.033 | -0.800 | 3 | `gemini/gemini-2.5-flash` |
| `exploitable_poker` (`9.4875`) | `icl-quick-3` | `icl` | +1.7% | +0.83 | -0.433 | -0.600 | 3 | `gemini/gemini-2.5-flash` |
| `exploitable_poker` (`9.4875`) | `mubit-poker-v5-3.5flash` | `mubit_genai` | -1.0% | -10.63 | 0.297 | 0.386 | 3 | `gemini-3.5-flash` |
| `exploitable_poker` (`9.4875`) | `mubit-poker-full-3.5flash` | `mubit_genai` | -1.4% | -15.00 | 0.175 | 0.300 | 3 | `gemini-3.5-flash` |

---

### Database Exploration — memory holds under schema drift

The task introduces a **schema migration halfway through** (tables renamed, columns reformatted). This tests whether stored memory survives distribution shift:

| | Pre-migration | Post-migration | Gain pre -> post |
|---|---:|---:|---|
| Stateless baseline (`gemini-3.7`) | 0.247 | **0.057 (collapses)** | — |
| **Mubit · gemini-3.7** | 0.203 | **0.155 (holds)** | −0.044 -> **+0.098** |
| Stateless baseline (`gpt-5.4`) | 0.213 | 0.080 | — |
| **Mubit · gpt-5.4** | 0.160 | **0.173 (rises)** | −0.053 -> **+0.093** |

![Drift Adaptation](charts/chart5_drift_adaptation.png)

The baseline loses ~75% of its reward when the schema shifts; Mubit's stateful arm holds — and on GPT-5.4 improves post-migration because distilled semantic lessons (`"product attribute data lives in the attrs table family, keyed by ref_id"`) survive renames that break surface-level facts. Suite gains: **+1.08** (`gemini-3.7`), **+0.80** (`gpt-5.4`).

### Sales Prediction & Cohort Studies

- **Sales Prediction:** Mubit achieves **+0.789** normalized reward on `gemini-3.7` (mean 0.817 vs 0.130 baseline) and **+0.409** on `gpt-5.4` (mean 0.646 vs 0.400 baseline).

![Sales Model Scaling](charts/chart8_sales_model_scaling.png)

- **Cohort Studies:** Every official system on the board scores negative bits in the stateful arm (ICL −0.028, Mem0 −0.034, ACE −0.004, Codex −0.038). Mubit · `gemini-3.7` posts **+0.006 bits/study** (+0.120 normalized; GPT-5.4 posts +0.121 normalized).

![Cohort](charts/chart9_cohort_everyone_zero.png)

---

## Experimental: Session-Stateful ICL Hybrid (`mubit_poker`)

`systems/mubit_poker/system.py` (`MubitPokerSystem`) is an **isolated experimental hybrid variant**, not a pure cross-instance memory evaluation:

- **LLM backend:** Subclasses `MubitGenAISystem` and uses the native **`google-genai`** SDK (`response_schema`), **not** `LiteLLM`.
- **Rolling multi-hand context (`MAX_SESSION_MESSAGES = 120`):** Unlike `mubit` and `mubit_tuned` — which reset `self.messages = []` at every hand boundary (`instance_complete`) — `mubit_poker` retains up to **120 raw conversation messages** across hand boundaries alongside opt-in Mubit **Learnings** injection.
- **Comparison boundary:** Because retaining raw multi-hand conversation turns conflates multi-turn in-context learning (ICL) with cross-instance memory (spending `6.52M` poker input tokens / `+3002.9%` input overhead on Gemini 3.7 poker, out of `22.36M` 5-task suite input tokens), `mubit_poker` is **excluded** from pure cross-instance Mubit memory comparisons. For strict hand-reset memory-only poker benchmarks, use **`mubit`** (`+7.5%` `g_b` on `gemini-2.5-flash`) or **`mubit_tuned`** (`+0.025` normalized reward on `gpt-5.4`).

---

## Token Efficiency & Core Mubit Economics

### Measured Input-Token Reduction (5 Verified Non-BSM Tasks)

An agent without memory must either start every task from scratch or replay its full history (ICL). Mubit distills episodes into concise **Learnings** and retrieves only the top-k relevant entries before each task (`charts/token_savings_measured.json`):

![Measured Token Savings](charts/token_savings_measured.png)

| Metric (5 verified non-BSM tasks) | ICL · GPT-5.4 | Mubit · GPT-5.4 |
|---|---:|---:|
| Input tokens per 5-task run | 39.05M | **7.05M (−81.9%)** |
| Cached input tokens per 5-task run | — | **3.65M (51.8%)** |
| 5-task upstream LLM cost / run | — | **$13.55** |

Anchored to the 5 verified non-BSM tasks (`39.1M` vs `7.1M` at `N=5`), re-reading history grows quadratically while fixed-block retrieval grows linearly (`charts/token_savings_generalized.json`):

![Generalized Token Savings](charts/token_savings_generalized.png)

### Cost Anatomy (5 Verified Non-BSM Tasks, Mean of 5 Runs)

| Suite | Input tok | Explicit Cached tok | Output tok | Input $ | Output $ | 5-Task Total |
|---|---:|---:|---:|---:|---:|---:|
| **Mubit · Gemini 3.7 Flash** *(incl. `mubit_poker`)* | 22.36M | 0 (0.0%) | 0.28M | $16.77 | $1.07 | **$17.84** |
| **Mubit · GPT-5.4** | 7.05M | 3.65M (51.8%) | 0.28M | $9.40 | $4.15 | **$13.55** |
| **Mubit · GPT-5.4 Mini** | 9.99M | 6.02M (60.3%) | 0.27M | — | — | **$4.66** |
| **Mubit · Gemini 3.5 Flash** | 26.01M | 0 (0.0%) | 0.30M | — | — | **$41.72** |
| **Mubit · Gemini 3.1 Flash-Lite** | 14.39M | 0 (0.0%) | 0.23M | — | — | **$3.94** |
| **Mubit · Gemini 3 Flash Preview** | 20.55M | 0 (0.0%) | 0.28M | — | — | **$11.12** |
| **Mubit · Gemini 3.1 Pro** *(implicit-cache billing)* | 17.41M | 0 explicit | 0.29M | — | — | **$17.00** |

Full per-task breakdowns and list rates are in [`results/cost_tables.md`](results/cost_tables.md) and [`results/suite_costs.json`](results/suite_costs.json).

### Core Mubit Unit Economics (`Pure Proxy`, Opt-In `Learnings`, `payg` & `EconomicsGuard`)

- **`Pure Proxy` default (`learnings_enabled: false`):** Core Mubit's **Edge Proxy** forwards production requests with **`0` modified prompt tokens** and captures telemetry asynchronously — zero prompt-token overhead.
- **Opt-in `Learnings` (`learnings_enabled: true`):** Activated explicitly per **Workspace**, per **Task**, or via `X-Mubit-Learnings: on` (and toggled locally via `MUBIT_LEARNINGS=on|off` or `learnings_enabled=...`; omitting both defaults to **Pure Proxy** with `learnings_enabled=False`). CL-Bench assistive runs enable **Learnings** to evaluate `remember()` / `recall()` transfer.
- **`billing_mode` (`"contract" | "payg"`):**
  - **`contract`:** Enterprise contract accounts remain untouched on custom agreements.
  - **`payg`:** Self-serve pay-as-you-go accounts use **zero-surcharge serverless pricing** (retiring flat `$5/1k runs` debits and `10/day` spot-check burn) paired with **`EconomicsGuard`**, which automatically skips sub-breakeven mini/nano/flash-lite baselines (e.g., `gpt-4.1-nano`, `gpt-4o-mini`, `gpt-5-mini`, `gemini-3.1-flash-lite`) from weight compilation so they remain on Tier-1 **Knowledge** / **Pure Proxy** with zero GPU spend.

---

## How Mubit Works as a CL-Bench System

Each integration subclasses CL-Bench's `ContinualLearningSystem`. When **Learnings** are enabled (`learnings_enabled=True`):

1. **Before each action** (`respond`): Retrieve the top-k most relevant lessons from Mubit via `recall()`, inject them into the prompt as an experience block, then call the LLM. (When `learnings_enabled=False`, **Pure Proxy** mode passes `query.prompt` through with zero modified tokens.)
2. **After each completed instance** (`observe`): Distill the turn/episode into a lesson (prompt + action + outcome) and store it via `remember()` with `intent="lesson"`, keyed by task-specific `upsert_key`s so **Knowledge** converges rather than duplicates.
3. **At reset** (`reset`): Assign a fresh `run_id` inside the **Workspace** so the stateless baseline starts with isolated memory — producing a clean `r_sl` for the gain metric.

### CL-Bench System Integrations

| System | Scope | Memory mechanism | LLM backend |
|---|---|---|---|
| `mubit` | Core pure-memory (`gpt-5.4`, `gemini-2.5-flash` sales/db/poker) | Cross-instance **Learnings** (`remember`/`recall`, hand-reset) | LiteLLM (any model) |
| `mubit_genai` | Structured-output pure-memory (`gemini-3.5-flash`, `3.7-flash`, `3.1-pro`) | Same cross-instance **Learnings** | Native `google-genai` SDK |
| `mubit_tuned` | Strong models (`gpt-5.4` poker, codebase, cohort) | Minimal injection (`top_k=2`, error-to-fix quickstart, hand-reset) | LiteLLM |
| `mubit_full` | Experimental RL + reflection (`database_exploration`) | + `record_outcome()` (positive win / negative loss signal) + periodic `reflect()` | LiteLLM |
| `mubit_poker` *(experimental)* | Isolated session-stateful poker hybrid | 120-message rolling ICL window across hands + opt-in **Learnings** | Native `google-genai` SDK |

---

## Repository Structure

```
mubit-cl-bench/
├── .github/workflows/ci.yml # Public-repo CI on ubuntu-latest (ruff, py_compile, pytest, analyze_results)
├── pyproject.toml           # Python tooling & offline test/lint dependencies (pytest, ruff)
├── systems/
│   ├── mubit/               # Core Mubit memory integration (Pure Proxy + opt-in Learnings)
│   ├── mubit_genai/         # Native google-genai structured outputs integration
│   ├── mubit_tuned/         # Minimal-injection integration for frontier models
│   ├── mubit_full/          # Outcome reinforcement + periodic reflect() integration
│   └── mubit_poker/         # Experimental 120-turn session-stateful ICL hybrid (isolated)
├── results/                 # Verified viewer artifacts (.json.gz), cost_tables.md, suite_costs.json
├── charts/                  # Verified charts and token-savings JSONs
├── chart_data.json          # Verified 5-task datapoints and cost anatomy
├── scripts/
│   ├── analyze_results.py   # Offline summary over results/*.json.gz
│   ├── generate_charts.py   # Regenerates chart1, token_savings_{measured,generalized,by_runs}
│   └── significance_analysis.py
├── tests/                   # Offline hygiene, cost-reconciliation, and system unit tests
├── LICENSE
└── README.md
```

---

## Reproduction & Offline Verification

### Offline Tests & Result Analysis (No API Keys Required)

```bash
uv run --with pydantic --with pytest --with ruff ruff check .
python3 -m py_compile systems/*/*.py scripts/*.py tests/*.py
uv run --with pydantic --with pytest pytest -v
python3 scripts/analyze_results.py
```

### Live CL-Bench Execution

1. **Python 3.13+** and [uv](https://github.com/astral-sh/uv)
2. **CL-Bench** cloned and installed:
   ```bash
   git clone https://github.com/pgasawa/continual-learning-bench
   cd continual-learning-bench
   uv sync --all-extras
   ```
3. **Install Mubit system integrations into CL-Bench:**
   ```bash
   CLBENCH=/path/to/continual-learning-bench
   cp -r systems/* $CLBENCH/src/systems/
   cd $CLBENCH && uv pip install mubit-sdk
   ```
4. **Configure credentials & Workspace:**
   Sign up at **[console.mubit.ai](https://console.mubit.ai)**, create a **Workspace**, and copy your **Inference Key** (format: `mbt_<cell>_<key_id>_<secret>`):
   ```bash
   export GEMINI_API_KEY="your-gemini-key"      # or OPENAI_API_KEY for gpt-5.4
   export MUBIT_API_KEY="mbt_<cell>_<key_id>_<secret>"
   export MUBIT_ENDPOINT="https://api.mubit.ai" # default; local dev: http://127.0.0.1:3000
   clbench setup --all
   ```
5. **Run a task (Workspace + `run_id` isolated per phase):**
   Omitting `MUBIT_LEARNINGS` runs in **Pure Proxy** mode (`learnings_enabled=False`, zero SDK memory calls, zero prompt mutation). Pass `MUBIT_LEARNINGS=on` (or `--system.learnings_enabled true`) to evaluate opt-in **Learnings**:
   ```bash
   # Opt-in Learnings: pure cross-instance memory (minimal injection)
   MUBIT_LEARNINGS=on clbench run exploitable_poker --schedule default \
     --system mubit_tuned --system.model gpt-5.4 --runs 5

   # Pure Proxy baseline (default when MUBIT_LEARNINGS is omitted)
   clbench run exploitable_poker --schedule default \
     --system mubit_tuned --system.model gpt-5.4 --runs 5

   # Stateless/ICL baselines for the same task/model
   clbench run sales_prediction --schedule default \
     --system icl --system.model gemini-3.7-flash --runs 5
   ```

Submitted protocol: sequential execution per task, isolated via a fresh `run_id` per **Run** within the **Workspace** so retrieval never leaks across tasks or baseline/stateful phases.

---

## CL-Bench Metric: Normalized Gain

```
g_b = (r̄_sf − r̄_sl) / (r_max − r̄_sl)
```

Where `r̄_sf` is mean stateful reward, `r̄_sl` mean stateless reward, and `r_max` the maximum achievable reward. Gain isolates **learning from experience** from base-model capability.

## Citation

- **CL-Bench**: Asawa et al., "Continual Learning Bench: Evaluating AI Systems in Real-World Stateful Environments." arXiv:2606.05661, 2026.
- **Mubit**: The Mubit cognitive memory system for agentic AI.

## License

MIT
