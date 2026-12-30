# Dispatch (roles and council seats)

Load this before the first delegation in a run.

## Before the first call

1. Call `orchestrator_capabilities` once per thread. Use `search` if the list is cut.
2. Read the role in `~/.ai-skills/model-roles.json`: `providerInstanceId`, `model`, `options` and the round cap. For maximum quality, read `modes.maximum.overrides`. Without the file, use the defaults that `adaptive_triage.py` prints.
3. Use the exact model ID that the catalog returns. Pick only an instance with `canRunChildTask: true`. Never use a model in `guardrails.blocked_delegate_models`.
4. Set the effort explicitly on each call.

## Send the task

Use `delegate_task` with `mode: "async"`. The prompt field is `task`, not `prompt`. Valid `role` values: `implementation`, `research`, `review`, `design`, `test`, `general`. Send all seats of one council in the same turn. Do not call the generic `council` skill in place of a tier council.

- A review seat is a fresh child with no builder history. Give it the diff, the spec, the State Table and the visual findings.
- A builder gets the locked spec, the Slice Contract, the State Table and its file list. Do not give it a size target.
- A write task runs in its own Git worktree with a file list. A child never runs `git push` or `git reset --hard`, deploys, starts a paid render, deletes files that it does not own, or writes to Jira, chat or a database. It returns a diff and test output.
- Each reply starts with `UNCOMPLETED_OR_REFUSED: none | <item + reason>` and `STUBS_OR_WORKAROUNDS: none | <file:line>`. A child that cannot do the work stops with `REFUSED:`. A refusal, a stub or a workaround is not a pass. If a model refuses harmless work, send the task to another role model from the registry.
- If your registry defines an escalation role, add this to its write brief. "Do NOT add unrequested features, refactor adjacent code, or touch files outside this list". Then have the `architect_t1_t2` model compare `git diff` with each numbered spec item.

## Parallel builds

Before opening parallel worktrees, verify that file lists and state owners are disjoint. If they overlap or the work is small, use one builder. Otherwise tell the user in one line, commit the shared base and start both worktrees from it. Give each builder a file table. One coordinator joins, reviews and pushes.

## Access per harness

| Harness | How |
|---|---|
| Codex | Call `orchestrator_capabilities` and `delegate_task` from the T3 MCP server. |
| Claude Code | Load both tools with `ToolSearch` (`select:mcp__t3-code__delegate_task,mcp__t3-code__orchestrator_capabilities`). A native `Agent` cannot run another provider. |
| Antigravity | If `delegate_task` is missing, use the bridge: `ELECTRON_RUN_AS_NODE=1 "$T3_ACP_MCP_NODE" ${T3_ACP_MCP_ENTRYPOINT:+"$T3_ACP_MCP_ENTRYPOINT"} acp-mcp-call delegate_task '<json>'`. Do not use `invoke_subagent` for a seat of another provider. |
| No T3 Code | Claude Code reads the panel from `~/.claude/rules/pstack-models.md` if present. Otherwise pick two distinct models. |

A delegated child never starts specialists or a council. It reports that the parent must do it.

## If a provider fails

`provider_failover` in the registry owns the rule. In short:

1. Confirm that the failed child stopped (`task_status`, then `t3_thread_read`).
2. Send the task to the next entry in `models.<key>.fallbacks`: same model, same effort. Do not ask first.
3. Use only fallbacks listed in your registry for the same model and effort.
4. Never run Claude through `antigravity`. Never change to another model family without the user's OK.
5. If no fallback is left, stop and report the blocker.

During an evaluation run, turn failover off. A fallback model makes the score invalid.
