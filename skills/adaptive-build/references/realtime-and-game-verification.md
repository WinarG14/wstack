# Real-time simulation and game verification

Load this when `adaptive_triage.py` reports a **Game / Real-Time Simulation** stack (Three.js, WebGL, WebGPU, Babylon, Phaser, Pixi, Godot, Unity, Bevy, Pygame), or for canvas-heavy interactive work.

## 1. Step the simulation without rendering

- Give the code a step helper that advances physics, rules, timers and state without drawing: `step(dt, n, { render: false })`, `stepSim(dt, n)` or a `?norender` flag.
- Render only the frame before a screenshot, or in a separate visual or performance script.
- Reason: 10,000 hidden 1280x720 WebGL frames take about 5 to 10 minutes. The same logic without rendering takes seconds.

## 2. Two test lanes

**Lane A: rules and protocol (each edit, seconds).** Test math, cooldowns, transitions, round resets and message order without a GPU. Keep the rules separate from the renderer, so that `node --test`, `vitest`, `pytest` or `cargo test` can run them with a mocked network queue. If the rules need browser globals, use a headless browser with rendering off. Prefer short invariants ("after two casts at once, both peers agree on winner, life and phase") to long scripted fights that break on a balance change.

**Lane B: visual, input and performance (once, at stack top).**
- Capture key frames (idle, action, HUD and menus, end) for the Layer 2 critic.
- Test real keyboard, mouse and gamepad bindings once.
- Compare performance on the same machine and GPU. Alternate base and branch, 3 runs each. Log the WebGL `UNMASKED_RENDERER` string and use `/pstack:benchmark-checklist`. Never compare a cold shader cache with a warm one.

## 3. Design races before code

For network sync, actions at the same time, timers or disconnects, write a **message and state order table** in the Design Lock. List each message type, who owns the verdict, and how the peers handle:

- actions at the same time (a verdict that does not depend on order)
- a late or out-of-order packet, such as an end before its start, or a packet from the previous round
- a disconnect, a round reset or a cancel in the middle of an action
- an older client that does not send a new field

Apply the model-check rule in `references/state-and-proof.md` for a Tier 3 protocol change.

## 4. Browser and flake rules

- Keep browser discovery, GPU flags, viewport and shutdown in one helper (for example `tools/chrome.mjs`). Do not copy launch flags into scripts.
- Give each simulated client its own browser process, and relay room messages through Node. Two heavy WebGL pages in one macOS headless process often stall shader warmup.
- Keep blocking checks (`check:fast`, `check:gate`) apart from known timing-sensitive scripts. Stop after 2 runs of a flaky check.

## 5. Visual layers

- **Layer 1:** run it only when HTML or CSS menus, HUD, lobby or settings change. Skip it for a pure `<canvas>` change.
- **Layer 2:** run it when visuals, camera, shaders, light or HUD contrast change. Give key frames and the scene goal in one sentence. If Layer 1 did not run, pass `Layer 1 JSON: N/A (pure canvas change)`, so that the critic does not report a missing file.
