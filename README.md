<h1 align="center">Web2BigTable: A Bi-Level Multi-Agent Framework for<br>Web-to-Table Search</h1>

<p align="center">Decompose complex tasks. Dispatch parallel workers. Evolve better strategies from every run.</p>

<p align="center">
  <a href="#what-is-web2bigtable"><b>English</b></a> ·
  <a href="#chinese-summary"><b>中文摘要</b></a>
</p>

---

## What Is Web2BigTable?

Web2BigTable is a **bi-level multi-agent framework for web-to-table search** — given a natural-language query and a target schema, it autonomously searches the open web and returns a structured table whose rows are entities, whose columns are the requested attributes, and whose cells are independently verified against web sources. It handles both **wide search** (broad-coverage tasks that assemble many consistent rows across heterogeneous sources) and **deep search** (single complex queries resolved by chaining indirect clues across many hops).

An **upper-level orchestrator** decomposes the task and dispatches sub-problems to **lower-level worker agents** that solve them in parallel and coordinate through a shared workspace to reduce redundant exploration and reconcile conflicting evidence. The system is **self-evolving** through a closed-loop run-verify-reflect process that jointly refines *how tasks are decomposed* and *how sub-tasks are solved* — adaptation is mediated through persistent, human-readable external memory, leaving the underlying LLMs frozen throughout.

<p align="center">
  <a href="https://arxiv.org/abs/2604.27221"><img src="https://img.shields.io/badge/arXiv-2604.27221-b31b1b?logo=arxiv&logoColor=white" alt="arXiv 2604.27221"></a>
  <img src="https://img.shields.io/badge/Version-0.1.0-blue?style=for-the-badge" alt="Version 0.1.0">
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/Self--Evolving-Decomposition-0284c7" alt="Self-evolving decomposition">
  <img src="https://img.shields.io/badge/Interface-TUI-111827" alt="TUI interface">
  <a href="https://memento.run/"><img src="https://img.shields.io/badge/Memento-Homepage-ff6f00" alt="Memento Homepage"></a>
</p>

<p align="center">
  <a href="#benchmark-results">Benchmark Results</a> ·
  <a href="#one-click-install">Install</a> ·
  <a href="#quick-start-developer">Quick Start</a> ·
  <a href="#key-features">Key Features</a> ·
  <a href="#what-makes-it-different">Why It Matters</a> ·
  <a href="#memento-ecosystem">Ecosystem</a> ·
  <a href="#citation">Citation</a>
</p>

---

## Benchmark Results

We evaluate Web2BigTable on two challenging benchmarks:

