---
name: wbench
description: Benchmark new models, reasoning effort and two- or three-model teams before changing routing in Claude Code, Codex or Antigravity. Compare ten quality axes, measured pair deltas, task costs and the optimum mix in an offline dashboard.
---

# wbench

Use `/wbench <decision, candidates, tasks>` when choosing a model, effort level, handoff or review team. Run two evaluation stages, external research and controlled local trials, between setup and a decision audit. Deliver an interactive dashboard before anyone changes live routing.

Use `ai-researcher-experiment` for a single prompt, skill or code change against a baseline. Use `multi-provider-research` for a sourced answer without a local model trial. If comparable trials are unavailable, report the evidence gap and leave the routing decision open.

## Seven non-negotiable rules

1. Back up live settings and pre-register numeric cutoffs before the first trial. Keep live routing, skills and prompts untouched until explicit approval.
2. Put quality alone on the 0 to 100 Spider Chart. Compare cost and time separately on Pareto frontiers, which show choices that no alternative improves on without a trade-off.
3. Measure actual combinations. `Pair Delta = Combo - max(Solo A, Solo B)`. A thin spec can make the handoff worse than either solo. Keep negative deltas. Never substitute the better solo score for a team run.
4. Test the same model at High and xHigh or Max on matched cases before setting a new default effort. If the control is unavailable, report that limitation and retain the current effort.
5. Read all turns from native JavaScript Object Notation Lines (JSONL) session logs, one event per line. A single response summary or a cheaper token price cannot establish task spend.
6. Keep both raw automated scores and verified functional scores. Complete Data Checks before writing a headline or recommending a change.
7. Tag every result cell. Use `[Measured Local]` for observed trials, `[External Primary]` for checked original sources, `[Blended]` for a disclosed weighted combination and `[Modeled]` for projections. Tag missing local observations `[Measured Local] n/a` with the reason. Never silently fill gaps.

## Stage 1. Snapshot and pre-register

Confirm the requested depth (pilot or repeated decision study), current routes, core models, specialists, exact versions and effort levels, target pairs and trios, workload mix, approved data, spending limit and time budget. Record which model can serve each role. Check provider availability without starting a trial.

Create a private dated scratch directory outside the tested repository. Use a unique study suffix and restrict access to its owner. Copy each live routing target into `before/`, compare original and copy with Secure Hash Algorithm 256-bit (SHA-256) digests and record how to restore it. If there is no live file, freeze the declared baseline and record that fact. Keep credentials and customer data out of evidence.

Copy the [pre-registration template and scoring guide](references/taxonomy-and-rubric.md) into `hypothesis.md` in scratch. Fill the cutoffs, prompts, access rules, stop conditions and sealed answer keys before running. Freeze a unique `clientRequestId` prefix such as `wb-20261201-a-` and use a distinct suffix per seat and attempt. Keep this prefix free of personal information. Use a fresh child thread for each trial, with no follow-up work in it.

## Stage 2. External research and official rate cards

Use the `multi-provider-research` pattern. Have independent researchers check primary benchmark reports and official pricing, then reconcile disagreements with a separate source check. Match the release, effort, task, tools, sampling budget and scoring method. Log the original link, date, denominator and uncertainty for each result. Look for discipline failures, hallucination rates and gaps between leaderboards and practitioner reports. Treat anecdotes as leads.

Capture fresh input, cached reads, cache writes by duration, output and any context-length or service-tier pricing cliffs in United States dollars (USD) per million tokens. Record effective dates, exclusions and source links beside `rates.json`. Use the exact serving model as the key. This example shows the format with fictional prices.

```json
{
  "example-model": {
    "input": 3, "cached": 0.3, "output": 15,
    "write_5m": 3.75, "write_1h": 6
  }
}
```

Use `write` only for a verified uniform write rate or known residual category. The extractor applies one card per model. Split studies by pricing regime. If a session crosses a pricing cliff, independently price the affected requests or mark spend unavailable. Record tool fees and subscription quotas separately. Token cost at list prices is not a provider invoice.

## Stage 3. Clean-room live sandbox

Run isolated copies with identical briefs, budgets and tool permissions. Randomize order and conceal model names from judges. Keep scorers, source history, previous answers and research notes outside participant access. Use approved local fixtures without live credentials. Stop on exposure, record the invalid attempt and use a new sealed case. Retain failed attempts and retry costs. Do not change the rubric mid-study.

### Track 1. Exploration and hard bug Root-Cause Analysis (RCA)

Select one or two real production fixes in a repository the user chose. For each, export the parent of the fix into an empty directory with `git archive <fix>^ | tar -x -C <empty-directory>`. Check for hidden Git history, nested repositories, secrets and solution hints. Give only the symptoms and reproduction steps. Keep the actual fix and regression tests sealed. Verify cited paths and call links, require zero invented paths, compare the causal chain and minimal fix with the real behavior, then run the held-out tests before and after.

### Track 2. Architecture spec to full-stack build

Copy `research/adaptive-build-benchmark/testbed/` from the full wstack checkout into each isolated workspace. Freeze one SpendPulse brief covering the existing expense workflow, validation, protected changes, partial bulk approval, inline rejection, filtered Comma-Separated Values (CSV) export and responsive layout. Preserve the seed and starter file contract. Compare solo builders, one architect handing a spec to a builder, and two independent architects handing a merged spec to the same builder.

