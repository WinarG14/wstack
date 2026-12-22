#!/usr/bin/env python3
"""Price complete T3 Code child sessions from local Claude and Codex logs."""
import argparse
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import unquote

# Historical examples in United States dollars per million tokens. Never guess a model family.
DEFAULTS = {
    "gpt-4.1-2025-04-14": {"input": 2, "cached": 0.5, "output": 8},
    "claude-sonnet-4-20250514": {"input": 3, "cached": 0.3, "output": 15,
                                "write_5m": 3.75, "write_1h": 6},
}
NA = "n/a"


def tasks(db_path, prefix):
    """Read only delegation metadata, excluding prompts, results and account identifiers."""
    sql = """
        SELECT s.subagent_id, s.child_thread_id, s.driver, s.status, s.started_at, s.completed_at,
               coalesce(json_extract(s.payload_json,'$.modelSelection.model'),
                        json_extract(s.payload_json,'$.model')),
               json_extract(s.payload_json,'$.modelSelection.options'),
               json_extract(p.payload_json,'$.nativeThreadRef.nativeId')
        FROM orchestration_v2_projection_subagents AS s
        LEFT JOIN orchestration_v2_projection_provider_threads AS p ON p.thread_id = s.child_thread_id
        WHERE s.child_thread_id IS NOT NULL
        ORDER BY s.started_at, s.subagent_id
    """
    db = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    grouped = {}
    try:
        for key, child, driver, state, start, end, model, opts, native in db.execute(sql):
            request = unquote(key).rsplit(":delegate-task:", 1)[-1]
            if not request.startswith(prefix):
                continue
            options = json.loads(opts or "{}")
            if isinstance(options, list):
                options = {opt["id"]: opt.get("value") for opt in options}
            effort = next((options[k] for k in ("effort", "reasoningEffort", "thought_level")
                           if k in options), NA)
            seconds = NA
            if start and end:
                seconds = (datetime.fromisoformat(end.replace("Z", "+00:00")) -
                           datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()
            entry = grouped.setdefault(key, {
                "request": request, "child": child, "provider": driver, "state": state,
                "model": (model or NA).split("--")[-1], "effort": effort,
                "seconds": seconds, "sessions": set(),
            })
            entry["sessions"].add(native)
    finally:
        db.close()
    return list(grouped.values())


def index_logs(roots, ids):
    """Index filenames only. Never open unrelated conversations."""
    matches = defaultdict(set)
    for root in roots:
        for path in root.expanduser().rglob("*.jsonl"):
            name = path.stem
            if name not in ids and name.startswith("rollout-"):
                name = re.sub(r"^rollout-(?:\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d-)?", "", name)
            if name in ids:
                matches[name].add(path.resolve())
    return matches


def count(usage, key, default=None):
    value = usage.get(key, default)
    if type(value) is not int or value < 0:
        raise ValueError("missing or invalid " + key)
    return value


def claude_counts(usage):
    # Claude reports fresh input separately from reads and writes.
    writes = count(usage, "cache_creation_input_tokens", 0)
    detail = usage.get("cache_creation") or {}
    long = count(detail, "ephemeral_1h_input_tokens", 0)
    short = count(detail, "ephemeral_5m_input_tokens", 0)
    if long + short > writes:
        raise ValueError("cache write totals disagree")
    return {"input": count(usage, "input_tokens"), "cached": count(usage, "cache_read_input_tokens", 0),
            "output": count(usage, "output_tokens"), "write_5m": short, "write_1h": long,
            "write": writes - short - long}


def codex_counts(usage):
    # Cached reads are included in input. Reasoning tokens are already in output.
    cached = count(usage, "cached_input_tokens", 0)
    fresh = count(usage, "input_tokens") - cached
    if fresh < 0:
        raise ValueError("cached input exceeds total input")
    return {"input": fresh, "cached": cached, "output": count(usage, "output_tokens"),
            "write": count(usage, "cache_write_input_tokens", 0)}


def session_counts(path, native, driver):
    messages = {}
    totals = None
    increments = []
    models = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            kind = row.get("type")
            if driver == "claudeAgent":
                if row.get("sessionId", native) != native:
                    raise ValueError("session mismatch")
                if kind != "assistant" or row.get("isSidechain"):
                    continue
                msg = row.get("message") or {}
                if msg.get("model") == "<synthetic>":
                    continue
                key = msg.get("id") or row.get("requestId")
                if not key:
                    raise ValueError("missing message identifier")
                if msg.get("model"):
                    models.add(msg["model"])
                # Streamed content blocks repeat the final usage for the same message.
                messages[key] = msg.get("usage") or {}
                continue
            payload = row.get("payload") or {}
            if kind == "session_meta" and payload.get("id") != native:
                raise ValueError("session mismatch")
            if kind == "turn_context" and payload.get("model"):
                models.add(payload["model"])
            if kind != "event_msg" or payload.get("type") != "token_count":
                continue
            info = payload.get("info") or {}
            if not info:
                continue
            if info.get("total_token_usage"):
                current = codex_counts(info["total_token_usage"])
                if totals and any(current[k] < totals[k] for k in current):
                    raise ValueError("cumulative token counters reset")
                totals = current
                increments.clear()
            elif info.get("last_token_usage"):
                increments.append(codex_counts(info["last_token_usage"]))
    if len(models) > 1:
        raise ValueError("multiple serving models")
    if driver == "claudeAgent":
        parts = [claude_counts(u) for u in messages.values()]
    elif totals is not None:
        if increments:
            raise ValueError("incomplete cumulative totals")
        parts = [totals]
    else:
        parts = increments
    if not parts:
        raise ValueError("no local token counts")
    counts = {k: sum(p[k] for p in parts) for k in parts[0]}
    if not sum(counts.values()):
        raise ValueError("empty token counts")
    return counts, next(iter(models), None)


def price(counts, rates):
    if not isinstance(rates, dict):
        raise ValueError("no exact model rate card")
    total = Decimal(0)
    for key, n in counts.items():
        if not n:
            continue
        rate = rates.get(key, rates.get("write") if key.startswith("write_") else None)
        if rate is None:
            raise ValueError("missing rate for " + key)
        amount = Decimal(str(rate))
        if not amount.is_finite() or amount < 0:
            raise ValueError("invalid rate for " + key)
        total += n * amount
    return format(total / 1_000_000, "f")


def extract(rows, logs, cards):
    for row in rows:
        sessions = row.pop("sessions")
        row.update(tokens=NA, usd=NA, reason="")
        try:
            if row["provider"] not in ("claudeAgent", "codex"):
                raise ValueError("unsupported provider, no verified local counts")
            if row["state"] != "completed":
                raise ValueError("task not completed")
            if len(sessions) != 1 or None in sessions:
                raise ValueError("missing or ambiguous native session")
            native = next(iter(sessions))
            row["native_id"] = native
            if len(logs[native]) != 1:
                raise ValueError("missing or ambiguous session log")
            counts, served = session_counts(next(iter(logs[native])), native, row["provider"])
            row["tokens"] = counts
            row["served_model"] = served.split("--")[-1] if served else NA
            row["priced_model"] = row["served_model"] if served else row["model"]
            row["usd"] = price(counts, cards.get(row["priced_model"]))
            if not served:
                row["reason"] = "requested model only, verify before ranking"
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError, TypeError, InvalidOperation):
            row["reason"] = "unreadable log or invalid rate"
        except ValueError as error:
            row["reason"] = str(error)
    return rows


