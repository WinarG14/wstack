---
name: adaptive-build
description: Adaptive 3-tier build and review orchestrator for any repo. Zero-token triage, ponytail, pstack, locked cross-provider councils, and DOM + blind visual UX audits. Use for "/adaptive-build", "/adaptive-build review", "/adaptive-build hillclimb", or "smart build".
---

# Adaptive build and review (any repo)

You are the coordinator. Classify risk with a script, load one phase file at a time, and use one tool per job. Repos with their own project build skill start in that router and load only the reference files it names.

## Phase files (load at the phase, not before)

| When | Load |
|---|---|
| Before you delegate a role or a council seat | `references/dispatch.md` |
| Tier 2 or 3 change to state, an action, a filter, saved data or timing | `references/state-and-proof.md` |
| You plan a slice, meter a diff or prepare a fix brief (coordinator only) | `references/slice-and-trim.md` |
| The change has UI | `references/visual-gate.md`, then `references/blind-visual-heuristic-critic.md` for the critic |
| Review of an existing PR, branch or path | `references/review-lanes.md` |
| You choose a companion skill, or one is missing | `references/tool-map.md` |
| Merge to production or `main` | `references/production-parity.md` |
| Triage reports a game or a real-time simulation | `references/realtime-and-game-verification.md` |

## Roles

`~/.ai-skills/model-roles.json` owns every model, provider, effort, seat, round cap, mode and fallback. Use its role keys: `explore_rca`, `architect_t1_t2`, `architect_t3`, `coder_default`, `coder_fe_and_deliverables`, `review_t1_council`, `review_t2_council`, `review_t3_council`. If that file does not exist, use the portable defaults that `adaptive_triage.py` prints. Do not write a model name in a brief or in this skill.

1. **Delegate on a mismatch.** The model that opened the chat is the coordinator, not the worker for each phase.
2. **Explore and root cause: always the full `explore_rca` set, in parallel.** Never one model alone. Reconcile missed callers, excess work and regression traps before the design. A parent that matches one seat may do its half in place only on a fresh thread (first 1 or 2 turns, no compaction). On a longer thread, spawn all seats fresh.
3. **Design before build.** The architect role writes a read-only spec from the reconciled brief. The spec requires a confirmation or an undo for each destructive action, and zero browser console errors, favicon and asset 404s included.
4. **Build after the locked spec.** `coder_default` builds back-end, scripts and tools. `coder_fe_and_deliverables` builds UI, visual work and work with unclear intent. A full-stack change uses both.
5. **Review in fresh context.** The builder and the coordinator never review their own work.
6. **Outside T3 Code,** or if a provider is not available, keep the same phases (spec, build, fresh review) and report each role that fell back.

Independent parts with different files and state owners can use two builders. See "Parallel builds" in `references/dispatch.md`.

## Step 0: Triage (always first, no model cost)

```bash
python3 <skill_dir>/scripts/adaptive_triage.py --repo <repo> \
  --kind <feature|bug|hotfix|refactor|review> --summary "<goal>" \
  [--no-git-diff] [--base <ref>] [--files <a,b>] [--failed-attempts <n>] [--mode maximum] [--json]
```

`<skill_dir>` is the folder of this file. On Windows use `py -3`. Before code exists, add `--no-git-diff`. Run it again on the real diff before review. Announce in two lines: tier, stack, tools, and what you skip. If the output has a `Not installed:` or `Skill note:` line, use the column "If a skill is not installed" in `references/tool-map.md`. Never skip a required step silently.

`--mode maximum` applies when the user asks for maximum quality.

## Tier routes

Triage applies the triggers. This table owns the route.