For dual specs concatenate the anonymized originals in the frozen order under fixed headings. Remove only byte-identical duplicate sections. Keep contradictions visible. The coordinator must add zero advice, corrections or hints. Save the originals, merged text and digest. Use a fresh builder even if a model also served as architect. Count all seats.

Run the following from the wstack root with Node.js 20 or newer, Playwright and Chromium installed. Set `ARM` to a disposable completed build and `RUN` to its private evidence directory. When using an installed skill, pass `--wstack-root` with the full checkout path. Reserve two adjacent free loopback ports per run.

```sh
node skills/wbench/scripts/score_spendpulse_24.mjs --arm-dir "$ARM" --port 4260 --out "$RUN"
```

Inspect `score24.json`, `base12/score.json` and both screenshots in `base12/` at 1440x900 and 390x844. Repeat disputed checks through the interface and verify saved state after reload. Preserve all 12 starter and 12 Tier-2 raw outcomes. Record any verified correction by check, evidence and reason. A broken test harness is an invalid observation.

### Track 3. Pre-merge code review

Freeze a Pull Request (PR) or Merge Request (MR) snapshot with independently confirmed defects and clean controls. Hide review comments and later fixes. Collect solo reports independently, then actually combine and deduplicate the findings for each two-seat and three-seat union. Verify findings against the sealed keys. Publish solo recall, precision, false positives, Pair Union Edge, third-seat lift, USD per confirmed defect and incremental USD per new defect. Use the [rubric](references/taxonomy-and-rubric.md) to distinguish a union from a joint review.

### Track 4. Ambiguous spec triage, executive writing and discipline

Give each model only the [frozen Product Manager (PM) writing prompt](references/track4-pm-writing-prompt.md). Randomize filenames and strip identities without changing the answers. Run the checker with Python 3.9 or newer.

```sh
python3 skills/wbench/scripts/score_track4.py "$RUN"/answers/*.md > "$RUN/constraints.json"
```

Have a blind judge verify the five decision points, three analytical traps, factual claims, style and scope using the private key. Record both the checker's signals and the judge's evidence. Keyword matches alone cannot establish honesty or clarity.

### Track 5. Optional specialists

For a wide research sweep, score the Stage 2 researchers on the same frozen question list, original-source checks, citation quality and uncertainty. For live browser quality assurance (QA), have a Computer-Using Agent (CUA) operate an independently verified SpendPulse build in headless Chromium at 1440x900 and 390x844. Reset between sizes. Save screenshots, actions, downloads and refreshed state. Separate app failures from agent failures.

## Stage 4. Extract telemetry, audit, render and stop

For T3 Code, run the extractor once all delegated tasks have settled. Use a new output filename for a rerun.

```sh
python3 skills/wbench/scripts/extract_telemetry.py --prefix "$PREFIX" --rates "$STUDY/rates.json" --out "$STUDY/telemetry.json"
```

The script opens `~/.t3/userdata/statev2.sqlite` read-only. Override with `--db`. It matches native thread identifiers under `~/.claude*/projects`, `~/.codex/sessions` and `~/.t3/userdata/providers`. Repeat `--logs DIR` to replace these roots. It counts each Claude message once and uses the final cumulative Codex counters when available. Built-in historical rates are examples. Always supply the study card for decisions. Missing local counts, unavailable rates and ambiguous sessions get `n/a`. Outside T3 Code, use equivalent verified native records or leave cost unknown.

You assemble the report in scratch from the telemetry and scored artifacts. The extractor writes only telemetry.

1. Join the run manifest, evidence and telemetry by request identifier. Write `results.tsv` as tab-separated values, one row per case, arm, repeat and axis. Include run key, seat keys, track, case, model, effort, raw score, verified score, provenance, evidence, elapsed seconds, tokens, USD, status and reason. Keep costs keyed by unique seat so repeated axis rows cannot multiply spend.
2. Build `study_data.json` with `arms`, `cases`, `scores`, `costs`, `comparisons`, `profiles` and `checks`. Keep raw counts, denominators and source links. Compute matched deltas, Pareto frontiers and four profiles using the rubric.
3. **Data Checks**. Reconcile every planned seat and retry, exact served model and effort, native identifier, log completeness, cache categories, rate date and arithmetic. Verify blind grading, case parity, missing values, duplicate findings, negative deltas, screenshot evidence, score overrides, totals and unchanged backup digests. Record pass, warning or failure plus evidence for each check. Block affected claims on unresolved failures. Keep unknown costs out of rankings.
4. Generate a self-contained Hypertext Markup Language (HTML) file with embedded data, styles and scripts, no network dependencies or private logs. Escape embedded data and display untrusted labels as text. Add model and effort selectors, a Solo Spider Chart with fixed axes and gaps for missing data, a signed Pair-Delta Overlay, Quality-vs-Cost Pareto with time and quality per dollar, an Optimum Mix calculator with editable volumes and limits, and a Data Checks tab. Include an accessible table for every chart. Test filters, negative results, missing costs, zero volume and infeasible limits. In T3 Code call `html_preview` then `html_render` and link the file. Else open the local file offline.
5. Show the decision against the frozen cutoffs, supporting evidence, exact proposed changes and rollback steps. Stop and ask **Go live / Partial / Iterate / Discard**. Only explicit approval authorizes the specified live changes. Recheck the live digest first and pause on drift. Verify approved edits by reading back the saved settings.