def summarize(rows):
    table = [["Request", "Model", "Effort", "Seconds", "Tokens", "USD", "Note"]]
    for row in rows:
        tokens = row["tokens"]
        table.append([row["request"], row.get("priced_model", row["model"]), str(row["effort"]),
                      str(row["seconds"]), str(sum(tokens.values())) if tokens != NA else NA,
                      row["usd"], row["reason"]])
    widths = [max(map(len, column)) for column in zip(*table)]
    for line in table:
        print("  ".join(cell.rjust(w) if i in (3, 4, 5) else cell.ljust(w)
                        for i, (cell, w) in enumerate(zip(line, widths))).rstrip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True, help="Literal clientRequestId prefix, case-sensitive")
    parser.add_argument("--db", type=Path, default=Path.home()/".t3/userdata/statev2.sqlite",
                        help="Read-only T3 Code database (default ~/.t3/userdata/statev2.sqlite)")
    parser.add_argument("--rates", type=Path, help="Exact model to USD per million tokens, replaces examples")
    parser.add_argument("--logs", action="append", type=Path, help="Override log roots, repeat as needed")
    parser.add_argument("--out", type=Path, required=True, help="New local JSON output file")
    args = parser.parse_args()
    if not args.prefix.strip():
        parser.error("Use a nonempty prefix unique to this study")
    home = Path.home()
    roots = args.logs or [*home.glob(".claude*/projects"), home/".codex/sessions",
                          home/".t3/userdata/providers"]
    try:
        cards = json.loads(args.rates.read_text(encoding="utf-8"), parse_float=Decimal) if args.rates else DEFAULTS
        if not isinstance(cards, dict):
            parser.error("Expected a rate card keyed by exact model name")
        rows = tasks(args.db.expanduser(), args.prefix)
        if not rows:
            parser.error("No matching delegated tasks")
        ids = {sid for row in rows for sid in row["sessions"] if sid}
        extract(rows, index_logs(roots, ids), cards)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as output:
            json.dump(rows, output, indent=2)
            output.write("\n")
        summarize(rows)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
