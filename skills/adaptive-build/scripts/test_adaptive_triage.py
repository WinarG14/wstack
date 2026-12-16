#!/usr/bin/env python3
"""Offline, zero-cost contract checks for adaptive_triage.recommend().

Runs generic synthetic cases (contract, edge, realtime game and known-defect)
against the sibling adaptive_triage.py. No network, no model calls, no files
written. Exit code 0 means zero regressions.

Status per case:
  PASS          observed result equals the expected result
  KNOWN_DEFECT  observed tier equals the recorded known (wrong) tier
  FIXED         a known defect now returns the expected result
  REGRESSION    anything else (the script exits 1)
"""
import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TARGET = HERE / "adaptive_triage.py"


def load():
    spec = importlib.util.spec_from_file_location("adaptive_triage", TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def case(name, tier, summary="", *, files=(), kind="feature", failed=0, target="",
         game=None, known=None):
    expected = {"tier": tier}
    if game is not None:
        expected["game"] = game
    return dict(id=name, expected=expected, known_tier=known,
                inputs=dict(summary=summary, files=list(files), kind=kind,
                            failed_attempts=failed, target=target))


def pages(n):
    return [f"src/profile/Label{i}.tsx" for i in range(n)]


CONTRACT = [
    case("isolated", 1, "Align a label", files=pages(1), game=False),
    case("shared", 2, files=["src/shared/format.ts"]),
    case("boundary", 2, files=["src/profile/schema.ts"]),
    case("contract", 2, "Accept a new API payload"),
    case("auth", 2, "Add a login permission check"),
    case("async", 2, "Fix websocket reconnect loses messages"),
    case("hotfix", 2, kind="hotfix"),
    case("security", 3, "Run a security audit"),
    case("migration", 3, "Plan the data migration"),
    case("security_migration", 3, "Security migration for auth middleware"),
    case("state", 3, "Map the order state machine"),
    case("game_loop", 1, "Tune the physics tick in the game loop", game=True),
    case("shader", 1, files=["src/scene/sky.glsl"], game=True),
    case("ordinary_chart", 1, "Adjust chart labels", game=False),
    case("readme", 1, "Document the architecture in README", known=3),
    case("poll", 2, "Poll job status every 5 seconds", known=1),
    case("localized", 2, "修复线上问题 模型选择", known=1),
]
EDGES = [
    case("first_attempt", 1, failed=1),
    case("second_attempt", 3, failed=2),
    case("third_attempt", 3, failed=3),
    *[case(f"files_{n}", tier, files=pages(n)) for n, tier in [(4, 1), (5, 2), (14, 2), (15, 3)]],
]


def check(module, test, home):
    args = argparse.Namespace(**test["inputs"], repo=None, no_git_diff=True,
                              docs_repo=home, base="", feature="", task_md="")
    result = module.recommend(args)
    observed = {"tier": result["tier"]}
    if "game" in test["expected"]:
        observed["game"] = result["is_realtime_game"]
    known = test["known_tier"]
    if observed == test["expected"]:
        status = "FIXED" if known is not None else "PASS"
    elif known is not None and observed == {**test["expected"], "tier": known}:
        status = "KNOWN_DEFECT"
    else:
        status = "REGRESSION"
    return dict(**test, observed=observed, status=status, reasons=result["reasons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    opts = parser.parse_args()

    start = perf_counter()
    rows = []
    # Resolve optional role, skill and docs probes against an empty temporary home.
    with TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, GEMINI_HOME=""), \
            patch.object(sys, "dont_write_bytecode", True):
        module = load()
        for test in CONTRACT + EDGES:
            try:
                row = check(module, test, home)
            except Exception as exc:
                row = dict(**test, status="REGRESSION", error=repr(exc))
            rows.append(row)
            if row["status"] == "REGRESSION":
                print("REGRESSION", json.dumps(row, ensure_ascii=False))

    counts = Counter(row["status"] for row in rows)
    elapsed = perf_counter() - start
    if opts.json:
        print(json.dumps(dict(total=len(rows), counts=counts, cases=rows),
                         ensure_ascii=False, indent=2))
    print(f"adaptive_triage: {len(rows)} cases | PASS {counts['PASS']} "
          f"| KNOWN_DEFECT {counts['KNOWN_DEFECT']} | FIXED {counts['FIXED']} "
          f"| REGRESSION {counts['REGRESSION']} | {elapsed:.3f}s | $0")
    return int(counts["REGRESSION"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