| Tier | Design and build | Review and verify |
|---|---|---|
| **1** starts at once | Explore, short spec, then the smallest complete diff with `ponytail` and 1 behavior test for real logic. | UI: visual Layers 1 and 2 first. Then `ponytail-review`, then `review_t1_council`. Skip architect sketches, statechart, interrogate and extra seats. |
| **2** starts with a one-line notice | Unclear brief: `/pstack:reframe` and `/pstack:sharpen`. Bug: root cause on the real artifact. Feature: `/pstack:how` for callers and the data owner, plus one real payload and one real DOM capture. Then a 5-bullet Design Lock: data owner, failure states, reuse, state table, affected surfaces. Wait for the user's OK. If the user already gave autonomy, pause only for an irreversible step or a product choice. Build in small commits that you can verify. | UI: Layers 1 and 2 before the council, and give their findings to each seat. Then `ponytail-review`, `/pstack:blast-radius` for risky shared or back-end code, and `review_t2_council`. |
| **3** ask the user first | Tier 2, plus `architect_t3` sketches merged into one lean spec with one state owner. For a large unattended migration, plan with `/pstack:figure-it-out`. | Tier 2, plus the Layer 3 UX pass, a runnable `/pstack:interrogate` for back-end, security or algorithms, and `review_t3_council`. |

A Micro-Edit (1 to 2 files, pure copy or style with no logic change) stays in one session: run tests, lint and Layer 1 if UI changed. Announce it.

**Escalate at once** if a Tier 1 change reaches a shared file, an API or schema, or async timing.

**Circuit breaker.** If 2 fixes fail in the same area or cause new bugs there, stop. Write the hidden assumption, test it directly, then go to Tier 3 or to the user.

## Completeness before size

Freeze a Slice Contract after the Design Lock. The builder and the fixer receive only that contract, the state table and the spec. If the root fix does not fit, they return `SPLIT_NEEDED`. They never see a size target. The rules are in `references/slice-and-trim.md`.

## Verification and stop rules

1. **Edit loop (under 2 minutes):** run only the checks for the module that you changed.
2. **Before the PR:** run the touched-module checks and one fast smoke pass.
   - Before a PR or merge, if `<base>..HEAD` includes merges, run `python3 <skill_dir>/scripts/git_merge_loss_check.py --repo <repo> [--base <ref>]`. Fix every `STOP`. Record `kept`, `restored` or `intended` for each advisory `READ`.
   - Keep pre-push local checks separate from post-deploy preview or staging checks. Verify the served build or commit after every reload before recording live proof. See `references/production-parity.md`.
3. **Stack top, once:** run the full end-to-end suite, multi-client checks and benchmarks. Do not repeat a slow suite on each commit.
4. **Council rounds.** Round 1 uses the full tier council. Fix P0 (crash, data loss, broken core control) and P1 (broken core requirement). Put P2 and P3 in a backlog note. The coordinator verifies a small clean fix. Run another round only after a structural redesign or for a disputed P0 or P1, up to the registry cap.
5. **Flaky check:** stop after 2 runs. Fix the cause once, or quarantine it as a known legacy check.
6. **Test weight:** if a PR adds more than 3 times as many end-to-end test lines as product lines, move the logic to unit tests. A test-only PR is exempt.
7. **PR stack:** at most 2 dependent PRs. Merge the lower one first, or branch both from one base and join once.
8. **No full-code bakeoff** (`/pstack:arena`) unless the user asks.

## Hill-climb lane (opt-in, before Step 0)

`/adaptive-build hillclimb <target>` always opens this lane for a prompt, a skill, a routing rule or a measurable code metric. Read `ai-researcher-experiment/references/hillclimb-lane.md` and skip Step 0 onward. A code winner then enters Step 0.

Offer the lane in one line only when the target is prompt, skill or routing text and the user wants a measured number. Never open or offer it for a normal feature, bug, hotfix, review or micro-edit, and never because a product word such as `eval`, `agent` or `cost` appears.

## Report (each run)

1. **Route:** tier, reason, tools used, tools skipped, fallbacks.
2. **Defects:** logic, state and API; visual; UX hygiene. Give proof for each one (test output, `audit-report.json`, screenshot path).
3. **Recommendations (Bucket B):** 3 to 5 optional improvements, ranked. Do not build them.
4. **Verification and cost:** checks passed, wall time, and cost if the harness shows it. Never guess a cost. Flag each command over 90 seconds and each retry loop over 2 runs.

Benchmark data for these rules: https://github.com/WinarG14/wstack/tree/main/research/adaptive-build-benchmark
