---
name: multi-provider-research
description: "Orchestrate optimal multi-provider deep research across GPT-6.3-Astra, latest Claude Opus, and Gemini 4 Neon and Gemini Helium in T3 Code."
metadata:
  owner: WinarG14
  added: 2026-12-01
  evidence-basis: 2026-12-01 multi-model coding routing meta-evaluation (Sol 9.3/10, Opus 7.5/10, Hydrogen swarm 6.7/10; Codex role upgraded to GPT-6.3-Astra High on 2026-12-12)
---

# Multi-Provider Deep Research Playbook

**Never use `gemini-4-hydrogen` for any task, even as a fallback. Use Gemini Helium (`gemini-helium`) if a wide sweep is needed.**

Use this skill whenever a task needs multi-angle external research, benchmark verification, market comparison, pricing/ROI modeling, or developer/community sentiment synthesis in T3 Code (regardless of whether the current session runs on Claude, Codex, or Gemini).

Registry first: if `~/.ai-skills/model-roles.json` exists, take exact targets from `codex_judge_research`, `research_strategy`, `research_gap_fill` and `research_wide_sweep`; otherwise use the defaults below.

## 1. Provider roles and limits

The 2026-12-01 benchmark did not measure Gemini Helium. Its wide sweep role is a routing decision.

| Provider & Model (T3 Target) | Search Backend & Limits | Best Role | Known Failure Modes (Guard Against) |
|---|---|---|---|
| **GPT-6.3-Astra** (`codex`, `<catalog gpt-6.3-astra>`, `high`; never default to `gpt-6.1-sol` or `gpt-6.2-sol`) | Configured `web_search` MCP (e.g., Tavily -> local SearXNG fallback) + direct HTTPS/curl full-page reads when native web search is unavailable on a custom proxy. | **#1 Quantitative, Pricing & Primary-Source Auditor** (benchmarks, official rate cards, reproducible ROI & sensitivity math, hypothesis stress-testing) | Can hit external search API quota limits late in long runs if local SearXNG is off; tends to stay narrow on model catalog unless open-weight / secondary models are explicitly listed upfront. |
| **Claude Opus (latest)** (`claudeAgent`, `high`) | Native Anthropic `WebSearch` + `WebFetch` (zero external search API quota). **Blocked on `reddit.com`.** | **#1 Strategic Framing, Adoption Telemetry & Reality-Gap Analyst** (fast ~7 min; real-world workflows, surveys, operational traps like cache breaks, harness lock-in, contamination) | Zero Reddit coverage; stops at search summaries (`"page not identified"`) unless explicitly required to `WebFetch` top primary pages; can miss niche quantitative studies and return false negatives. |
| **Gemini 4 Neon** (`antigravity`, `high`) | Native Google Search grounding (`search_web`; zero external search API quota; **searches `reddit.com` freely**). | **Coordinator, Verifier & Fast 3-to-5-Min Gap-Filler** (`reddit.com` practitioner signal, missing open-weight / Asian lab rows, live cross-checking of conflicts, blind CEO cold-read QA) | `search_web` returns opaque Vertex redirect URLs (`vertexaisearch.cloud.google.com/grounding-api-redirect/...`); resolve or verify canonical URLs before putting them in a deliverable. |
| **Gemini Helium (`antigravity`, `gemini-helium`, `thought_level: "high"`)** | Confirm search access before starting. | **Wide catalog sweep only** for 15+ vendors or 8+ categories. | Cap search tracks, check primary sources and resolve redirect links before citation. |

## 2. Default Optimal Research Architecture

### Tier A (Default for 85% of Executive Research & Benchmark Decks): 2-Agent Core + Fast Neon Gap-Fill
Run **2 specialist delegates in parallel** and **1 targeted fast sweep**.

1. **Delegate 1: GPT-6.3-Astra (`codex`, `<catalog gpt-6.3-astra>`, `reasoningEffort: "high"`; never `gpt-6.1-sol` or `gpt-6.2-sol` unless explicitly asked) as Quantitative, Pricing & Primary-Source Auditor**
   - Mandate: Primary leaderboards, official vendor pricing/cliffs, hypothesis stress-testing, and reproducible ROI / break-even / sensitivity formulas.
   - Mandatory prompt guardrails:
     - Explicitly list ALL model families in scope upfront (including open-weight / budget models like DeepSeek, GLM, Kimi, Qwen, and mid-tier SKUs) so it does not stay overly narrow.
     - Prioritize official primary URLs early (before hitting any external search API quota ceiling) and open load-bearing pages directly via HTTPS.
     - Label every figure `[Measured]` (with canonical URL + date) or `[Modeled/Inferred]` (with explicit formula).
