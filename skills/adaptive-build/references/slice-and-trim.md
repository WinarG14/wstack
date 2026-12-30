# Slice and trim (coordinator only)

CAUTION: Never paste, link or summarize this file in a builder or fixer brief. A visible limit makes an agent choose a workaround in place of the root fix. If you read this file, send the build to a fresh child.

## 1. Slice Contract

Freeze it after the Design Lock. The builder and the fixer receive only this, the State Table and the spec.

```json
{"slice": "<one independent behavior>", "state_owner": "<module or hook>",
 "required": ["R1"], "invariants": ["I1"], "consumer_variants": ["<variant>"],
 "protected_tests": ["T1"], "counterexamples": ["C1"], "allowed_files": ["<path>"],
 "if_it_does_not_fit": "return SPLIT_NEEDED with a clean cut line"}
```

Paste these rules under the contract:

1. Make the root fix in the state owner. Complete each required item.
2. If the root fix does not fit, stop and return `SPLIT_NEEDED: <cut line>`. Do not stub it, shorten it or drop an item.
3. Do not edit, skip or weaken a protected test.
4. Do not add a comment about a person, a date, a ticket, an MR, a past decision or a workaround.
5. Do not add the `shortcut:` comment from `ponytail`. This rule replaces it. Report a known limit in your reply under `STUBS_OR_WORKAROUNDS`.
6. In a fix, map each changed block to one finding.

## 2. Meter

Check completeness first. A missing item, a missing proof, a weakened test or an extra file blocks at each size. Then count added production lines from the merge base. Tests, docs and output that matches its generator do not count. Mocks under `src/` count.

| Added lines | Decision | Action |
|---|---|---|
| 0 to 199 | `join_check` | Join a sibling with the same reviewer and release. Never pad. |
| 200 to 350 | `allow` | Normal build. |
| 351 to 550 | `replan` or `reserve` | New build: plan again. Fixes may use this reserve. |
| 551 to 600 | `freeze` | Only restore a missing item, remove excess or split. |
| Above 600 | `block` | Split, or get an `atomic` override. |

All fix commits together may add 200 lines. A later deletion does not refill this reserve. A team guide with a larger total does not raise the meter.

Use `git diff --numstat <base>...HEAD` and sum the first column for production files. Use the repo meter script if installed.

**`atomic` override:** only if the parts cannot stand alone. It needs the user's typed OK in this chat and a test that fails on the prior commit and passes on the new one. Record `{"type":"atomic","reason":"...","approved_by":"..."}`. It clears the size result only.

## 3. Split check

- The slices together cover each frozen requirement. Each requirement has one owner slice.
- Each slice builds, passes its tests and is safe alone. The joined build passes the full contract.
- No stub, duplicate state owner or postponed safety item connects them.

## 4. Trim (after the build, before review)

- Run `ponytail-review` on the full diff. A trim of zero lines is a valid result.
- Strip comments **on added lines only**: names, dates, ticket, MR and decision numbers, and text that explains a local workaround.
- Keep external dependency links, legal headers, public API notes, complex prop notes and explicit lint or gate suppression pragmas with a reason.
- Never delete a test to trim. Never edit a line that this branch did not add.

## 5. Fix stops (operation `fix`)

Stop and redesign on any one: 2 failed fixes in one area, a regression in re-check round 2, a used-up fix reserve, or more fix lines than build lines with 3 fix commits on one file.

A standalone prototype skips this file until it moves to a production repo.
