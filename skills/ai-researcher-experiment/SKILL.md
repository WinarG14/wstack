---
name: ai-researcher-experiment
description: Run backup-first, anti-overfit sandboxed A/B experiments and evals (skills, prompts, code, models, UX) with visual data reports before live promotion. Use when asked for an A/B experiment, eval suite, hill climb, or measured before/after benchmark.
---

# AI Researcher Experiment (Backup-First, Hypothesis-Driven A/B Lab)

Use when testing an improvement, novel idea, refactor, prompt/skill change, model routing swap, or performance/UX hypothesis where you want measured proof before touching anything live.

**Do NOT use** for trivial 1-file edits, typo fixes, direct bug hotfixes with an obvious verified fix, or pure web research (use `multi-provider-research`). When auditing global prompt token budgets (`CLAUDE.md`/`GEMINI.md`/`AGENTS.md`), pair this workflow with a dedicated prompt-budget scorer if installed.

## Non-Negotiable Rules

1. **Zero live mutation before approval:** Never edit live skills, live prompts, main branches, or production configs until results pass all gates and the user explicitly approves (**Go live**).
2. **Backup and pre-register first:** Snapshot every target before experimenting, and write down the hypothesis, success metric, regression guard, and **explicit numeric Adopt / Iterate / Do Not Pursue cutoffs** (not just category labels) before running a single trial.
3. **Anti-overfit by construction:** Design candidates from first principles (general mechanisms, never hardcoded patches for one past case) and test on paired tracks (target cases + clean/regression/unseen Out-Of-Distribution (OOD) guard cases).
4. **Frozen, unbiased scoring:** Freeze the rubric or scorer before running candidates; never weaken a scorer to force a pass. Use deterministic checks where possible; when using an LLM judge, anonymize labels (`Variant A` / `Variant B`), strip H1 titles and arm/skill names before judging, and prefer a fresh-context or cross-provider judge.
5. **Clean-room confound control:** Run Baseline and Candidate(s) under identical conditions (same inputs, clean cache/state, zero leaked live edits or noisy tools). If a run is confounded, mark it `DISCARD (confounded)` and rerun cleanly.
6. **Honest verdicts include Do Not Pursue:** Discarding a candidate that fails to beat Baseline cleanly is a successful experiment, not a failure.
7. **Provider-portable execution:** Never hardcode one harness's tool names or pinned model strings. Use the active runtime's isolation and delegation mechanism (T3 Code: `delegate_task` + `isolation: "worktree"` and `html_preview`/`html_render`; Claude Code / Codex / Gemini CLI: native isolated worktrees/subagents/CLI sandboxes and standalone HTML + PNG export).

## Scale Rigor to the Stake

| Tier | When to use | Minimum protocol |
|---|---|---|
| **Light** | Small prompt/copy tweak, single script heuristic | Snapshot `before/`, 1 candidate vs Baseline, 3 to 5 target + 2 regression guard cases, 1 provider, compact metric table + chart. |
| **Standard** | Skill change, feature/perf optimization, routing rule | Snapshot `before/` + SHA-256 manifest, 1 to 3 candidates, dual-track (target + clean/unseen OOD), `results.tsv`, blind cross-provider check (when multi-provider), visual HTML report. |
| **Full** | Architecture bakeoff, core workflow/harness overhaul | Multi-variant or bounded autoresearch loop (`results.tsv`, explicit `KEEP`/`DISCARD`), multi-provider parity run, fresh-context validity audit (confounds, scorer leaks, rollback), executable `rollback.sh`, post-promotion live check. |

For multi-round hill climbing or a choice among eval tools, read `references/hillclimb-lane.md`.

## 5-Stage Loop

### Stage 1: Snapshot & Pre-Register
Create a dated isolated workspace (e.g., `scratch/exp_<YYYY-MM-DD>_<slug>/` or a clean git worktree) containing:
- `before/` backup of every live target + `before_sha256.txt` (or base git commit SHA).
- `hypothesis.md`: problem evidence, first-principles mechanism, primary metric, guard metrics (false positives, latency, cost, size/tokens), and **explicit numeric Adopt / Iterate / Do Not Pursue cutoffs**.

### Stage 2: First-Principles Candidate Design
- Ground the baseline problem in real evidence (past reviews, logs, profiles, or failures), not guesses.
- Build 1 focused candidate or 2 to 3 competing variants (e.g., conservative fix vs. novel architecture) in `candidate/` or isolated worktrees.
- Keep diffs minimal and domain-general; reject patches that memorize test fixtures.

### Stage 3: Clean-Room A/B & Anti-Overfit Evaluation
- Freeze the test suite and scorer in `eval/` before running any variant.
- Test **two mandatory buckets**:
  1. **Target track:** Realistic or synthetic cases exercising the desired gain.
  2. **Guard & Unseen OOD track:** Clean regression cases, negative/false-positive traps, and unseen OOD scenarios (authored independently or held out from real history). Freeze the winning candidate before opening a sealed holdout split, and never retune on an exposed holdout.
- Log every run in `results.tsv` (`iter`, `variant`, `status [BASELINE/KEEP/DISCARD/CONFOUNDED]`, `target_score`, `guard_ood_score`, `cost_latency_delta`, `notes`). For stochastic outputs, run the unchanged Baseline 3 or more times first to measure the noise band (lowest-to-highest spread); count a gain only when it exceeds that band.
- For skills/prompts used across agents, verify behavior across active model providers (Claude, Codex, Gemini) so a win on one model does not regress another.

### Stage 4: Decision-First Data Analysis & Visual Report
Present results so a busy Product Manager can decide in one read:
1. **Headline verdict first:** **Adopt**, **Iterate**, or **Do Not Pursue**, with the exact numbers driving the call.
2. **Comparison table:** Baseline vs. Candidate(s) across primary gain, regression/OOD guard, false-positive rate, and cost/speed/size delta.
3. **Concrete proof:** 2 to 3 before-vs-after examples showing real wins AND any misses or regressions honestly.
4. **Well-chosen visual chart:** Pick charts that fit the data (grouped before/after bars for A/B, annotated line chart for multi-iteration trends with discards, scatter plot for quality-vs-cost/speed trade-offs, heatmap matrix for per-case pass/fail, or side-by-side gallery for visual outputs). Render inline in T3 Code via `html_preview` + `html_render`, or save a self-contained HTML + high-DPI PNG in CLI runtimes.

### Stage 5: Approval Gate & Transactional Promotion
Stop after Stage 4 and ask the user: **Go live**, **Iterate**, or **Discard**.
Only on explicit **Go live** approval:
1. Snapshot live targets again (`pre_apply_<timestamp>/`) and emit an exact restore mechanism (`rollback.sh`, `cp -r before/` command, or `git revert <sha>`).
2. Apply changes cleanly (and sync across providers if promoting a shared skill).
3. Run live post-promotion verification (syntax/health/tests + a fresh-session check) and report the exact rollback path.
