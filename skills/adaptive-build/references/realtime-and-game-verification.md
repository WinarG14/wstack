# Real-Time Simulation & Game Verification Reference

Loaded when `adaptive_triage.py` detects a **Game / Real-Time Simulation** stack (Three.js, WebGL, WebGPU, Babylon, Phaser, Pixi, Godot, Unity, Bevy, Pygame, physics/game loops), or when working on canvas-heavy interactive simulations.

Standard web end-to-end (E2E) habits break down on 3D and real-time repos: rendering thousands of hidden browser frames burns minutes per run, multiplayer timing bugs multiply across review rounds, and DOM-only checks miss canvas issues. Follow these five rules to keep verification fast and reliable.

---

## 1. Decouple Simulation Stepping from Rendering (`?norender` / `stepSim`)

Never run a full 3D render pass (`renderer.render()` / `post.render()`) on every simulated frame during headless logic tests.

- **Pattern:** Expose a simulation-only step helper (for example `step(dt, n, { render: false })`, `stepSim(dt, n)`, or a `?norender` query flag) that advances physics, rules, timers, and state without drawing to the graphics processing unit (GPU).
- **Render only when needed:** Trigger a render pass only on frames immediately before taking a screenshot, or in dedicated visual/performance smoke scripts.
- **Why:** Rendering 10,000 hidden 1280x720 WebGL frames takes ~5 to 10 minutes; stepping the same JavaScript/TypeScript simulation logic without rendering takes a few seconds with the exact same gameplay code and assertions.

---

## 2. Use a 2-Layer Game Test Pyramid

Split verification into two explicit lanes instead of stuffing every assertion into giant browser scripts:

### Lane A: Fast Rules & Protocol Layer (milliseconds to seconds; run on every edit and fix)
- Test pure gameplay math, cooldowns, state transitions, round resets, and multiplayer message ordering without GPU rendering.
- **Best:** Keep pure rules and protocol handlers decoupled from the renderer so they run under a fast native runner (`node --test`, `vitest`, `pytest`, `cargo test`) with a mocked network queue.
- **Fallback (if rules are coupled to browser globals):** Run in headless browser with rendering disabled (`?norender` / `stepSim`).
- **Invariant bias:** Prefer short invariant checks ("after any simultaneous cast, both peers agree on winner, life, and phase") over 1,000-line scripted choreographies that break on minor balance tweaks.

### Lane B: Visual, Input & Performance Smoke Layer (minutes; run ONCE at stack top pre-merge)
- **Visual & HUD check:** Capture key-frame screenshots (idle, active combat/action, HUD/menus, end state) and pass them to the Layer 2 Blind Visual Critic (`references/blind-visual-heuristic-critic.md`).
- **Input smoke:** Verify real keyboard, mouse, and gamepad bindings end to end once.
- **Performance benchmark:** Alternate base vs branch runs (for example 3 runs each, alternating A/B/A/B/A/B) on the **same machine and same GPU**, logging the WebGL `UNMASKED_RENDERER` string and vetting results with `/pstack:benchmark-checklist`. Never compare numbers across different machines or cold vs warm shader caches.

---

## 3. Design Multiplayer & Timing Races Upfront

Multiplayer race bugs are 10x cheaper to catch on paper than across multiple headless browser review rounds.

- During Design Lock for any feature touching network sync, simultaneous player actions, timers, or disconnects:
  1. Write a short **Message & State Ordering Table** listing every message type, who owns the verdict, and how peers handle:
     - Simultaneous casts / tie-breaks (order-independent verdict using shared clock or deterministic tie-break)
     - Out-of-order or late packets (for example an end/cancel message arriving before start, or a packet from a previous round)
     - Disconnects, round resets, and cancels mid-action
     - Mixed client versions (missing fields from older builds)
  2. On **Tier 3** protocol or state-machine changes, run `/pstack:statechart` before writing code.

---

## 4. Cross-Platform Browser & Flake Hygiene

- **One shared browser launcher from day 1:** Centralize Chrome/Chromium binary discovery, GPU flags, viewport defaults, and clean shutdown in one helper module (for example `tools/chrome.mjs`). Do not copy-paste browser launch flags across dozens of scripts.
- **Isolate multi-client WebGL pages:** On macOS headless Chrome, opening two heavy WebGL pages inside one browser process frequently stalls GPU shader warmup. Give each simulated client its own browser process and relay room messages through Node (or a local WebSocket/HTTP harness).
- **Quarantine known-flaky legacy checks:** Separate deterministic release-blocking checks (`check:fast` / `check:gate`) from known timing-sensitive legacy scripts. Apply the **2-run flake circuit breaker**: never loop 6+ times on a slow check to prove a flake is pre-existing.

---

## 5. Adapting Layer 1 & Layer 2 UI Audits to Games

- **Layer 1 DOM Geometry Oracle (`scripts/browser_audit.mjs`):** Run it **only** when HTML/CSS menus, HUD overlays, lobbies, settings modals, or landing pages change. Skip DOM geometry checks on pure `<canvas>` / 3D physics changes (where the DOM is just a full-bleed `<canvas>`).
- **Layer 2 Blind Visual Critic:** Still valuable whenever visuals, camera framing, shaders, lighting, or HUD readability change. Pass captured key-frame PNGs and a 1-sentence scene goal so the blind critic catches visual clutter, unreadable HUD contrast, or clipped overlays without reading code. When Layer 1 is skipped on a pure `<canvas>` change, pass `Layer 1 JSON: N/A (pure canvas change)` in the Layer 2 prompt so the critic does not treat the missing JSON as a defect.
