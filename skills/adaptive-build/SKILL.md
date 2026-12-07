---
name: adaptive-build
description: Adaptive 3-tier build and review orchestrator for any repo. Zero-token triage, ponytail, pstack, locked cross-provider councils, and DOM + blind visual UX audits. Use for "/adaptive-build", "/adaptive-build review", or "smart build".
---

# Adaptive Build & Review (Project-Agnostic 3-Tier Orchestrator)

One skill for both **Development** and **Review** on any codebase across **Claude Code**, **Codex**, and **Antigravity (T3 Code)**. It replaces guesswork and redundant tool stacking with:

1. **Zero-token Change Impact Analysis (`scripts/adaptive_triage.py`)** to classify risk into Tier 1, 2, or 3 before spending tokens.
2. **One role per tool (zero stacking)** across `ponytail`, selective `pstack` skills, `sol-loop`, 2-Model Fast Council (**locked to GPT-6.2-Sol High + Gemini 4 Neon High**), and 3-Model Council, with hard round caps.
3. **Autonomous Visual & Common-Sense UX Inspection** (`scripts/browser_audit.mjs` + `scripts/ui_geometry_audit.js` + blind heuristic critic) so UI layout bugs and unspoken usability flaws are caught before pushing, without the human eyeballing every screen manually.

### Why This Exact Setup Works (Benchmark Summary)

