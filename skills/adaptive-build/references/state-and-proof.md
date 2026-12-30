# State and proof (One State Table)

Load this on Tier 2 or 3 when a change touches state, an action, a filter, saved data or timing. Skip it for a leaf edit, a micro-edit or a prototype.

Write one table in the Design Lock. Give the same table to the builder, to each review seat and to the fixer. It replaces four lists: the behavior probe, the state-event table, the Draft-Survival Probe and the state chart.

## 1. Table

| id | from | event | to | state owner | user sees | saved or sent | proof |
|---|---|---|---|---|---|---|---|
| S1 | Editing | save, then type | Editing | `draft-store` | new text stays | first version only | `draft.test.ts: keeps edits` |

- One row is one transition. One state has one owner. Two owners mean a redesign.
- `proof` is a test name or a recorded run. An empty cell means unverified. Say so in the report.
- Use 20 rows or fewer. If you need more, split the slice by state owner.

## 2. Rows to consider

For each changed action, write a row or write `n/a` with a reason.

- **Fidelity:** what the user sees = validated = sent = saved. Include a cleared value, an old record, and option keys that depend on mode or runtime. Show an action only if the server supports it.
- **Async order:** a late response after newer input, an edit during a save, a refresh over a dirty draft, a timeout, the last throttled retry, a cache that is stale after a change, and a failure after the server accepted the work.
- **Context round trips:** A to B to A, attach then override then clear, a hidden tab, totals across groups, and stable IDs (never an array index or a file name).
- **Draft survival:** reload, Back then reopen, a second tab, a late response.
- **Truth and loss:** a confirmation shows each cascade effect. A filter or a dedupe cannot hide a valid item. Check external links. No deep copy or page loop per item.
- **Focus and ownership:** keyboard focus survives a toggle and the removal of the last item. No disabled control inside a focusable wrapper. No override of a shared primitive (`:global`) and no color token with the wrong role. Reuse the existing rule owner, but do not merge callers with different policies. Do not edit generated code.

## 3. Proof

- Write one executable unit or hook test (about 15 to 30 lines) for the worst sequence, through an entry point that a user can reach. For a regression, it fails on the base commit and passes on the new one.
- An "intended behavior" note is not proof. Check the caller and the server code.

## 4. Chart

If there are 3 or more states, use a Mermaid chart with 20 arrows or fewer. Do not draw it by hand. Generate Mermaid from the state table columns `from`, `event` and `to`, or use the repo packet script if installed.

## 5. Model check (opt-in)

Run a TLA+ TLC model check (`/pstack:statechart`) only for a Tier 3 race with stable rules, or after 2 failed fixes in one area. It needs Java. Ask before you install it. In other cases, check each pair of events in both orders by hand. A chart or a model does not prove that the code follows it.

## 6. Fix loop

1. Freeze the findings and their evidence.
2. Group them by state owner, not by symptom.
3. Update the wrong cells in this table.
4. Write a test for each wrong cell. It must fail on the prior commit.
5. Give a fresh fixer the changed cells and the Slice Contract. A fix that does not touch the named state owner needs a reason.
6. Replay all earlier rows, not only the new ones.
7. Run the two-step re-check: new damage first, prior findings second.
8. Draft one proof reply per thread: commit, `file:line`, test name.
