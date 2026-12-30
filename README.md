# wstack

Agent skills I use every day, cleaned up so anyone can use them. They work in Claude Code, Codex, and Antigravity (T3 Code).
(Yes, the name is a nod to [tstack](https://github.com/t3dotgg/tstack).)

## Skills

| Skill | Say | What it does |
|---|---|---|
| [`adaptive-build`](skills/adaptive-build/SKILL.md) | "/adaptive-build &lt;task&gt;" or "/adaptive-build review &lt;PR&gt;" (plugin: `/wstack:adaptive-build`) | Picks the right amount of rigor for each change, then runs **one tool per job** from tstack, pstack and ponytail. Adds a USD 0 layout check and a blind visual critic, so UI bugs get caught before you look. |
| [`ai-researcher-experiment`](skills/ai-researcher-experiment/SKILL.md) | "/ai-researcher-experiment &lt;hypothesis&gt;" (plugin: `/wstack:ai-researcher-experiment`) | Runs backup-first, anti-overfit sandboxed A/B experiments (skills, prompts, code, models, or UX) with frozen scoring, clean/OOD regression guards, and visual comparison reports before any live promotion. |
| [`multi-provider-research`](skills/multi-provider-research/SKILL.md) | "/multi-provider-research &lt;topic&gt;" (plugin: `/wstack:multi-provider-research`) | Orchestrates cross-provider deep research across GPT-6.3-Astra (primary-source & pricing auditor), latest Claude Opus (strategic & reality-gap analyst), and Gemini 4 Neon (Reddit and gap verification) and Gemini Helium (wide sweeps) in T3 Code. |
| [`wbench`](skills/wbench/SKILL.md) | "/wbench &lt;models and tasks&gt;" (plugin: `/wstack:wbench`) | Tests models alone and together on the same work. See where a second model helps, what each run costs, and which mix fits your budget. |

## `adaptive-build`: one conductor for tstack, pstack and ponytail

Good skill packs exist. The hard part is knowing **which one to run, and when to stop**. If you run `/council` on a one-line fix, you waste USD 5. If you skip review on an auth change, you ship a bug. If you stack `sol-loop` on top of `council` on top of `interrogate`, three tools do the same job.

`adaptive-build` makes that choice for you:

1. **Triage first, for free.** `scripts/adaptive_triage.py` reads the real git diff in under 2 seconds and with zero tokens: file count, module spread, caller fan-out (`git grep`), API/DB/auth/config boundaries, async and concurrency primitives, UI files. It puts the change in a tier and prints what it will run and what it will skip.
2. **Three tiers, one role per tool, hard round caps.**

   | Tier | When | Build | Review |
   |---|---|---|---|
   | 1 LEAN (~USD 0.5-3) | 1-4 files, one module, no boundary | `ponytail` smallest diff | `ponytail-review` + fresh 2-Model Fast Council (GPT-6.3-Astra High + Gemini 4 Neon High, max 2 rounds) |
   | 2 TARGETED (cost not yet re-measured) | shared code, API/DB/auth, bug fix, async, 5-14 files | `/pstack:how` for real callers -> 5-bullet design lock -> `ponytail` (BE: GPT-6.3-Astra High; FE: latest Claude Opus High) | `ponytail-review` trim -> **3-model council (GPT-6.3-Astra High + Gemini 4 Neon High + latest Claude Opus High)** (max 2 rounds, cross-checking Layer 1/2) -> `/pstack:blast-radius` when risky |
   | 3 FULL (cost not yet re-measured) | 15+ files, state machines, security/money/migration, or 2 failed fixes | + `/pstack:architect`, `/pstack:statechart` | + 3-model tier council (latest Claude Opus High + Gemini 4 Neon High + GPT-6.3-Astra High, cap 3 rounds) + supplementary `/pstack:interrogate` proof for BE/security |

   It escalates by itself when a Tier 1 change touches shared code or a contract. After two failed fixes in the same place it stops patching and tests the hidden assumption. Round 1 is the default full council (fix P0/P1, verify clean fixes directly, park P2/P3 polish); slow full end-to-end suites run once at stack top (max stack depth 2, stop after 2 runs for flaky checks), and any single check > 90s is flagged in the final report.
3. **It looks at the screen (and handles real-time 3D/game repos cleanly).** Static review reads code, not pixels. When UI files change it runs:
   - **Layer 1, USD 0:** `scripts/browser_audit.mjs` + `scripts/ui_geometry_audit.js` in headless Playwright at desktop and mobile widths. They fail on clipped text, dead gaps, horizontal overflow, controls off screen, overlapping buttons, console errors, failed requests, broken images, unlabeled controls, and raw IDs, ISO dates or `ENUM_KEYS` in the UI.
   - **Layer 2, about USD 0.04-0.20:** a fresh vision model sees only screenshots and the Layer 1 JSON, no code. It checks Nielsen's 10 heuristics and splits findings into **Bucket A** (fix now: no delete confirm, double submit, swallowed errors, dead-end empty states) and **Bucket B** (ranked ideas you approve one by one, so no scope creep).
   - **Layer 3 (Tier 3):** a short exploratory pass: fast tab switching, double clicks, long strings, reload, `Escape`.
   - **Real-Time / Game Reference (`references/realtime-and-game-verification.md`):** Auto-loaded when `adaptive_triage.py` detects Three.js, WebGL, WebGPU, Phaser, Babylon, Pixi, Godot, Unity, Bevy, or Pygame. Separates no-render simulation checks (`?norender` / `stepSim`) from one-time pre-merge GPU/perf smoke, skips DOM geometry audits on pure `<canvas>` changes, and designs multiplayer races upfront.

4. **Check merges before opening a pull request or merging.** Load the [phase files in `references/`](skills/adaptive-build/references/) as needed. If the branch contains merges, run the [merge checker](skills/adaptive-build/scripts/git_merge_loss_check.py) from the plugin root with Python 3.9+ and Git.

   ```bash
   python3 skills/adaptive-build/scripts/git_merge_loss_check.py --repo /path/to/repo --base origin/main
   ```

   Only first-parent merges can trigger a `STOP`. Nested merges appear as `READ` with up to five hashes. To check one directly, set `--head` to its hash and `--base` to its first parent. Squash merges have a single parent, so review their diffs separately.

   The source scan covers TypeScript, JavaScript, Python, Go, Rust, Java, Kotlin, Ruby, PHP, C#, Swift, C, C++, SQL, Vue, Svelte, HTML, CSS, SCSS, Less, shell scripts, GLSL, WGSL, GDScript, Protocol Buffers and GraphQL. Forbidden path rules also apply to other file types and skipped directories.

   The checker reads committed source files and checks whether later commits repaired a loss. Fix each `STOP`. For each advisory `READ`, record `kept`, `restored` or `intended`. Use `--paths` to narrow the scan, `--ignore-generated` for generated prefixes, or `--forbid-path-glob 'scratch/*'` to block added scratch files. Tests are allowed by default. Use `--allow-merge <hash>` only after confirming every loss in that merge was intentional. Use `--json` for automation. Exit codes are 0 for clean or advisory, 1 for blocked, and 2 for invalid input.

### Historical benchmark (November 2026)

We ran one fault-seeded benchmark: a small expense app with 12 planted defects (4 logic/API, 4 layout, 4 unstated UX). Full write-up, per-seat token table and limits: [`research/adaptive-build-benchmark/`](research/adaptive-build-benchmark/README.md).

![Benchmark summary: /adaptive-build fixed 12 of 12 planted bugs at USD 1.53, and Sol + Neon won 2-for-2 across both implementors at roughly half the council cost](research/adaptive-build-benchmark/benchmark-summary.png)

| | No skill | `/adaptive-build` (Tier 2) | Full 3-model `/council` |
|---|---|---|---|
| Defects fixed | 10 / 12 | **12 / 12** | 10 / 12 |
| Cost (measured tokens × list rates) | USD 1.51 | USD 1.53 | USD 6.19, not finished |
| Diff size | 1,252 lines | **749 lines** | 764 lines |
| New regressions | 0 | 0 | 1 blocker |

The short version: the same cost as no skill, all 12 fixed, and about 4x cheaper than the council. Six flagship static reviews missed 7 buttons off screen on mobile and raw DB IDs in the UI. The USD 0 DOM check found both in 4 seconds.

Caveats: one run per arm on one synthetic app. 5 of the 12 checks use the skill's own geometry script. The `/adaptive-build` cost leaves out its parent session, and that run skipped `ponytail-review` and `/pstack:how`. Read the [limits](research/adaptive-build-benchmark/README.md#limits-read-before-you-quote-the-numbers) before you quote it.

### Historical follow-up 2x2 study (27-28 Nov 2026): does Tier 2 need Opus when a council model wrote the code?

We ran a paired 2x2 extension testing **same-family self-review bias vs author-swap with Claude Opus 5.5 (High)** across both implementor families (**Gemini 4 Neon High** and **GPT-6.2-Sol High**) on fresh SpendPulse feature builds (Bulk Approve, Inline Reject with required reason, and filtered formula-safe CSV export). Full matrices and token tables: [`author-swap-results.md`](research/adaptive-build-benchmark/author-swap-results.md).

![2x2 Author-Swap Benchmark: Sol + Neon won 2-for-2 regardless of implementor at roughly half the council cost](research/adaptive-build-benchmark/author-swap-experiment.png)

| Arm | Implementor | Fast Council (High) | Verified Recall | Council USD | End-to-End USD | Regressions |
|---|---|---|---:|---:|---:|---:|
| **Arm G (Default)** | GPT-6.2-Sol | **Sol + Neon** | **25/26 (96.2%)** | **$1.06** | **$3.40** | **0** |
| Arm F (Swap) | GPT-6.2-Sol | Opus + Neon | 19/26 (73.1%) | $2.29* | $3.95* | 1 (`B3`) |
| **Arm E (Default)** | Gemini 4 Neon | **Neon + Sol** | **26/27 (96.3%)** | **$1.14** | **$3.85** | **0** |
| Arm D (Swap) | Gemini 4 Neon | Opus + Sol | 25/27 (92.6%) | $2.09* | $4.52* | 0 |

Result: **GPT-6.2-Sol (High) + Gemini 4 Neon (High)** won 2-for-2 regardless of implementor (~96% recall at USD 1.06-1.14 council cost, zero regressions). Swapping in Claude Opus 5.5 cost roughly 2x more and, when replacing Sol (Arm F), dropped recall by 23.1 points and introduced a form contract regression. The Nov 28 benchmark recommended Sol + Neon for Tier 2 and reserved Opus for Tier 3 and disputed blockers. Tier 2 now requires a 3-Model Council (Astra + Neon + Opus, max 2 rounds).

## `ai-researcher-experiment`: prove improvements before touching live

For skill changes, prompt edits, model routing swaps, or refactors where guessing is risky, `ai-researcher-experiment` enforces a strict 5-stage lab loop:

1. **Snapshot & pre-register:** Back up live targets with SHA-256 hashes and lock numeric Adopt / Iterate / Do Not Pursue cutoffs upfront.
2. **First-principles candidate:** Build a general, non-overfit candidate in an isolated sandbox or worktree without mutating live files.
3. **Clean-room dual-track A/B:** Score Baseline vs Candidate blindly on both target cases and clean/unseen regression guard cases (`results.tsv`).
4. **Decision-first visual report:** Render side-by-side metrics, concrete before/after proof, and a chart inline (`html_preview` + `html_render` in T3 Code, or standalone HTML/PNG in CLI runtimes).
5. **Approval-gated promotion:** Promote live only after explicit approval, emitting a rollback path and verifying the live result.

## `multi-provider-research`: optimal cross-provider deep research

Instead of burning one model or spawning noisy search swarms, `multi-provider-research` routes each research angle to the provider with the strongest measured capability in T3 Code:

- **Tier A (default for most research & benchmark decks):** Parallel **GPT-6.3-Astra (High)** (quantitative pricing, leaderboards, primary URLs) + **Claude Opus (latest, High)** (strategic framing, real-world adoption traps, primary-page `WebFetch`, excluding `reddit.com`), followed by a fast 3-to-5-minute **Gemini 4 Neon (High)** gap-fill and Reddit practitioner check.
- **Tier B (15+ vendors / 8+ categories only):** Adds bounded **Gemini Helium** (`antigravity`, `gemini-helium`, `thought_level: "high"`) with SEO-aggregator bans, track caps, and canonical URL resolution.

## wbench: benchmark new models, pair deltas, and optimum mix

Should you pay for higher effort, add a reviewer, or keep your current setup? Try `/wbench compare High and Max on bug fixes and reviews`.

1. **Freeze the test.** Back up your settings and decide how much improvement counts. Check published results and prices for the exact models you can run.
2. **Run the same work in fresh sessions.** Use a bug from your own repo, the bundled SpendPulse app, a frozen review, or the [writing task](skills/wbench/references/track4-pm-writing-prompt.md). A pair delta is the team's score minus the stronger solo score. A thin handoff can make it negative.
3. **Choose a mix.** The offline dashboard shows quality on a ten-axis spider chart. Compare cost and time separately, inspect the evidence, and try different workloads. Missing token counts stay unknown. Your live settings stay put until you approve a change.

See the [scoring guide and experiment template](skills/wbench/references/taxonomy-and-rubric.md). The SpendPulse scorer needs the full repo, Playwright, and Chromium. Automatic cost collection uses local T3 Code sessions.

## Credits: the stacks it harmonizes, and how

`adaptive-build` writes none of these tools. It is the layer that decides **which one runs, when, and when to stop**. Each tool keeps one job, so no two tools do the same work on one change. All credit for the tools goes to their authors.

| Stack | By | What `adaptive-build` uses it for |
|---|---|---|
| [ponytail](https://github.com/DietrichGebert/ponytail) | Dietrich Gebert | `ponytail` writes the smallest complete diff on **every** tier. `ponytail-review` trims the diff before the council on every tier. |
| [tstack](https://github.com/t3dotgg/tstack) | Theo Browne ([t3dotgg](https://github.com/t3dotgg)) | `sol-loop` is for standalone review requests. The tier council runs a cross-provider review with 2 models on Tier 1 (max 2 rounds), 3 on Tier 2 (max 2 rounds), 3 on Tier 3 (max 3 rounds). The repo layout of wstack copies tstack. |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Lauren Tan ([poteto](https://github.com/poteto)), Cursor | Tier 2: `how` (real callers and data owner), `why` (legacy code), `reframe` + `sharpen` (fuzzy briefs), `blast-radius` (prove the one safety fact by running code). Tier 3: `architect` (2 competing sketches), `statechart` (async and race logic), `interrogate` (repro-only review), `figure-it-out` (long unattended runs). Any tier: `benchmark-checklist` for numbers, `correct` when a bug class repeats, `create-verification-skill` to automate user flows and `maintain-verification-skill` to update them after a redesign. `arena` is skipped unless you ask. |
| [taste-skill](https://github.com/leonxlnx/taste-skill) | Leon Lin ([Leonxlnx](https://github.com/Leonxlnx)) | Optional `design-taste-frontend` for visual craft on marketing and brand pages. |
| [T3 Code](https://github.com/pingdotgg/t3code) | [Ping.gg](https://github.com/pingdotgg) | `delegate_task` runs the council seats on other providers' models. |

How the pieces fit on one change:

1. **Triage (bundled, USD 0):** `adaptive_triage.py` reads the diff and picks Tier 1, 2 or 3.
2. **Build:** `ponytail` always. On Tier 2 and 3, pstack runs first (`how`, then `architect` / `statechart` on Tier 3).
3. **Look at the screen (bundled):** When UI files change, run the Layer 1 layout check and the Layer 2 blind visual critic. Give their findings to each reviewer.
4. **Review:** Run `ponytail-review`, then `blast-radius` or `interrogate` where the tier requires it. Finish with the tier council.
5. **Stop rules:** hard round caps, and after 2 failed fixes it stops and tests the hidden assumption.

The UX critic rubric uses [Nielsen's 10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/). The cheap-first routing follows the cascade idea in [FrugalGPT](https://arxiv.org/abs/2305.05176) and [RouteLLM](https://arxiv.org/abs/2406.18665).

## Install

**Claude Code plugin (recommended, gets updates):**

```
/plugin install wstack --marketplace WinarG14/wstack
```

Older Claude Code (before 2.1.275): `/plugin marketplace add WinarG14/wstack`, then `/plugin install wstack@wstack`. As a plugin, the skill is `/wstack:adaptive-build`.

**Turn on auto-update once:** run `/plugin`, open **Marketplaces**, select `wstack`, and turn on auto-update. Claude Code keeps it off for marketplaces outside Anthropic's, and a marketplace cannot turn it on for you. The plugin has no fixed version, so every push to `main` reaches you.

**Codex plugin:** this repo also ships `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`.

**Or copy the files:**

```bash
git clone https://github.com/WinarG14/wstack
cp -R wstack/skills/* ~/.claude/skills/          # Claude Code
cp -R wstack/skills/* ~/.codex/skills/           # Codex
cp -R wstack/skills/* ~/.gemini/config/skills/   # Antigravity
```

**UI layers only:** `npm i -g playwright && npx playwright install chromium` (or install Playwright in your project).

`load_playwright.mjs` finds Playwright in the current project, `NODE_PATH`, or the global npm root. It uses Playwright's Chromium, or your installed Chrome if Chromium is not downloaded.

## Requirements

**Works on its own:** the triage script, Layer 1 (layout check) and the Layer 2/3 critic rubric. These need only `python3`, `git`, `node` and Playwright.

**Calls other skills by name.** `adaptive-build` conducts them. It does not copy them. Install the ones you want:

- [ponytail](https://github.com/DietrichGebert/ponytail): `ponytail`, `ponytail-review`
- [tstack](https://github.com/t3dotgg/tstack): `council`, `sol-loop`
- [pstack](https://github.com/cursor/plugins/tree/main/pstack): `how`, `why`, `architect`, `statechart`, `blast-radius`, `interrogate`, `reframe`, `sharpen`, `figure-it-out`, `correct`, `benchmark-checklist`, `create-verification-skill`, `maintain-verification-skill`
- Optional, for visual craft: [taste-skill](https://github.com/leonxlnx/taste-skill) (`design-taste-frontend`) or any UI review skill
- For the councils: a harness that can run models from other providers. [T3 Code](https://github.com/pingdotgg/t3code) does this with `delegate_task`.

If one is missing, the skill still runs. The triage output adds a `Not installed:` line under `RUN:`, and [`references/tool-map.md`](skills/adaptive-build/references/tool-map.md) has a fallback row for each skill (for example: no `sol-loop` means one fresh reviewer from another model family, 2 rounds at most). The agent must say in its report which fallbacks it used. The full tier flow works best with all three packs installed.

## Make it yours

The model names in the councils (Gemini 4 Neon, GPT-6.3-Astra, latest Claude Opus) and the USD ranges are mine. Change them to the models you have: put them in `~/.ai-skills/model-roles.json` (the skill and `adaptive_triage.py` read it if present; without it they use the built-in defaults). The historical results above measured the 2-model pair and an earlier 3-model council. They do not measure the current 3-model councils for Tiers 2 and 3. The risk patterns sit at the top of `adaptive_triage.py`, and the tier thresholds are in its `recommend()` function (search for `tier3_reasons`).

This partial `model-roles.json` example sets the Tier 1 panel. Replace the placeholders with values from your catalog. Omitted roles use built-in defaults and produce a warning.

```json
{
  "models": {
    "first": {"label": "First", "providerInstanceId": "provider-a", "model": "model-a", "options": {"effort": "high"}},
    "second": {"label": "Second", "providerInstanceId": "provider-b", "model": "model-b", "options": {"effort": "high"}}
  },
  "roles": {
    "review_t1_council": {
      "models": ["first", "second"],
      "max_rounds": 2
    }
  }
}
```

## License

[MIT](LICENSE)
