# Review lanes (`/adaptive-build review <PR, branch or path>`)

Skip the Design Lock and feature planning. Run `adaptive_triage.py --kind review`, then use the lane for the stack. Stay read-only unless the user asks for fixes. Seats and round caps come from the registry role for the tier.

| Stack | Common failures | Lane | Do not |
|---|---|---|---|
| **Front end** | Load and filter races, dead space, cut text, mobile overflow, unclear hierarchy | Layers 1 and 2 first. Then `ponytail-review` and the tier council, which checks the visual findings against the code. Tier 3 adds Layer 3. | Review code only, without a rendered page. |
| **Back end, CLI, library** | Null edges, races, broken callers, schema drift, swallowed errors, security holes | Tier 1: `ponytail-review`, the tier council and the real tests. Tier 2: add `/pstack:blast-radius` with code that runs. Tier 3, security or database: add `/pstack:interrogate` with executed repros. | Accept prose with no repro. Run UI scripts. |
| **Full stack** | Field names that differ, hand-typed mocks, hidden errors, state lost on reload | 1. Compare a real server payload with the client types and fixtures. 2. Run Layers 1 and 2 on the live server with the real API. 3. Run the tier council. | Start review round 2 before the real client-to-server path ran once. |
| **Game or simulation** | Two players act at once, late packets, bounds escapes, stuck input, frame stalls | Load `references/realtime-and-game-verification.md`. Run logic and protocol checks without rendering first. Use Layer 1 only for HTML menus or HUD, and Layer 2 on key frames. | Render each physics step, or loop on a known flaky timing check. |

## Brief for each seat

- The goal in plain words, the rules that must hold, and each caller of the changed code.
- The State Table for a stateful change (`references/state-and-proof.md`).
- This line: "A note that says 'intended behavior' is not proof. For each place that turns a rule off, check the caller and the server code. Report it as major if the rule could hold."
- Ask for `file:line`, a scenario, evidence and the smallest fix. Drop a finding that does not reproduce.

## Output

Lead with what a user would see break. Then give one table: finding, severity, proof, file, status. Then list the unverified paths.