2. **Delegate 2: Claude Opus (latest) (`claudeAgent`, `effort: "high"`) as Strategic Framing, Community & Reality-Gap Analyst**
   - Mandate: Practitioner task taxonomies, market adoption surveys, real-world workflow combos, and benchmark-vs-reality failure modes (rework, caching, harness sensitivity, contamination).
   - Mandatory prompt guardrails:
     - Explicitly exclude `reddit.com` from its brief (its search tool blocks Reddit; do not waste its turns).
     - Require it to call `WebFetch` on its top 5 to 8 load-bearing primary pages so headline stats are verified directly, never left as unpinned search-summary candidates.
     - Opus 5.6 research trim (Addy Osmani playbook, Dec 2026; research prompts ONLY, never coding): `"Keep each tool output small. Use narrow search terms and print only the few lines or the one section you need. Widen only if the first look misses. The reader sees only your final answer, not your research, so anything you found and left out is lost to them."`
3. **Fast Gap-Fill & Verification Pass (3 to 5 min): Gemini 4 Neon (`antigravity`, `thought_level: "high"`)**
   - If the coordinator is already Gemini 4 Neon, run directly; if the coordinator is Claude or Codex, spawn one lightweight `antigravity` `gemini-4-neon` delegate.
   - Mandate: (a) run targeted `reddit.com` practitioner searches via Google Search grounding, (b) fill any missing horizontal rows (e.g., Asian open-weight labs, specialized subagents, GUI benchmarks), and (c) cross-verify any conflicting numbers between Astra and Opus.

### Tier B (Massive 15+ Vendor / 8+ Category Landscapes ONLY): Full 3-Provider Triad
Add **Gemini Helium (`antigravity`, `gemini-helium`, `thought_level: "high"`)** only when 15+ vendors or 8+ distinct categories would overwhelm the two core researchers. Include these three rules in the Helium prompt.
1. Cap parallel subagent tracks at **2 to 3 non-overlapping tracks** (budget 8 to 10 searches each) with an explicit stall-cancellation rule.
2. **Ban low-trust SEO aggregators** (`codingfleet`, `tech-now`, `benchlm`, `kie.ai`, etc.) for headline scores; allow only official model cards, official pricing pages, and primary leaderboards.
3. Require clean canonical source domains/URLs (never leave opaque `vertexaisearch.cloud.google.com/grounding-api-redirect/...` strings as final citations).

## 3. T3 Code Orchestration Protocol (Any Starting Model)
1. Call `orchestrator_capabilities` once at thread start to confirm live `providerInstanceId` and exact model IDs (`codex`, `claudeAgent`, `antigravity`).
2. Launch delegates via `delegate_task` in `"mode": "async"` with distinct `clientRequestId`s and dedicated output file paths under the task folder (`research/01_...md`, `research/02_...md`). If `~/.ai-skills/model-roles.json` exists and a provider hits a quota or account failure, confirm the failed child stopped (`task_status` + `t3_thread_read`) and switch the same model to its next listed fallback. Never run Claude on `antigravity`, switch model families silently or use an unlisted proxy. Without a registry, stop and report the provider failure.
3. Never poll running delegates (`task_status`, `sleep`, loops); let T3 completion notifications wake you.
4. Never use em dashes (U+2014) or en dashes (U+2013) in prompts or outputs.

## 4. Mandatory Synthesis & Verification Gate
Before building any report or executive slide deck from the research outputs:
1. **Reconcile contradictions:** Compare overlapping numbers across Astra, Opus, Neon and, for Tier B, Gemini Helium. Keep primary-page verified values; discard unnormalized aggregator numbers and flag unresolved conflicts explicitly.
2. **Global citation hygiene:** Assign every verified primary source one consistent ID (`[1]`..`[N]`) and tie inline superscripts across every slide/section directly to footers and a master source registry.
3. **Executive readability check (when building CEO / leadership decks):** Before final delivery, run one fresh blind **Gemini 4 Neon** cold-reader pass on rendered slide PNGs to strip engineering jargon and verify the "so what", then pass its rewrite list to **Claude Opus (latest, High)** to apply and verify with `lint` and visual QA.
