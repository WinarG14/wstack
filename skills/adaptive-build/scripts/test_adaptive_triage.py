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
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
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


def registry_contract(module, registry, mode, tier, target):
    """Exercise the public recommendation, including rendered instructions."""
    overrides = registry["modes"][mode].get("overrides", {})
    role = f"review_t{tier}_council"
    council = registry["roles"][role]
    keys = overrides.get(role, council["models"])
    cap = council["max_rounds"]
    lenses, extras = [], []
    args = argparse.Namespace(repo=target, mode=mode, summary="", files=[],
                              no_git_diff=True, target="", base="", feature="", task_md="",
                              docs_repo="__offline_missing__", kind="bug" if tier == 2 else "feature",
                              failed_attempts=2 if tier == 3 else 0)
    errors = StringIO()
    with redirect_stderr(errors):
        result = module.recommend(args)
    review = result["review"]
    options = [registry["models"][k]["options"] for k in keys]
    efforts = [o.get("effort") or o.get("reasoningEffort") or o["thought_level"] for o in options]
    actual = (result["tier"], result["mode"], review["engine"], review["max_rounds"],
              [s["model"] for s in review["seats"]], [s["effort"] for s in review["seats"]],
              [s["lens"] for s in review["seats"] if "lens" in s], review["extras"], errors.getvalue())
    expected = (tier, mode, role, cap, keys, efforts, lenses, extras, "")
    rendered = " ".join(result["run"])
    labels = [registry["models"][key]["label"].replace(" (", " ").replace(")", "") for key in keys]
    if actual != expected or not all(x in rendered for x in labels + extras + [f"{cap} rounds"]):
        raise AssertionError((actual, expected, rendered))


def registry_rows(module):
    path = Path(module.ROLES_REGISTRY).expanduser()
    if not path.is_file():
        print("SKIP live registry contracts (registry absent)", file=sys.stderr)
        return
    registry = json.loads(path.read_text(encoding="utf-8"))
    for mode in ("optimum", "maximum"):
        if mode not in registry.get("modes", {}):
            print(f"SKIP live registry contracts ({mode} absent)", file=sys.stderr)
            continue
        for tier in (1, 2, 3):
            for target in ("other",):
                name = f"registry_{target}_{mode}_t{tier}"
                try:
                    registry_contract(module, registry, mode, tier, target)
                    yield dict(id=name, status="PASS")
                except Exception as exc:
                    yield dict(id=name, status="REGRESSION", error=repr(exc))


def portable_contract(module, tier, kind, mode):
    argv = [str(TARGET), "--no-git-diff", "--json", "--kind", kind, "--mode", mode,
            "--failed-attempts", "2" if tier == 3 else "0"]
    if kind == "review":
        argv.extend(["--files", "src/shared/format.ts"])
    output, errors = StringIO(), StringIO()
    with patch.object(sys, "argv", argv), redirect_stdout(output), redirect_stderr(errors):
        if module.main():
            raise AssertionError(errors.getvalue())
    data = json.loads(output.getvalue())
    seats = data["review"]["seats"]
    run, skip = " ".join(data["run"]), " ".join(data["skip"])
    if data["tier"] != tier or len(seats) != (2 if tier == 1 else 3):
        raise AssertionError((data["tier"], seats))
    if len({s["model"] for s in seats}) != len(seats) or not all(
            s["model"] and s["effort"] and s["label"] and s["label"] in run for s in seats):
        raise AssertionError(seats)
    if "references/tool-map.md 'If a skill is not installed'" not in run:
        raise AssertionError(run)
    if tier >= 2 and ("max 2 runs" not in skip or "max 2 retries" in skip):
        raise AssertionError(skip)
    if kind == "bug" and ("real payload/DOM check" not in run or "Layer 0" in run):
        raise AssertionError(run)
    warning = errors.getvalue()
    if mode == "maximum":
        if not all(term in warning for term in ("WARNING", "maximum", "model-roles.json", "optimum")):
            raise AssertionError(warning)
    elif warning:
        raise AssertionError(warning)


def portable_rows(module):
    for tier, kind, mode in ((1, "feature", "optimum"), (2, "bug", "optimum"),
                             (3, "feature", "optimum"), (2, "review", "maximum")):
        name = f"no_registry_{mode}_t{tier}"
        try:
            portable_contract(module, tier, kind, mode)
            yield dict(id=name, status="PASS")
        except Exception as exc:
            yield dict(id=name, status="REGRESSION", error=repr(exc))
    with patch.object(Path, "is_file", return_value=True), \
            patch.object(Path, "read_text", return_value='{"models": {}, "roles": {}}'), \
            redirect_stderr(StringIO()):
        rows = list(registry_rows(module))
    yield dict(id="minimal_no_modes", status="REGRESSION" if rows else "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    opts = parser.parse_args()

    start = perf_counter()
    rows = []
    # Resolve optional role, skill and docs probes against an empty temporary home.
    with TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, USERPROFILE=home, GEMINI_HOME=""), \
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

        rows.extend(portable_rows(module))
    rows.extend(registry_rows(module))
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
