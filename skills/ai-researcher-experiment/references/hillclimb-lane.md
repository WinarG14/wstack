# Hill-Climb Lane: Which Eval Tool, When

Use this guide to choose a tool. `SKILL.md` owns backups, the frozen scorer, noise band, guard cases, verdict and Stage 5 Go-Live. Each engine defines split sizes, floors and stall rules.

## Tool Map (9 tools)

| # | Tool | One job | Use when | Do not use when |
|---|---|---|---|---|
| 1 | `ai-researcher-experiment` | Run a controlled evaluation with guard and out-of-distribution cases | Measuring prompt, skill, routing, speed or cost changes | Routine fixes, features or web research |
| 2 | `/claude-api build-eval` | Write concrete checks with anonymized real inputs and a calibrated grader | No trusted eval exists | A free script can score the result |
| 3 | **Synergized Multi-Provider Hill Climb** | Improve quality or cost over multiple rounds | Potential gain exceeds noise | One candidate (use tool 1) or a deterministic code metric |
| 4 | `pstack` Hillclimb playbook | Optimize repeatable Git-based measurements | Code reports time, size or frame rate | Quality needs an AI judge |
| 5 | `claude plugin eval` (+ `init`) | Compare isolated triggers with and without a plugin | Plugin description or routing edits | No `plugin.json`, councils or full builds |
| 6 | Repo eval suite (if present) or project tests | Check Claude and Codex routing and guardrails locally | Rule, router, triage or lane edits | Live runs or multi-round climbs |
| 7 | Tier council | Review one final diff at its tier | Once per diff | Grading or climb rounds |
| 8 | `skill-creator` evals | Draft a new standalone skill interactively | Starting from scratch | Measuring a live skill (use 1, 5, 6) |
| 9 | `/eval-builder` (parked) | Replay past bug-introducing PRs against review or approval classifiers | Repo gates merges with `/code-review` | Tier councils |

Tool 3 uses concrete checks, anonymized real inputs, a noise band, a hidden split and a quality/cost floor. Only if cross-provider delegation is unavailable, use standalone `/claude-api hillclimb` with `cost-hillclimb` and `eval-audit`. Open the sealed holdout once for the verdict. Neither analyzer nor writer may see it.

## Pick Order (stop at the first match)

1. For routine fixes, features and reviews, skip evaluation. Use the tier council for diffs.
2. For plugin triggers, use tool 1 with `claude plugin eval --no-publish --max-cost-usd`.
3. For cross-provider routing or lane checks, use tool 1 with the repo eval suite if present. Otherwise run the project tests.
4. For one candidate or gains below noise, run one A/B test with tool 1.
5. For deterministic code metrics, use tools 1 and 4.
6. For prompts, agents, skills, routers or cost/quality floors, use tools 1 and 3. First use tool 2 if no eval exists.

## Engine Overrides (mandatory over engine defaults)

1. Edit only an isolated copy or worktree. Never edit live files.
2. Stop at the spend ceiling.
3. Keep one log. Never write a second `results.tsv`.
4. Pass `--no-publish` on `claude plugin eval`. Decline to commit private cases or traces to public or shared repos.
5. Never let `pstack` Hillclimb open a PR on its own. Return the diff to the build skill.

## Cross-Provider Note

Tool 3 separates these roles across providers.

- **Analyzer:** The lead or architect names patterns from training failures only.
- **Rule Drafter:** A second provider writes general rules from those patterns without seeing raw cases.
- **Scorer:** A deterministic script scores training, blind validation and sealed holdout sets without an AI judge.

`/claude-api build-eval` and `claude plugin eval` run in Claude Code. In Codex or Antigravity, prepare the brief and delegate the run to a native `claudeAgent` child. For deterministic metrics, run `pstack` Hillclimb or the A/B script directly.

A code winner goes back to the build skill and enters its Step 0 as a normal change.
