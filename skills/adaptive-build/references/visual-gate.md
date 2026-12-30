# Visual gate (any change that has UI)

Run this before the council, and give the findings to each seat. A code review cannot see a control that sits off screen.

## Layer 1: DOM geometry and runtime check (no model cost)

```bash
node <skill_dir>/scripts/browser_audit.mjs --url http://127.0.0.1:<port> --out <evidence_dir> \
  --viewports 1440x900,390x844 [--project-dir <repo>] [--allow-status 400,404] [--actions <actions.json>]
```

`actions.json` is a list of steps. Each step has a `name` and any of `click` (selector), `fill` (`{"selector","value"}`) or `press` (key). Optional keys:

- `viewport`: must match one in `--viewports`. The default is the first.
- `waitMs`: 0 is valid.
- `expectStatus` with `expectUrl`: the HTTP code that this step must cause. Only the matching console error is ignored.

Layer 1 fails on:

- A hidden element that keeps 16 px or more of height, or a vertical gap above 48 px.
- Cut text, horizontal page overflow, or a control outside the viewport. An intentional scroll container is allowed.
- Controls that overlap.
- A console error, a page exception, a failed request, or a broken image.
- A button or input with no label, a raw ISO time, or an internal enum in visible text.

For a tablet layout, add `768x1024`.

Before screenshots or `Escape` checks, dismiss first-load release notes or announcement banners only if closing them leaves saved preferences unchanged. Never batch-replay scratch scripts without reading each one first. Some change data or send messages. Keep each browser evaluation call short to avoid timeouts.

## Layer 2: Blind critic (about USD 0.04 to 0.20)

Start one fresh, read-only reviewer that can read images. Use the prompt in `references/blind-visual-heuristic-critic.md`. Give it only the app purpose in one sentence, the PNG paths (desktop, narrow, empty, open menu, error) and the Layer 1 JSON path. Give it no code, no diff and no commit text.

- **Bucket A (fix now):** a proven defect. Examples: clipping, overlap, overflow, a dead empty state, a silent error, a double submit, a delete with no confirmation or undo, a leaked ID or `NaN`, a modal that Escape does not close, a primary button that looks secondary.
- **Bucket B (recommend only):** new filters, bulk actions, shortcuts or a redesign. Rank by impact and effort. Do not build one without the user's OK.
- **Unverified:** a behavior that no capture shows. Do not put it in Bucket A.

## Layer 3: Exploratory pass (Tier 3 or a multi-screen build)

Run one 15 to 20 minute session with Part 2 of the critic file: look, touch, follow.

## Done means

`overallPass: true` in `audit-report.json`, `pass: true` for each state, and no open Bucket A item. If you have no screenshots, write "Visuals not seen". List small pixel preferences for the user. Do not loop on them.