![/adaptive-build benchmark summary](https://raw.githubusercontent.com/WinarG14/wstack/main/research/adaptive-build-benchmark/benchmark-summary.png)

- **Catches real UI bugs static reviews miss:** In our SpendPulse benchmark, 6 static reviews by 3 flagship models missed 7 buttons pushed off screen on mobile and raw database IDs. The free 4-second Layer 1 DOM check plus ~USD 0.05 blind visual critic caught all of them (**12 of 12** fixed vs 10 of 12 for no skill and the 3-model council).
- **`GPT-6.2-Sol (High) + Gemini 4 Neon (High)` wins Tier 2 regardless of implementor:** Across a paired 2x2 test (both Neon-authored and Sol-authored feature builds), `Sol + Neon` caught **96.3%** and **96.2%** of real bugs at **USD 1.06 to USD 1.14** per council with **0 regressions**. Swapping in Claude Opus 5.5 cost roughly 2x more and, when replacing Sol, dropped recall to **73.1%** and introduced a form regression.
- **Specialist Role Routing lifts first-pass build quality from 67% to 96%-100% regardless of starting model (4 Dec 2026 16-run dual-track sandbox):**
  - **Architect before Opus Build:** Running **Claude Opus 5.5 (High)** solo without a spec scored **16/24** blind live checks (`9/12` raw SpendPulse, `$2.98`, `10.5 min`). Adding a 2.6-min **Gemini 4 Neon (High)** read-only architect spec jumped Opus to **23/24** (`95.8%`, `12/12` raw) while cutting Opus build cost **27%** (`$2.18`) and time **20%** (`8.4 min`). On Tier 3, merging parallel **Neon (High) + Claude Fable 5.2 (High)** hit **24/24** (`0 P0`) with 27% leaner code than Fable alone.
  - **Dual-Explorer Union (`GPT-6.2-Sol High + Gemini 4 Neon High`, upgraded 7 Dec 2026):** On a git-stripped real production frontend snapshot, **Sol (High)** hit **22/24** core recall (`164` verified paths) and **19.5/20** bug Root Cause Analysis (RCA), while **Neon (High)** hit `19/24` explore and `19.0/20` RCA, and **Sol + Neon together hit 23/24 explore and 20/20 RCA**. On real MR review troubleshooting (7 Dec 2026), running Neon in parallel with Sol caught 3 over-engineering / regression traps plus 5 missed edge cases before commit. **Mandatory rule:** NEVER run Sol alone (or Neon alone) on Explore, Troubleshooting/RCA, or Pre-Merge Review; always pair **Sol (High) + Neon (High)** in parallel so each complements and checks the other.
  - **3-for-3 Pre-Merge Review:** Blind **GPT-6.2-Sol (High) + Gemini 4 Neon (High)** Fast Council caught 5 to 6 real client race P1s on both Neon->Opus and Fable->Opus builds, confirming `Sol + Neon` across Neon, Sol, and Opus builders. For Tier 3 when Opus builds, swap the 3rd seat to **Claude Fable 5.2 (High)** on native `claudeAgent` so no model reviews its own code. Full Nov 28 2x2 data: [`author-swap-results.md`](https://github.com/WinarG14/wstack/blob/main/research/adaptive-build-benchmark/author-swap-results.md).

---

## Model-Agnostic 5-Role Specialist Orchestrator (T3 Code, Any Default Model)

**Your active thread model is the Orchestrator (Coordinator), NOT automatically the worker for every phase.** When running in T3 Code, regardless of which default model you selected to start the chat (**Claude Opus 5.5**, **Gemini 4 Neon**, **GPT-6.2-Sol**, or **Claude Fable 5.2**), call `orchestrator_capabilities` once at run start and route each phase to its measured specialist at clean phase boundaries (zero mid-session prompt-cache invalidation):

| Role | Tier 1 & Tier 2 Default | Tier 3 / Complex Escalation | Exact T3 Code Target (`canRunChildTask: true`) |
|---|---|---|---|
| **1. Explore & Codebase Research** | **Parallel GPT-6.2-Sol (High) + Gemini 4 Neon (High)** (`role: "research"`, read-only, `23/24` union; NEVER run Sol or Neon alone). Coordinator reconciles missed files/callers, trims over-engineering, and catches regression traps before Design Lock. Never use Hydrogen for in-repo code search. (External web research: `multi-provider-research`.) | Same (**Sol High + Neon High** in parallel across all impacted surfaces) | `codex` / `<catalog gpt-6.2-sol>` (`reasoningEffort: "high"`) **+** `antigravity` / `gemini-4-neon` (`thought_level: "high"`) |
| **2. Architecture & Planning (Design Lock)** | **Gemini 4 Neon (High)** (`role: "design"`, read-only spec, zero code, built from reconciled Sol + Neon explore brief) | Parallel **Gemini 4 Neon (High)** + **Claude Fable 5.2 (High)** -> Coordinator merges into 1 lean Design Lock spec | `antigravity` / `gemini-4-neon` / `{ thought_level: "high" }`; Tier 3 adds `claudeAgent` / `claude-fable-5-2` / `{ effort: "high" }` |
| **3. Building (Implementation)** | **Claude Opus 5.5 (High)** (`role: "implementation"`) strictly AFTER locked spec | Same (**Claude Opus 5.5 High** on native `claudeAgent`; never Opus on `antigravity`) | `claudeAgent` / `claude-opus-5-5` / `{ effort: "high" }` |
| **4. Pre-Merge Review** | **Tier 1 & Tier 2:** Locked **2-Model Fast Council** (fresh **Sol High** + fresh **Neon High**, max 2 rds; never Sol alone) + Layer 1/2 visual audit | **3-Model Council** (fresh **Sol High** + fresh **Neon High** + fresh **Claude Fable 5.2 High** when Opus built; use Opus 5.5 High if a non-Claude fallback built; max 3 rds) | Always fresh-context `delegate_task` (`role: "review"`, zero builder history) |
| **5. Bug Finding & Troubleshooting** | **Parallel GPT-6.2-Sol (High) + Gemini 4 Neon (High)** (`role: "research"`, read-only, `20/20` union; NEVER run Sol alone). Reconcile root cause, trim overkill, and check regression traps -> hand verified RCA spec to **Opus 5.5 (High)** to implement | Same (**Sol High + Neon High** parallel union, adding **Fable 5.2 High** architect sketch only on 2+ failed attempts or structural redesign) | `codex` / `<catalog gpt-6.2-sol>` (`high`) **+** `antigravity` / `gemini-4-neon` (`high`) |

### Invariant Routing Rules (So Selected Default Model Never Breaks Quality)
1. **Different model -> MUST delegate (and NEVER explore/RCA solo):** If you opened the chat in **Opus 5.5** or **Fable 5.2**, spawn **both Sol (High) AND Neon (High)** in parallel for Explore/RCA, and delegate Architect to Neon (or Neon+Fable) first. If you opened in **Sol** or **Neon**, delegate Building to native `claudeAgent` **Opus 5.5 (High)** with the locked spec path (and if you opened in **Sol**, delegate Architect to Neon first).
2. **Matching model on non-review stages -> may run in-place ONLY with its required partner and after upstream boundaries pass:** An **Opus 5.5** parent may build directly once the reconciled Neon (or Neon+Fable) Design Lock is written; a **Neon** parent may run the Neon half of Explore/RCA in-place ONLY while spawning **Sol (High)** in parallel (and may author the Tier 1/2 Design Lock after reconciling both); a **Sol** parent may run the Sol half of Explore/RCA in-place ONLY while spawning **Neon (High)** in parallel.
3. **Review seats -> ALWAYS fresh context:** Never self-review in the coordinator or builder thread, even if your starting model is Sol, Neon, or Fable.
4. **Micro-Edit Bypass (`<= 2` files, pure copy / typo / 1-line CSS tweak, zero logic or contract change):** May execute directly in one session without multi-model handoffs (announce `"Micro-Edit Bypass"`), while still running tests/lint and Layer 1 DOM audit if UI changed. Every other Tier 1, Tier 2, and Tier 3 coding task in T3 Code uses the specialist pipeline above.
5. **Graceful Non-T3 Fallback:** Outside T3 Code (or if a target provider is unavailable in `orchestrator_capabilities`), keep the exact same clean phase boundaries (Spec -> Build -> Fresh Review) on the available model(s) and report which specialist roles fell back.

---

## Step 0: Deterministic Triage (ALWAYS FIRST, USD 0, <2s)

Run the bundled repo-agnostic classifier before coding (with `--no-git-diff --summary "<goal>"`) and again on the real diff before review:

`<skill_dir>` below is the folder that holds this `SKILL.md`:
- **Claude Code:** `~/.claude/skills/adaptive-build` (or `~/.claude/plugins/cache/.../adaptive-build`)
- **Codex:** `~/.codex/skills/adaptive-build`
- **Antigravity:** `~/.gemini/config/skills/adaptive-build` (or `$GEMINI_HOME/config/skills/adaptive-build`)
- **Windows:** use `py -3` in place of `python3` (the Windows `python` command is often only the Store placeholder).

```bash
python3 <skill_dir>/scripts/adaptive_triage.py \
  --repo <repo_path> --kind <feature|bug|hotfix|refactor|review> --summary "<goal>" \
  [--no-git-diff] [--base <ref>] [--files <path1,path2>] [--failed-attempts <n>] [--json]
```

Under `RUN:`, the output adds a `Not installed:` line when a skill this file calls is missing, and a `Skill note:` line when a skill exists on disk with `disable-model-invocation: true`. Never skip a required step silently.

### Loading Companion Skills (All Harnesses)
- Load each companion skill from your harness's catalog (Claude Code: `Skill` tool; Codex: `$<name>`; Antigravity: read `<name>/SKILL.md`).
- **If a skill exists on disk but cannot be invoked through your skill tool** (notably `pstack:*` skills in Claude Code, which set `disable-model-invocation: true`, or Antigravity where there is no `/pstack:` slash dispatcher): **Read its `SKILL.md` directly and follow its procedure** using your harness's native tools (map Cursor `Task` / `AskQuestion` / `TodoWrite` to your harness equivalents, and cap `interrogate` to your selected council route).
- Only use the **If a skill is not installed** fallback table when no `SKILL.md` exists on disk.

Announce in 2 lines: detected **Tier (1/2/3)**, **Stack (FE / BE / Full-Stack / CLI / Game)**, exact tools you will run, and what you are skipping to save tokens.

### The 3 Risk Tiers (Build Mode)

| Tier | Auto-Trigger | Upfront & Build (Role-Routed in T3 Code) | Review & Verification (Zero Stacking) |
|---|---|---|---|
| **Tier 1: LEAN** (~USD 3-7, 5-10 min, auto-start) | 1-4 non-test files, 1 module/directory, low caller fan-out, no API/DB/auth/schema boundary, no async/concurrency primitives, not a hotfix. *(Micro-Edit Bypass: `<=2` files pure copy/CSS tweak with zero logic stays in 1 session.)* | **Explore:** parallel **Sol (High) + Neon (High)** read-only check (never Sol alone; reconcile missed edge cases & trim overkill). **Plan:** short **Neon (High)** spec (~2 min). **Build:** **Opus 5.5 (High)** (`claudeAgent`) following the spec with `ponytail` (full): smallest complete diff, reuse existing helpers/components, 1 focused behavior test for non-trivial logic. | If UI files changed: run **Layer 1 (zero-cost DOM Oracle)** + quick **Layer 2 (~USD 0.04-0.20 Blind Visual & Heuristic Critic)** first. Then `ponytail-review` + fresh **2-Model Fast Council** (**Sol High + Neon High**, max 2 rounds, stop on nits). **Skip:** `/pstack:architect`, `/pstack:statechart`, `/pstack:interrogate`, 3rd council seat. |
| **Tier 2: TARGETED RIGOR** (~USD 5-11, 10-18 min, auto-start with 1-line heads-up) | **ANY 1:** shared module (a `shared/`, `common/`, `utils/`, `lib/`, `core/`-style path, or code used from >=2 other modules), API/schema/DB/auth/config boundary, 5-14 files, bug fix or production hotfix, async/timers/streaming/concurrency, or multi-screen interactive UI. | **Fuzzy brief?** Run `/pstack:reframe` + `/pstack:sharpen` first. **Bug/hotfix?** Parallel **Sol (High) + Neon (High)** RCA & fix cross-check on the real artifact (never Sol alone; trim overkill & catch regression traps). **Feature:** parallel **Sol (High) + Neon (High)** `/pstack:how` (real callers & data owner across all surfaces; `/pstack:why` if legacy code looks odd) + Layer 0 real payload/DOM capture + **Neon (High)** Design Lock -> **5-bullet Design Lock** (proceed immediately under autonomous grants; pause only on irreversible/product forks). **Build:** **Opus 5.5 (High)** (`claudeAgent`) strictly following the locked spec with `ponytail` discipline in verifiable commits. | If UI changed: run **Layer 1 (zero-cost DOM Oracle)** + **Layer 2 (~USD 0.04-0.20 Blind Visual & Heuristic Critic)** BEFORE the Fast Council, and pass their findings to both council seats to cross-check against code -> auto-fix verified Bucket A hygiene + list Bucket B recommendations. Run `ponytail-review` lean trim -> **Round-1 2-Model Fast Council locked to fresh-context GPT-6.2-Sol (High) + fresh-context Gemini 4 Neon (High)** (fix P0/P1; coordinator verifies clean fixes directly; run Round 2 council ONLY on structural redesign or disputed P0/P1, max 2 rounds; hold 3rd **Fable 5.2 High** seat for Tier 3 or disputed blockers) -> if risky BE/shared logic, `/pstack:blast-radius` (prove the one safety fact by running code). |
| **Tier 3: FULL RIGOR** (~USD 12-25+, 20-40 min, ask human first unless autonomous) | **ANY 1:** >=4 modules or >=15 files, complex state machine/multi-tab races, 3+ combined risk dimensions, security/auth/money/migration critical path, or **2+ failed fix attempts**. | Tier 2 + parallel **Neon (High) + Fable 5.2 (High)** `/pstack:architect` merged into 1 lean Design Lock (single state owner, clean boundaries) + `/pstack:statechart` (ONLY for async/protocol/state-machine logic). For multi-part unattended migrations, design the run with `/pstack:figure-it-out`. **Build:** **Opus 5.5 (High)** (`claudeAgent`) following the merged spec. | If UI changed: run Layer 1 + Layer 2 before council, plus **Layer 3 Chartered Exploratory UX Pass** (SBTM). Run Tier 2 trim + `/pstack:blast-radius` (+ runnable `/pstack:interrogate` proof for BE/security/algorithms) + full **3-Model Council** (fresh-context GPT-6.2-Sol High on `codex` + fresh-context Gemini 4 Neon High on `antigravity` + fresh-context **Claude Fable 5.2 High** on native `claudeAgent` when Opus built [or Opus 5.5 High if a non-Claude fallback built], never Claude on Antigravity; fix P0/P1, verify clean fixes directly, re-invoke council only for structural redesign or unresolved P0/P1, **HARD CAP 3 rounds**). |

**Auto-escalation tripwires:**
- Tier 1 touches a shared file (shared-style path, or used from >=2 other modules), API/schema boundary, or async timing -> escalate to Tier 2 immediately and state why in 1 line.
- **Circuit breaker (Attack the Premise):** 2 fix attempts fail the same check or introduce new bugs in the same area -> **STOP patching**, write down the hidden assumption, test it directly, and escalate to Tier 3 / human.

### Verification Speed, Stacking & Review Stop Rules (All Tiers)

High rigor should not turn into hours of redundant browser runs or review loops:

1. **3-Tier Verification Gate (do not repeat slow suites):**
   - *Edit / Fix Loop (< 1 to 2 min):* Run only the fast check(s) for the module you changed.
   - *Pre-PR Gate:* Run touched module checks plus one fast smoke pass.
   - *Final Stack / `main` Gate (once):* Run the full end-to-end (E2E) suite, multi-client checks, and performance benchmarks **once** at stack top before merge. Never re-run a slow full suite on every intermediate commit or lower stack layer.
2. **Round-1 Full Council + P0/P1 Short-Circuit:**
   - Run **Round 1** as the full tier-matched council. Block and fix **P0** (crash, data loss, desync, broken core control) and **P1** (broken core requirement/rule). Park **P2/P3** polish items in a short backlog note instead of starting another build-test-review loop.
   - After Round 1 fixes, the coordinator verifies clean/small diffs directly. Trigger a **Round 2+** full council only when Round 1 forced a structural redesign or left a disputed P0/P1 blocker.
3. **Shallow PR Stacks (Max Depth 2):**
   - Avoid stacking more than 2 dependent pull requests (PRs). Merge clean lower PRs into `main` first, or keep independent features branched off one stable base and integrate them **once** at the end.
4. **Flake Circuit Breaker (Max 2 Runs) & Test-to-Code Hygiene:**
   - If a slow check fails non-deterministically or is already a known base flake, stop after **2 runs**. Never loop 6+ times trying to prove flakiness; either fix determinism once or quarantine the check as non-blocking legacy.
   - If a feature PR adds more than **3x** as many E2E test lines as product code (excluding test-only PRs), pause and check whether the logic belongs in a fast unit test layer instead of a browser script.
5. **Real-Time / Game / Simulation Stacks:** When `adaptive_triage.py` flags `Game / Real-Time Simulation` (or on any 3D/canvas/game-loop repo), load `references/realtime-and-game-verification.md` before building or running checks.
6. **Prod-Build Parity & Full-Branch Scaffolding Graduation (Before Any Production / `main` Merge):**
   - **Never prove Production readiness only in `dev`/`test` mode:** Verify both Production states: (a) Production build + runtime feature flag **ON** (no compile-time `DEV`/`test` flag silently disabling a pilot feature in prod), and (b) Production build + feature flag **OFF / error / 404** (fails closed with zero UI leak, zero unconditional hook fetches before early returns, zero auth-redirecting optional calls, and backward-compatible deep links).
   - **Audit the full branch (`base..HEAD`), not only the last commit:** Scan the entire branch diff for temporary bridges (compile-time feature gates, mock/stub fallbacks, client-storage surrogates for server-owned entities, hardcoded lists, `"until BE"` comments) and remove every bridge the live backend now satisfies. Do NOT flag pure client UI preferences (e.g., sidebar width, theme) or dev-only diagnostic loggers.
7. **First-Principles Behavioral Invariants & Counterexample Probe (Tier 2/3 Stateful, Action, or Filter Changes Only; skip on Tier 1 leaf edits and Micro-Edit Bypass):**
   Reuse these 6 checks in both the **Design Lock** and every **Fresh Council Review brief** (including Review Mode). For every changed user action, ask: *What did the user see and choose? What will the system validate, send, execute, and persist? What happens if timing or context changes before it finishes?*
   - **Intent-to-Execution Fidelity & Backend Capability Parity:** Displayed UI/form state equals submitted payload (including explicit cleared/empty values `value -> none`); composite option/cache keys (`(entity, mode/runtime/env)`) match server rules; action/destructive controls appear only when the server actually supports them; valid legacy records survive new defaults.
   - **Async Order & Failure-After-Ack Recovery:** Late responses never overwrite newer user intent; in-flight saves preserve concurrent edits and dirty-draft base versions; errors/timeouts settle pending flags; throttled refreshes retry on trailing edge; module caches revalidate on mutation/focus; failures *after* server acknowledgement (`accepted`/`started` before output) preserve user work and keep unrelated features usable.
   - **Context-Boundary Isolation & Round-Trips:** Trace `Mode A -> Mode B -> Mode A`, `Attach -> Override -> Switch -> Clear`, multi-instance/hidden-tab isolation, cross-group rollups, and stable identity keys (never array index or filename).
   - **Side-Effect Scope, Destructive Truth & Lossless Transforms:** Actions affect only intended records; confirmations disclose cleared fields and cascade side effects; dedup/suppress/strip filters cannot hide non-duplicate content or render a valid item blank; untrusted external URIs are validated; hot loops avoid per-item `O(N)` deep clones or sequential pagination.
   - **Interaction Continuity & Single Rule Owner:** Keyboard focus survives toggle, stepping, and final-item unmount; disabled controls never sit inside enabled focusable wrappers; avoid overriding design-system primitives or misusing semantic token roles; reuse existing codebase owners (without merging callers that hold intentionally distinct policies) and respect generated-code boundaries.
   - **Executable Counterexample Proof (Not Prose Alone):** Before human review, add or run 1 focused executable unit/hook test (~15 to 30 lines, not a slow E2E script) for the single nastiest adverse sequence (e.g., saving while typing, late response, context round-trip, closing the final card, or failure after ack) through a real reachable entry point, comparing against `base` on regression-sensitive paths, and explicitly mark any unrun path as unverified.

---

## Specialist Role & Council Dispatch (T3 Code: All 3 Harnesses)

Do **not** blindly invoke an external `/council` skill on Tier 2 or let your active starting model skip specialist routing. Dispatch role workers and council seats directly through T3 Code's `delegate_task` so model selection, effort, and fresh context are guaranteed:

1. **Discover exact catalog IDs once:** Call `orchestrator_capabilities` (with `search` if truncated). Pick only instances with `canRunChildTask: true` (skip disabled or unauthenticated sibling instances) and read the exact model IDs (for example, `codex` exposes prefixed IDs like `llm-gateway--gpt-6.2-sol`, not bare `"gpt-6.2-sol"`).
2. **Exact Specialist Targets (High Effort Required):**
   - **Explore / Bug RCA (`role: "research"`, ALWAYS parallel pair):** `target: { providerInstanceId: "codex", model: "<catalog gpt-6.2-sol id>", options: { reasoningEffort: "high" } }` **AND** `target: { providerInstanceId: "antigravity", model: "gemini-4-neon", options: { thought_level: "high" } }` in parallel (never Sol alone or Neon alone).
   - **Architect / Design Lock (`role: "design"`, read-only):** `target: { providerInstanceId: "antigravity", model: "gemini-4-neon", options: { thought_level: "high" } }`; Tier 3 adds parallel `target: { providerInstanceId: "claudeAgent", model: "claude-fable-5-2", options: { effort: "high" } }`.
   - **Builder (`role: "implementation"`):** `target: { providerInstanceId: "claudeAgent", model: "claude-opus-5-5", options: { effort: "high" } }` (pass the locked spec path; never run Claude Opus through `antigravity`).
   - **Pre-Merge Review seats (`role: "review"`, MUST ALWAYS be fresh-context children with zero builder history):**
     - **Sol seat (Tier 1, 2 & 3):** `codex` / `<catalog gpt-6.2-sol id>` / `{ reasoningEffort: "high" }`
     - **Neon seat (Tier 1, 2 & 3):** `antigravity` / `gemini-4-neon` / `{ thought_level: "high" }`
     - **3rd seat (Tier 3 or disputed Tier 2 blocker ONLY):** `claudeAgent` / `claude-fable-5-2` / `{ effort: "high" }` when Opus built (or `claude-opus-5-5` / `{ effort: "high" }` when a non-Claude fallback built). If `claudeAgent` is unavailable, report a blocker; **never** route Claude through `antigravity`.
3. **How each harness accesses `delegate_task`:**
   - **Codex (`codex`):** Call T3 MCP `orchestrator_capabilities` and `delegate_task` directly (`mcp__t3_code_direct.delegate_task` or `mcp__t3_code__*`).
   - **Claude Code (`claudeAgent`):** Both tools are deferred. Load them first with `ToolSearch` (`select:mcp__t3-code__delegate_task,mcp__t3-code__orchestrator_capabilities`), then call `delegate_task`. (A native `Agent` cannot run Codex or Antigravity.)
   - **Antigravity (`antigravity`):** `orchestrator_capabilities` is eager, while `delegate_task` may be omitted from eager tools or blocked via `call_mcp_tool`. Use the T3 shell ACP bridge:
     `ELECTRON_RUN_AS_NODE=1 "$T3_ACP_MCP_NODE" ${T3_ACP_MCP_ENTRYPOINT:+"$T3_ACP_MCP_ENTRYPOINT"} acp-mcp-call delegate_task '<json>'`
     (the prompt field is `"task"`, not `"prompt"`, and valid `role` values are `"implementation"`, `"research"`, `"review"`, `"design"`, `"test"`, `"general"`). Never substitute native `invoke_subagent` for another provider's seat.
4. **Delegated-child guard:** If you are already running inside a delegated child thread, do NOT spawn nested cross-provider specialists or councils; report findings and note that parent-level dispatch is required.

---

## Review Mode (`/adaptive-build review <PR / branch / path>`)

Skip Design Lock and feature planning. Run `adaptive_triage.py --kind review`, detect stack + tier, and execute the lowest-cost, highest-yield review lane (read-only unless asked to fix):

| Stack Detected | Highest-Frequency Failures | Optimal Review Lane | Skip (Token Guard) |
|---|---|---|---|
| **Pure Frontend / UI** | Async filter/loading races, dead whitespace, clipped text, mobile overflow, unspoken UX/hierarchy flaws | **Tier 1:** Layer 1 (zero-cost DOM Oracle) + Layer 2 Blind Visual Critic + `ponytail-review`. **Tier 2:** Layer 1 + Layer 2 FIRST -> 2-Model Fast Council (Sol + Neon, max 2 rounds, cross-checking Layer 1/2). **Tier 3:** Layer 1 + Layer 2 + Layer 3 Exploratory UX Pass -> 3-Model Council (Sol + Neon + Opus on `claudeAgent`, max 3 rounds). | Never burn static code-review rounds without rendering the UI and running Layer 1 + Layer 2. Skip 3rd Opus seat on Tier 1/2. |
| **Pure Backend / CLI / Lib** | Nil/null edge cases, races, broken callers, contract/schema drift, silent swallowed errors, security holes | **Tier 1:** `ponytail-review` + run real tests. **Tier 2:** `/pstack:blast-radius` (runnable proof) + 2-Model Fast Council (Sol + Neon, max 2 rounds). **Tier 3 / Security / DB:** runnable `/pstack:interrogate` (proof-only) + 3-Model Council (max 3 rounds). | Skip static-only prose essays without executed repros. Skip UI scripts. |
| **Full-Stack (FE + BE)** | Wire-contract mismatch (`fieldA` vs `fieldB`), hand-typed mock drift, error swallowing, reload state loss | **Contract-First Gate:** (1) verify real BE JSON payload against FE types/fixtures; (2) run Layer 1 DOM Oracle + Layer 2 Blind Visual Critic against the live running server (real API, not static HTML); (3) run Tier-matched council (Tier 2: 2-Model Sol + Neon, max 2 rounds; Tier 3: runnable `/pstack:interrogate` proof for BE/security + 3-Model Sol + Neon + Opus on `claudeAgent`, max 3 rounds) cross-checking Layer 1/2 findings against code. | Never run Round 2 or 3 of static review before testing the real FE-to-BE wire flow end to end. |
| **Game / Real-Time Simulation** | Simultaneous multiplayer races, out-of-order/late packets, physics/bounds escapes, input lock leaks, GPU/frame stalls | Load `references/realtime-and-game-verification.md`. Run fast no-render logic/protocol checks first; run Layer 1 DOM Oracle only if HTML/CSS HUD or menus changed; run Layer 2 Blind Visual Critic on captured key-frame PNGs when visuals/HUD changed; run Tier-matched review (Tier 1: `ponytail-review` or `sol-loop`; Tier 2/3: Round-1 council with P0/P1 gate); run full rendered/multi-client/perf smoke once at stack top. | Never render 3D frames on every physics step in logic tests. Never run full rendered suites on every intermediate commit or loop 6+ times on known timing flakes. |

---

## Tool Selection Map (When to Use Which Tool, Zero Stacking)

Use each tool for its **one sharpest job**. Never stack two tools that do the same thing.

| Tool / Skill | Exact Job | When to Use | When to Skip |
|---|---|---|---|
| `ponytail` (full) | Smallest complete diff, reuse existing code, zero speculative wrappers | **Every build tier (1, 2, 3)** during coding | Never skip during coding |
| `ponytail-review` | Fast plain-English bug/risk/scale/lean trim (~USD 0.50-1) | **Tier 1** primary review; **Tier 2/3** pre-council trim so multi-model reviewers don't waste tokens on bloat | Skip if trivial 1-line typo fix |
| `sol-loop` | Focused single-provider adversarial review loop (GPT Sol, max 2-3 rounds) | **Tier 1** alternative when code has subtle branching/logic | Skip if already running 2-Model or 3-Model Council |
| **2-Model Fast Council** (GPT-6.2-Sol High + Gemini 4 Neon High) | Locked Tier 1 & Tier 2 reviewer pair (~96% recall at ~USD 1.10, regardless of implementor; both seats fresh-context; cross-checks Layer 1/2 claims against code) | **Tier 1 & Tier 2 default** (max 2 rounds; always pass explicit High effort: `reasoningEffort: "high"` on `codex`, `thought_level: "high"` on `antigravity`; never run Sol alone) | Never swap in Opus on clean Tier 1/2 (benchmarks showed ~2x cost and lower recall when replacing Sol); upgrade to 3-Model only on Tier 3 or disputed blockers |
| **3-Model Council** (GPT-6.2-Sol High + Gemini 4 Neon High + Claude Opus 5.5 High) | Maximum 3-provider diversity for high-stakes changes (**all 3 seats fresh-context; always run Claude Opus 5.5 on native `claudeAgent` with `effort: "high"`, never on Antigravity**) | **Tier 3 only** (hard cap 3 rounds) or disputed Tier 2 blocker | Skip on Tier 1 and clean Tier 2 |
| `/pstack:how` / `/pstack:why` | 1 read-only codebase explorer for architecture/callers (`how`) or legacy rationale (`why`) | **Tier 2/3** before changing unfamiliar or shared code | Skip on Tier 1 isolated edits |
| `/pstack:architect` | 2 competing type/module sketches to lock single state ownership | **Tier 3** or contested **Tier 2** design | Skip for mechanical edits or settled designs |
| `/pstack:statechart` | Formal TLC model check of state transitions & races | Async/multi-tab/retry/protocol state machines | Skip on static UI or straight CRUD |
| `/pstack:blast-radius` | Prove the ONE safety fact by running real code | Risky shared helpers, BE/DB changes, hotfixes | Skip on isolated leaf UI |
| `/pstack:interrogate` | Multi-model adversarial review where only executed repros survive | High-risk BE, security, concurrency, data integrity | Skip on cosmetic FE changes |
| `/pstack:reframe` + `/pstack:sharpen` | Turn vague/fuzzy goals into expert framing and falsifiable criteria | Fuzzy problem statements before designing | Skip on clear, concrete tickets |
| `/pstack:figure-it-out` | Custom auditable multi-phase playbook for huge/unattended work | Multi-PR migrations or overnight autonomous runs | Skip on standard single-PR tasks |
| `/pstack:benchmark-checklist` | Vet perf/eval measurements (limiter, errors, repeatability) | Whenever reporting speedups, latency, or eval numbers | Skip when not benchmarking |
| `/pstack:correct` | Encode repeat bug classes (2nd occurrence) into types/lint/CI/scripts | Post-review / post-bug retrospective | Skip on one-off mistakes |
| `/pstack:arena` | Duplicate competing full-code implementations | **ONLY when explicitly requested** for zero-precedent bakeoffs | **Always skip by default** (use `/pstack:architect` sketches instead) |
| `ui-reviewer` / `design-taste-frontend` (optional) | Visual craft, typography, hierarchy, operational clarity | Any UI review skill you have for web apps/dashboards/tools; [`design-taste-frontend`](https://github.com/leonxlnx/taste-skill) for marketing/landing/brand sites. Layer 2 below covers the basics without them | Skip on non-UI tasks |

### If a skill is not installed

The bundled parts work standalone once their runtime prerequisites are present: `adaptive_triage.py` (`python3` + `git`), Layer 1 (`node` + Playwright + Chromium or Chrome), and the Layer 2/3 rubric in `references/`. Every other row names an outside skill. If it is missing from disk, do its job by hand with the fallback, and say in the final report which fallbacks you used.

| Missing | Do this instead |
|---|---|
| `ponytail` | Write the smallest diff that solves the task. Reuse existing helpers. No new abstraction, option or dependency that the task does not need. |
| `ponytail-review` | Re-read the full diff and every caller of changed code. List only real bugs, risks and lines that can go. Fix them before any council. |
| `sol-loop` | Ask one fresh reviewer from another model family to review the diff. Fix the real findings, then ask again. Stop at 2 rounds or when only nits remain. |
| `council` (2-model or 3-model) | Dispatch the 2 (or 3) fresh-context seats directly via **Council Dispatch (T3 Code)** above. If your harness has only one provider, use one fresh-context reviewer and say that cross-provider council was not available. |
| `/pstack:how` | Before coding, list every caller of the code you change (`git grep`) and the single owner of the data. Read them. |
| `/pstack:why` | Read `git log -L` / `git blame` for the odd lines before you change them. |
| `/pstack:reframe` + `/pstack:sharpen` | Write the goal as 3 to 5 checkable pass/fail criteria before design. |
| `/pstack:architect` | Sketch 2 different designs in a few lines each. Pick the one with one state owner and fewer boundaries. Say why. |
| `/pstack:statechart` | Write the states and transitions as a table. Check each pair of events that can arrive in either order. |
| `/pstack:blast-radius` | Name the one fact that makes the change safe. Prove it by running code (a test or a script), not by reading. |
| `/pstack:interrogate` | Ask reviewers for executable repros only. Drop any finding that does not reproduce. |
| `/pstack:figure-it-out` | Write a phased plan with a check at the end of each phase before an unattended run. |
| `/pstack:benchmark-checklist` | For any speed or eval number: same machine, several runs, say what limits it, report errors. |
| `/pstack:correct` | When a bug class repeats, add a test, type, lint rule or CI check that fails on it. |
| `ui-reviewer` / `design-taste-frontend` | Use the Layer 2 rubric in `references/blind-visual-heuristic-critic.md`. |

---

## Autonomous Visual & Common-Sense UX Gate (Catching Unspoken Flaws)

Static code review alone misses rendered geometry failures and "common sense" UX problems. Whenever a build or review touches UI files, run this 3-layer visual pipeline **before** calling work done:

### Layer 1: `USD 0` Automated DOM Geometry & Runtime Oracle
Run the bundled headless browser audit against the running app across desktop (`1440x900`) and narrow/mobile (`390x844` or `768x1024`) plus key interactive states:

```bash
node <skill_dir>/scripts/browser_audit.mjs \
  --url http://127.0.0.1:<port> \
  --out <evidence_dir> \
  --viewports 1440x900,390x844 \
  [--project-dir <repo_path>] \
  [--allow-status 400,404] \
  [--actions <actions.json>]
```

`actions.json` is a list of steps, each saved as its own state: `name`, optional `viewport` (must match one of `--viewports`; without it the step runs on the first viewport), any of `click` (selector), `fill` (`{ "selector", "value" }`), or `press` (key), plus optional `waitMs` (0 allowed), optional `expectStatus` (HTTP code or list of codes that MUST be initiated and observed during that step, suppressing only Chromium's matching network console error), and optional `expectUrl` (URL substring required for `expectStatus`).

Auto-fails on:
- Invisible in-flow layout reservations (`opacity: 0` / `visibility: hidden` >= 16px) or abnormal dead vertical gaps (> 48px)
- Clipped text (leaf overflow, `inline-flex`/`flex` nowrap overflow, or ancestor `overflow: hidden` clipping without ellipsis)
- Horizontal page overflow or interactive controls pushed off-viewport (controls inside intentional `overflow-x: auto|scroll` containers are allowed)
- Overlapping interactive controls (bounding-box collision among actually visible controls)
- Console errors, uncaught page exceptions, failed HTTP requests (>= 400 unless allowed), transport failures (`requestfailed`), broken visible images
- Accessibility & polish smells (unlabeled buttons/inputs, leaked raw ISO timestamps or internal `UPPER_SNAKE_CASE` enums in visible non-code text)

### Layer 2: Context-Isolated Blind Visual & Heuristic Critic (~USD 0.04-0.20)
Spawn ONE fresh, read-only vision-capable reviewer (for example via `delegate_task` with `role: "review"` or Antigravity `invoke_subagent(TypeName="research")`) with **zero code, zero diff, and zero commit context** using `references/blind-visual-heuristic-critic.md`. Give it ONLY:
1. The app's 1-sentence purpose
2. The captured state PNG paths (desktop, mobile, empty, modal/hover, error)
3. The Layer 1 `audit-report.json` path
4. An explicit rule: open ONLY those PNGs and JSON; do NOT read any source files or run `git`.

It evaluates every screen against **Nielsen's 10 Usability Heuristics** and **UI Craft** (hierarchy, spacing, alignment, type), separates visually proven defects from unverified interactive behaviors, and splits findings into two strict buckets to avoid scope creep:

- **Bucket A: Auto-Fix Common-Sense UX Hygiene (fix immediately in Build/Polish mode):**
  - Layout clipping, dead gaps, overlap, mobile overflow, off-screen controls
  - Destructive actions (delete/overwrite) with no confirmation or undo (when proven by state captures or action results)
  - Missing loading/disabled state on async mutations (allowing double-submit)
  - Silent API errors (swallowed failures or missing inline error recovery)
  - Dead-end empty states (blank table/panel with no message or "Clear filters" action)
  - Leaked internal IDs, raw ISO timestamps, `undefined`/`NaN`, or raw enum keys
  - Broken basic affordances (modal cannot close via `Escape` or backdrop click, primary CTA visually indistinguishable from secondary muted controls)
- **Bucket B: Proactive Enhancement Recommendations (DO NOT silently build; present ranked table):**
  - Higher-level product improvements (new filters, bulk actions, keyboard shortcuts, onboarding tips, visual redesign options) ranked by **Impact** and **Effort** so the user can approve selectively ("do #1 and #3") without having to eyeball the app themselves.

### Layer 3: Chartered Exploratory UX Pass (Tier 3 or Multi-Screen Builds)
Run one time-boxed Session-Based Exploratory pass (`references/blind-visual-heuristic-critic.md` Part 2):
- **Look:** first impression, sibling consistency, clear primary action.
- **Touch:** rapid tab/filter switches (catch async races), empty search, long strings, narrow viewport, modal scroll/Escape, delete/undo, page reload persistence.
- **Follow:** save in one place, verify every consumer view updates; check browser network & console cleanly.

---

## Reporting Standard (Every Run)

End every Build or Review run with:
1. **Triage & Route:** Tier chosen, why, tools run, tools skipped (plus any fallback used).
2. **Defects Caught & Fixed (or Found in Review Mode):** grouped by **Logic/State/API**, **Visual/DOM Geometry**, and **Common-Sense UX Hygiene (Bucket A)**, each with concrete proof (test output, Layer 1 `overallPass: true` JSON, or screenshot path).
3. **Proactive UX Recommendations (Bucket B):** ranked 3-5 bullet table of non-bug enhancements the user did not ask for.
4. **Verification & Cost:** checks passed (`overallPass: true` at top level and `pass: true` per state in `audit-report.json`, tests green), wall-clock duration, and actual token/cost usage if exposed (never guessed without labeling). **Flag any single verification command that took > 90 seconds or any retry loop > 2 runs** so slow checks and flaky tests get fixed structurally instead of burning future sessions.
