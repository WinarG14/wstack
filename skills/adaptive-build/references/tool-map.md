# Tool map (one job per tool)

Never use two tools for the same job. If a skill is on disk but your skill tool refuses it (for example `disable-model-invocation: true`), read its `SKILL.md` and follow it with your own tools. Use the last column only when no `SKILL.md` exists. Name each fallback in the report.

| Tool | Use it for | Skip it when | If a skill is not installed |
|---|---|---|---|
| `ponytail` | Smallest complete diff, on each build | never | Reuse helpers. Add no new abstraction, option or dependency. |
| `ponytail-review` | Trim before a council | one-line typo | Read the full diff and each caller. List real bugs and lines to delete. |
| `sol-loop` | One reviewer in a loop, on request | a council runs | One fresh reviewer from another family, 2 rounds. |
| Tier council | Fresh review of one final diff, once | evaluation or climb rounds | One fresh reviewer. Say that a council was not available. |
| `/pstack:how`, `/pstack:why` | Callers and data owner; reason for odd old code | isolated Tier 1 edit | `git grep` each caller; `git log -L` on the odd lines. |
| `/pstack:reframe`, `/pstack:sharpen` | An unclear goal | a clear ticket | Write 3 to 5 pass or fail criteria. |
| `/pstack:architect` | 2 competing sketches, one state owner | settled design | Sketch 2 designs. Pick the one with fewer boundaries. |
| `/pstack:statechart` | Model check. See `references/state-and-proof.md` | static UI, simple CRUD | A state table with each event pair in both orders. |
| `/pstack:blast-radius` | Prove the one safety fact by running code | leaf UI | Name the fact. Prove it with a test or a script. |
| `/pstack:interrogate` | Reviews where only executed repros count | cosmetic change | Ask for repros only. Drop the rest. |
| `/pstack:figure-it-out` | A large or unattended migration | one normal PR | A phased plan with a check after each phase. |
| `/pstack:benchmark-checklist` | Any speed, cost or score claim | no measurement | Same machine, several runs, report the limiter and errors. |
| `/pstack:create-verification-skill` | Build a reusable repo check driven by user actions | one-off check or existing coverage | Script a real user flow with fixtures, expected results and cleanup. |
| `/pstack:maintain-verification-skill` | Refresh selectors and routes after a UI revamp or major refactor | unchanged flows | Read changed routes and components in parallel, update the checks and run one live pass. |
| `/pstack:correct` | The second case of the same mistake | a first case | Add a test, type, lint rule or CI check that fails on it. |
| `/pstack:arena` | Full-code bakeoff, only on request | by default | Use architect sketches. |
| `ai-researcher-experiment` | Measured A/B on prompt or skill text | normal work | none |
| `ui-reviewer`, `design-taste-frontend` | Extra visual review for apps; for marketing pages | no UI | `references/blind-visual-heuristic-critic.md` |

The scripts here need `python3`, `git`, and for Layer 1 `node` with Playwright and Chromium or Chrome.
