# Hill-Climb Lane: Which Eval Tool, When

This file owns tool choice, pick order, and engine overrides for measured changes. `SKILL.md` still owns backup, frozen scorer, noise band, guard cases, verdict, and Stage 5 Go-Live. Round mechanics (split sizes, floors, stall rules) live in each engine's own guide. Never copy them here.

## Tool Map (9 tools)

| # | Tool | One job | Use when | Do not use when |
|---|---|---|---|---|
| 1 | `ai-researcher-experiment` | Front door: backup, frozen scorer, noise band, guard/OOD cases, verdict, Go-Live | Any measured change to a prompt, skill, routing rule, or perf/cost metric | Obvious one-off bug fix, normal feature build, pure web research |
| 2 | `/claude-api build-eval` | AI eval authoring engine: concrete checks, anonymized real inputs, calibrated grader | The lane is open and no trusted eval exists yet | A free deterministic script can score the output |
| 3 | **Synergized Multi-Provider Hill Climb** (fallback: standalone `/claude-api hillclimb` + `cost-hillclimb`, `eval-audit`) | AI climb engine: deterministic scorer, 3-way split (train / blind validation / sealed final holdout), analyzer diagnoses train failures only, blind-to-cases writer drafts general rules, plus Claude's 5 guardrails (concrete checks, anonymized real inputs, noise band, hidden split, quality/cost floor) | Eval headroom is larger than noise and several rounds are justified | Only 1 candidate (run a single A/B in tool 1), or a deterministic code metric |
| 4 | `pstack` Hillclimb playbook | Code perf engine: multi-round deterministic metrics (ms, KB, build time, FPS) in Git | Code prints a repeatable number and no AI judge is needed | An AI model must judge output quality |
| 5 | `claude plugin eval` (+ `init`) | Plugin gate: skill trigger checks and with vs. without skill delta in isolated runs | You edit a plugin skill description or routing pointer | Standalone skills with no `plugin.json`, councils, full feature builds |
| 6 | Workspace `scripts/run_evals.sh` + `evals/` | Fast local routing and guardrail smoke checks across Claude and Codex | You edit workspace rules, routers, triage scripts, or lane pointers | Live agent output, multi-round prompt climbs |
| 7 | Council review tiers (T1/T2/T3) | Merge review of one final code diff | Once per diff at its Tier | As an eval grader, or inside any climb round |
| 8 | `skill-creator` evals | Interactive draft of a brand-new standalone skill | You author a new skill from scratch | Proof that a live build skill improved (use tools 1, 5, 6) |
| 9 | `/eval-builder` (parked) | Replay past bug-introducing PRs through `/code-review` or Approvals classifiers | Only if a repo adopts `/code-review` as a merge gate | Repos that use council review tiers |

Tool 3 note: use standalone `/claude-api hillclimb` only as a single-provider fallback, when cross-provider delegation is unavailable. Never show holdout cases to the analyzer or the writer. Open the sealed holdout once, for the final verdict.

## Pick Order (stop at the first match)

1. Normal bug, feature, or code review? Build or review normally (Tier council for diffs). Do not open the lane.
2. Testing a plugin's skill triggering (`with` vs. `without` plugin)? Open the eval lane with `ai-researcher-experiment` + `claude plugin eval --no-publish --max-cost-usd`.
3. Checking workspace routing rules or lane pointers across providers? Open the eval lane with `ai-researcher-experiment` + `scripts/run_evals.sh`.
4. One candidate, or noise larger than the target gain? Open the eval lane with a single A/B in `ai-researcher-experiment`.
5. Deterministic code metric (ms, KB, FPS)? Open the eval lane with `ai-researcher-experiment` + `pstack` Hillclimb.
6. AI prompt, agent, skill, router, or cost/quality floor? Open the eval lane with `ai-researcher-experiment` + Synergized Multi-Provider Hill Climb (build the eval first with `/claude-api build-eval` if none exists; use standalone `/claude-api hillclimb` only if cross-provider delegation is unavailable).

## Engine Overrides (mandatory; these beat engine defaults)

1. Edit only an isolated copy or worktree. Never edit live files.
2. Treat the spend ceiling as a hard stop, never a soft guide.
3. Keep one log. Never write a second `results.tsv`.
4. Pass `--no-publish` on `claude plugin eval`. Decline to commit private cases or traces to public or shared repos.
5. Never let `pstack` Hillclimb open a PR on its own. Return the diff to the build skill.

## Cross-Provider Note

Synergized Multi-Provider Hill Climb splits the climb into three roles on different models:

- **Analyzer:** the lead or architect model. It reads train failures only and names the failure patterns.
- **Rule Drafter:** a blind-to-cases writer on a second provider. It drafts general rules from the analyzer's patterns and never pastes raw failing cases.
- **Scorer:** a deterministic script. It scores train, blind validation, and the sealed holdout with no AI judge.

`/claude-api build-eval` and `claude plugin eval` run in Claude Code. In Codex or Antigravity, prepare the brief and delegate the run to a native `claudeAgent` child. For deterministic metrics, run `pstack` Hillclimb or the A/B script directly.

A code winner goes back to the build skill and enters its Step 0 as a normal change.