- [**WideSearch**](https://widesearch.github.io/) — a benchmark for complex, multi-step information retrieval tasks requiring parallel search, data extraction, and structured output across diverse domains.
- [**XBench-DeepSearch**](https://arxiv.org/abs/2505.03829) — a benchmark for evaluating deep research capabilities on real-world questions requiring multi-hop reasoning and comprehensive web search.

<table>
<tr><td>
<p align="center">
  <img src="figures/widesearch.png" width="100%" alt="WideSearch bubble chart">
</p>
<p align="center"><b>WideSearch</b></p>
<p align="center"><sub>Performance landscape on WideSearch (Avg@4). Position encodes Row F1 (x) and Item F1 (y); label encodes Success Rate. Dashed lines show frontier single-agent Item F1. Web2BigTable dominates all three metrics simultaneously.</sub></p>
</td></tr>
</table>

<table>
<tr><td>
<p align="center">
  <img src="figures/xbench_deepsearch.png" width="100%" alt="XBench-DeepSearch bar chart">
</p>
<p align="center"><b>XBench-DeepSearch</b></p>
<p align="center"><sub>Accuracy on XBench-DeepSearch. Web2BigTable (73.0%) surpasses all open-source agentic models and rivals frontier proprietary systems.</sub></p>
</td></tr>
</table>

---

<table>
<tr><td>
<p align="center">
  <img src="figures/team.png" width="100%" alt="Web2BigTable architecture">
</p>
<p align="center"><b>System Architecture</b></p>
<p align="center"><sub>Three-stage architecture of Web2BigTable. <b>Stage 1 (Orchestrate):</b> an Orchestrator LLM reads decomposition strategies from Strategy Memory <i>S<sub>o</sub></i> through a Skill Router and partitions the user query into <i>N</i> subtasks (each with instruction and output schema). <b>Stage 2 (Execute):</b> parallel worker agents resolve execution skills from a Shared Skill Bank <i>S<sub>w</sub></i> (dynamic retrieval + self-repair) and coordinate asynchronously through a Shared Workboard <i>m<sub>e</sub></i> — file-locked, tag-partitioned — to avoid duplicated work and fill coverage gaps; partial outputs are aggregated into the structured BigTable. <b>Stage 3 (Evolve, training only — red arrows):</b> a Run-Verify-Reflect loop contrasts system output against a gold reference, clusters error patterns, and refines/modularises both decomposition skills (written back to <i>S<sub>o</sub></i>) and execution skills (written back to <i>S<sub>w</sub></i>). At inference time (black arrows), Stages 1–2 run with frozen <i>S<sub>o</sub></i> and <i>S<sub>w</sub></i> and no reflection.</sub></p>
</td></tr>
</table>

<table>
<tr><td>
<p align="center">
  <img src="figures/train_flow.png" width="100%" alt="Web2BigTable training flow">
</p>
<p align="center"><b>Training (Self-Evolving) Flow</b></p>
<p align="center"><sub>Training flow of <b>Web2BigTable</b> over one episode <i>k</i>. For each training query <i>q<sub>k</sub></i>, Stage&nbsp;1 reads the long-term orchestrator skills <i>S<sub>o</sub></i> and decomposes <i>q<sub>k</sub></i> into subtasks <b>τ</b>. Stage&nbsp;2 dispatches the subtasks to <i>N</i> parallel workers, which read execution skills from <i>S<sub>w</sub></i> and read/write the short-term workboard <i>m<sub>e</sub></i> until convergence. Stage&nbsp;3 verifies the aggregated output <i>X<sub>k</sub></i> against the gold reference, produces the structured reflection <i>r<sub>o</sub><sup>k+1</sup></i>, and consolidates it into both <i>S<sub>o</sub></i> (via <i>M<sub>o</sub></i>) and <i>S<sub>w</sub></i> (via <i>M<sub>w</sub></i>). Episodes are processed sequentially: the bottom black loop moves from episode <i>k</i> to <i>k+1</i> without replanning within an episode. After <i>K</i> episodes, the two skill banks (<i>S<sub>o</sub><sup>*</sup></i>, <i>S<sub>w</sub><sup>*</sup></i>) are frozen and returned as the training output, then used unchanged during inference.</sub></p>
</td></tr>
</table>

<table>
<tr><td>
<p align="center">
  <img src="figures/inference_flow.png" width="100%" alt="Web2BigTable inference flow">
</p>
<p align="center"><b>Inference Flow</b></p>
<p align="center"><sub>Inference flow of <b>Web2BigTable</b> on an unseen user query <i>q</i>. Using the trained skill banks <i>S<sub>o</sub><sup>*</sup></i> and <i>S<sub>w</sub><sup>*</sup></i> as frozen read-only inputs, Stage&nbsp;1 decomposes <i>q</i> into subtasks <b>τ</b>. Stage&nbsp;2 runs <i>N</i> parallel workers that resolve execution skills from <i>S<sub>w</sub><sup>*</sup></i> and coordinate through the shared workboard <i>m<sub>e</sub></i> (per-query, short-term); their partial outputs {<i>x<sub>i</sub></i>} are aggregated into the structured big table <i>X</i>. No verification, reflection, or memory update is performed: the system runs a single forward pass and returns <i>X</i>.</sub></p>
</td></tr>
</table>

---

## Key Features

> **Core question.** Web2BigTable is not about building yet another chatbot wrapper.
> It is about **how to decompose hard tasks into parallel subtasks, coordinate workers effectively, and evolve better decomposition strategies from every run**.

<table>
<tr>
<td width="33%" valign="top">
<b>Decompose intelligently</b><br>
Evolved orchestrator skills route tasks to the best decomposition strategy — split by entity, time, category, rank, or dependency.
</td>
<td width="33%" valign="top">
<b>Execute in parallel</b><br>
Up to 10 Memento-S workers run concurrently, coordinating through a shared workboard to avoid redundant work and merge partial results.
</td>
<td width="33%" valign="top">
<b>Evolve from experience</b><br>
Decomposition strategies are evolved from past task executions — the system clusters task patterns and generates specialised orchestrator skills automatically.
</td>
</tr>
</table>

| Feature | Why it matters |
| --- | --- |
| **Multi-agent orchestration via MCP** | An orchestrator agent decomposes tasks and dispatches subtasks to parallel workers through a FastMCP server, enabling true concurrent execution rather than sequential tool calls. |
| **Learned decomposition strategies** | Decomposition strategies (task-router + 11 decompose-* patterns) are learned from task experience, so the system continuously improves how it breaks down different types of tasks. |
| **Shared workboard coordination** | Workers read and edit a shared markdown workboard for inter-agent communication — claim sections, post partial results, and avoid duplicate work without central locking. |
| **Semantic skill routing** | BM25 + sentence-transformer embeddings + LLM selection ensure each worker picks the best skill for its subtask, even as the skill library grows. |
| **Ops-based execution engine** | Workers use a JSON ops architecture (not function calling) with filesystem, terminal, web, workboard, and meta operations, enabling fine-grained multi-round execution within each skill. |
| **Textual TUI** | A rich terminal interface for submitting tasks, inspecting per-worker execution steps, viewing live workboard state, and reading the final synthesised output. |

## What Makes It Different?

Web2BigTable is organised as a three-stage `Orchestrate → Execute → Evolve` pipeline. The first two stages run on every query; the third runs only during training and writes its lessons back into persistent external memory.

| Stage | What it means |
| --- | --- |
| **Orchestrate** | An Orchestrator LLM reads decomposition strategies from Strategy Memory <i>S<sub>o</sub></i> via a Skill Router, picks the best-matching pattern for the incoming query, and partitions it into <i>N</i> self-contained subtasks (instruction + output schema). |
| **Execute** | Parallel worker agents resolve execution skills from a Shared Skill Bank <i>S<sub>w</sub></i> with dynamic retrieval and self-repair, and coordinate asynchronously through a file-locked, tag-partitioned Shared Workboard <i>m<sub>e</sub></i> — claiming sections, posting partial findings, and reconciling conflicts as the global state evolves. Outputs are aggregated into a structured BigTable. |
| **Evolve** *(training only)* | A Run-Verify-Reflect loop contrasts system output against a gold reference, clusters error patterns, and refines/modularises *both* decomposition skills (written back to <i>S<sub>o</sub></i>) and execution skills (written back to <i>S<sub>w</sub></i>). At inference time the two memories are frozen and read-only. |

The key difference from prior multi-agent systems is **bi-level co-evolution**: most frameworks adapt either *how to plan* (decomposition) or *how to act* (execution skills), but not both. Web2BigTable jointly refines them through the same closed-loop reflection, mediated entirely by persistent, human-readable external memory — the underlying LLMs are never fine-tuned.

---

## One-Click Install

```bash
curl -sSL https://raw.githubusercontent.com/Web2BigTable/Web2BigTable/main/install.sh | bash
```

<table>
<tr><td>
<p align="center">
  <img src="figures/terminal-demo.gif" width="100%" alt="Web2BigTable install and launch demo">
</p>
<p align="center"><sub>One command to install, one command to launch. The installer sets up dependencies, downloads router assets, configures API keys, and creates the <code>web2bigtable</code> command.</sub></p>
</td></tr>
</table>

The installer will:
- Install `uv` (if not present)
- Clone the repository
- Install all dependencies (Memento-S + orchestrator)
- Download router assets (skill catalog + optional embeddings)
- Configure `.env` interactively (API keys)
- Create the `web2bigtable` command

## Quick Start (Developer)

```bash
git clone https://github.com/Web2BigTable/Web2BigTable.git
cd Web2BigTable

# Install Memento-S worker dependencies
cd Memento-S && uv sync --python 3.12 && cd ..

# Install orchestrator dependencies
uv sync --python 3.12
```

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=anthropic/claude-sonnet-4-5
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
SERPER_API_KEY=...
```

Then launch:

```bash
web2bigtable
```

<details>
<summary><b>Configuration</b></summary>

All configuration is centralised in environment variables. Key settings:

| Variable | Default | Description |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | — | API key for LLM calls (required) |
| `OPENROUTER_MODEL` | `anthropic/claude-sonnet-4-5` | Model for Memento-S workers |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | LLM API base URL |
| `SERPER_API_KEY` | — | API key for web search skill (serper.dev) |
| `MAX_WORKERS` | `10` | Max parallel workers per task |
| `SEMANTIC_ROUTER_ENABLED` | `true` | Enable semantic skill pre-filtering |
| `SEMANTIC_ROUTER_TOP_K` | `4` | Number of candidate skills for LLM routing |
| `SKILL_DYNAMIC_FETCH_ENABLED` | `true` | Auto-fetch missing skills from catalog |
| `DEBUG` | `false` | Enable debug logging |
| `WORKSPACE_DIR` | `Memento-S/workspace` | Workboard location shown in TUI |

</details>

## Built-in Skills

| Skill | Description |
| --- | --- |
| `filesystem` | Read, write, edit, search, and manage files and directories |
| `terminal` | Execute shell commands with safety checks |
| `web-search` | Google search via Serper + URL fetching |
| `uv-pip-install` | Python package management via uv/pip |
| `skill-creator` | Dynamically create new skills at runtime |

Workers automatically select the best skill for each subtask via semantic routing (BM25 + embeddings + LLM). If no existing skill matches, the system can dynamically fetch or create new skills on demand.

## TUI

```bash
web2bigtable
```

- Submit tasks directly from the interface (`Ctrl+Enter` or **Run Task**)
- Session-scoped worker list with per-worker status (`live` / `finished`)
- Click any worker row to inspect execution steps and events
- Live workboard view showing real-time inter-worker coordination
- Final orchestrator output panel

| Shortcut | Action |
| --- | --- |
| `Ctrl+Enter` | Run task |
| `r` | Refresh worker list |
| `c` | Copy final output to clipboard |
| `q` | Quit |

## Developer Notes

<details>
<summary><b>Project structure</b></summary>

```text
Web2BigTable/
├── tui_app.py                          # Textual TUI — primary interface
├── main.py                             # Standalone entry point (non-TUI)
├── install.sh                          # One-click installer
├── pyproject.toml                      # Root project (orchestrator deps + entry point)
├── orchestrator/
│   ├── orchestrator_agent.py           # LangChain orchestrator agent
│   └── mcp_server.py                   # FastMCP server (execute_subtasks + workboard)
├── orchestrator_skills/                # Auto-generated decomposition strategies
│   ├── task-router/                    # Routes queries to decompose strategies
│   ├── workboard/                      # Shared workboard coordination
│   ├── decompose-split-by-entity/      # Split by entity/brand
│   ├── decompose-split-by-time-period/ # Split by chronological range
│   ├── decompose-split-by-category/    # Split by categorical dimension
│   ├── decompose-split-by-rank-segment/# Split by rank ranges
│   ├── decompose-annual-rank-stats/    # Annual ranking statistics
│   ├── decompose-comparative-data-extraction/ # Comparative data extraction
│   ├── decompose-constrained-set-search/      # Constrained set search
│   ├── decompose-entity-benchmarking/  # Entity benchmarking
│   ├── decompose-geographic-registries/# Geographic registry lookup
│   ├── decompose-linear-multi-hop-dependency/ # Linear multi-hop dependency
│   ├── decompose-multimedia-source-verification/ # Multimedia source verification
│   └── decompose-temporal-event-logs/  # Temporal event log extraction
├── Memento-S/                          # Worker agent (submodule)
│   ├── core/
│   │   ├── agent/memento_s_agent.py    # Worker agent class
│   │   ├── config.py                   # Configuration & constants
│   │   ├── router.py                   # Skill routing (BM25 + embeddings + LLM)
│   │   ├── llm.py                      # LLM wrapper (OpenRouter)
│   │   ├── skill_engine/               # Planning, execution, bridge ops
│   │   └── tools/                      # Tool implementations
│   └── skills/                         # Built-in skill definitions
├── figures/                            # README figures
├── docs/                               # Documentation
└── logs/                               # Worker trajectory logs (*.jsonl)
```

</details>

<details>
<summary><b>Tech stack</b></summary>

| Layer | Technology |
| --- | --- |
| Interface | Textual (TUI) |
| Orchestration | LangChain + MCP (Model Context Protocol) |
| Worker framework | Memento-S (ops-based skill execution) |
| LLM access | OpenRouter (multi-provider) |
| Skill routing | BM25 (jieba) + sentence-transformers (BAAI/bge-m3) + LLM selection |
| MCP transport | FastMCP (stdio) |
| Coordination | Shared workboard (thread-safe markdown read/write/edit) |
| Execution | uv sandbox + subprocess isolation |
| Async runtime | asyncio |
| Build and packaging | uv + hatchling |

</details>

## Reproducing Offline Skill Induction & Benchmark Evaluation

All offline skill-induction, frozen evaluation, ablation, open-weight model, statistical significance, and contamination-audit pipelines are unified directly inside this repository.

### 1. Reproducible Offline Skill Induction (`data/revision/` → `orchestrator_skills/`)

`training/induce_skills.py` executes the closed-loop **Run → Verify → Reflect** pipeline strictly from the frozen revision datasets under `data/revision/` (`wideseek_r1_external20.jsonl` and `xbench_adapted20.jsonl`) and emits full SHA-256 provenance manifests (`induction_manifest.json`), trajectories, and verification reports:

```bash
# Full 40-task (20 WideSeek-R1 + 20 adapted XBench) offline skill induction
./training/run_induction.sh \
  --skills-dir training/artifacts/repro_40/orchestrator_skills \
  --output-dir training/artifacts/repro_40

# Scaling ablation (e.g., 5+5 = 10 tasks, seed 0)
./training/run_induction.sh --wide-limit 5 --deep-limit 5 --seed 0 \
  --skills-dir training/artifacts/scale10_s0/orchestrator_skills \
  --output-dir training/artifacts/scale10_s0

# Wide-only (zero-shot XBench) ablation
./training/run_induction.sh --wide-limit 20 --deep-limit 0 \
  --skills-dir training/artifacts/wide_only20/orchestrator_skills \
  --output-dir training/artifacts/wide_only20
```

### 2. Frozen Benchmark Evaluation & Ablations

All evaluation scripts enforce read-only frozen skill banks (`FROZEN_WORKER_SKILLS=1`) by default—no verification, reflection, skill creation, or skill updating occurs at test time:

```bash
# WideSearch (full frozen system, 4 repeats for Avg@4 / Max@4)
uv run python eval/run_widesearch.py --all --n-repeats 4 --output eval/results/ws_full

# WideSearch ablations
uv run python eval/run_widesearch.py --all --no-skills --output eval/results/ws_no_skills
uv run python eval/run_widesearch.py --all --no-workboard --output eval/results/ws_no_workboard
uv run python eval/run_widesearch.py --all --no-worker-skills --output eval/results/ws_no_worker_skills

# Score WideSearch predictions with official evaluator
uv run python eval/evaluate_widesearch.py \
  --predictions eval/results/ws_full/predictions.jsonl \
  --benchmark-path /path/to/WideSearch

# XBench-DeepSearch
uv run python eval/run_xbench.py \
  --dataset /path/to/DeepSearch-2510.csv \
  --n-repeats 4 --max-workers 5 --output eval/results/xbench_full

# Cross-benchmark zero-shot transfer (DeepWideSearch / GISA)
uv run python eval/run_generic_benchmark.py \
  --benchmark-name DeepWideSearch \
  --dataset /path/to/deepwidesearch.jsonl \
  --n-repeats 4 --output eval/results/deepwidesearch
```

### 3. Open-Weight / Self-Hosted Models (vLLM, SGLang, Ollama)

Both offline induction and frozen evaluation accept any OpenAI-compatible server via `--base-url`:

```bash
uv run python eval/run_widesearch.py --all --n-repeats 4 \
  --orchestrator-model Qwen/Qwen3-32B \
  --worker-model Qwen/Qwen3-32B \
  --base-url http://localhost:8000/v1 \
  --output eval/results/ws_qwen3
```

### 4. Contamination Audit, Open-Weight Provenance & Statistical Significance

Provenance artefacts archived under `data/revision/provenance/` include:
- Primary 40-task offline induction manifest, reflection clusters, contamination audits, and runtime telemetry (`induction_manifest.json`, `reflection_clusters.json`, `contamination_*.json`, `telemetry_audit.json`);
- Three-seed pure open-weight offline induction stability archives (`open_weight_3seed/seed{42,43,44}/`, run end-to-end with `Qwen/Qwen3-32B` and zero proprietary API calls).

```bash
# Audit lexical overlap between data/revision + orchestrator_skills and an evaluation set
python3 scripts/audit_contamination.py \
  --induction data/revision/xbench_adapted20.jsonl \
  --eval-set /path/to/xbench_decoded.json \
  --skills-dir orchestrator_skills

# Paired bootstrap significance test with Holm-Bonferroni correction
python3 eval/stats_and_logs.py significance \
  --ours eval/results/ws_full/eval_results.json \
  --baselines eval/results/ws_no_skills/eval_results.json eval/results/ws_no_workboard/eval_results.json \
  --metric item_f1

# Trajectory audit (timeouts, latency percentiles, worker skill counts & cross-run Jaccard)
python3 eval/stats_and_logs.py audit-logs \
  --traj-dirs eval/results/ws_full/trajectories
```

## FAQ

| Problem | Solution |
| --- | --- |
| Skills not found | Check that `Memento-S/skills/` exists and skill catalog is downloaded. |
| API timeout | Increase the model timeout or switch to a faster model in `.env`. |
| Import errors | Make sure both virtual environments are active: `Memento-S` and root. |
| Web search fails | Check whether `SERPER_API_KEY` is configured in `.env`. |
| Workers stuck | Check `logs/worker-*.jsonl` for error details. Increase `MAX_WORKERS` if tasks queue. |
| Workboard conflicts | Workers use tagged sections — check `.workboard.md` for malformed edits. |

## Memento Ecosystem

Web2BigTable is part of the broader **Memento** project family.

| Resource | Link | Description |
| --- | --- | --- |
| **Memento Homepage** | [memento.run](https://memento.run/) | The hub for all Memento series projects and research |
| **Memento-Skills** | [GitHub](https://github.com/Web2BigTable/Memento-Skills) | Single-agent self-evolving skill framework |
| **Web2BigTable** | [GitHub](https://github.com/Web2BigTable/Web2BigTable) | Multi-agent orchestration with self-improving decomposition (this repo) |
| **Discord Community** | [Join Discord](https://discord.com/invite/ztFS5YmB) | Discussion, Q&A, feature requests, and collaboration |

## Citation

If you find Web2BigTable useful in your research, please cite:

```bibtex
@misc{huang2026web2bigtablebilevelmultiagentllm,
      title={Web2BigTable: A Bi-Level Multi-Agent LLM System for Internet-Scale Information Search and Extraction},
      author={Yuxuan Huang and Yihang Chen and Zhiyuan He and Yuxiang Chen and Ka Yiu Lee and Huichi Zhou and Weilin Luo and Meng Fang and Jun Wang},
      year={2026},
      eprint={2604.27221},
      archivePrefix={arXiv},
      primaryClass={cs.AI},
      url={https://arxiv.org/abs/2604.27221},
}
```

## Chinese Summary

<details>
<summary><b>点击展开中文摘要</b></summary>

Web2BigTable 是一个多智能体协作系统，核心思路是将复杂任务分解为可并行执行的子任务，由多个 Memento-S 工作智能体同时处理，并通过共享工作板（workboard）进行协调。

系统围绕 `路由 → 分解 → 执行 → 合成` 的在线流程构建。编排智能体（Orchestrator）通过 task-router 识别任务类型，匹配最佳的 decompose-* 分解策略，将任务拆分为独立子任务；工作智能体通过语义路由选择最佳技能并行执行，通过共享 workboard 进行协调；最后编排智能体聚合结果，生成最终响应。

在 WideSearch 基准测试中，Web2BigTable 在 Row F1（63.5）、Item F1（80.1）和 Success Rate（38.5）三项指标上全面超越 o3-high、Gemini 2.5 Pro、Claude Sonnet 4 等前沿基线。在 XBench-DeepSearch 上达到 73.0% 准确率，超越所有开源智能体模型，接近前沿商业系统。

</details>

## Licence

MIT
