#!/usr/bin/env python3
"""Project-agnostic deterministic Change Impact Analysis (CIA) and 3-Tier triage router.

Zero-token classifier for ANY git repository (FE, BE, Full-Stack, CLI, Game / Real-Time Simulation, scripts).
Computes risk from real diff size, module/directory spread, git-grep caller fan-out,
boundary/contract patterns (API, DB, migrations, auth, config), async/concurrency
primitives, UI files, real-time/game signals, and pre-coding prompt signals.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

UI_EXTS = {".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss", ".less"}
CODE_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".py", ".go", ".rs",
    ".java", ".kt", ".rb", ".php", ".cs", ".swift", ".c", ".cpp", ".h", ".sql",
}
GAME_ASSET_EXTS = {".glsl", ".wgsl", ".vert", ".frag", ".glb", ".gltf", ".gd", ".tscn", ".tres", ".unity", ".prefab"}
GAME_JS_EXTS = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".mts", ".html", ".vue", ".svelte"} | GAME_ASSET_EXTS
GAME_NPM_PACKAGES = {
    "three", "@react-three/fiber", "babylonjs", "@babylonjs/core",
    "phaser", "pixi.js", "pixijs", "playcanvas", "excalibur",
    "kaplay", "kaboom", "matter-js", "cannon-es",
    "@dimforge/rapier2d", "@dimforge/rapier3d",
}
GAME_PY_PACKAGES = {"pygame", "pygame-ce", "arcade", "panda3d"}
GAME_RUST_PACKAGES = {"bevy", "macroquad", "ggez", "fyrox"}
ALL_REPO_MANIFESTS = (
    "package.json", "Cargo.toml", "pyproject.toml", "requirements.txt",
    "go.mod", "pom.xml", "build.gradle", "build.gradle.kts",
    "Gemfile", "composer.json", "project.godot",
)
GAME_IMPORT_RE = re.compile(
    r"""(?:from\s+['"](?:(?:three|babylonjs|phaser|pixi\.js|pixijs|playcanvas|excalibur|kaplay|kaboom|cannon-es|matter-js)(?:/[^'"]*)?|(?:@react-three|@babylonjs)/[^'"]+|@dimforge/rapier(?:2d|3d)(?:/[^'"]*)?)['"]"""
    r"""|require\(\s*['"](?:(?:three|babylonjs|phaser|pixi\.js|pixijs|playcanvas|excalibur|kaplay|kaboom|cannon-es|matter-js)(?:/[^'"]*)?|(?:@react-three|@babylonjs)/[^'"]+|@dimforge/rapier(?:2d|3d)(?:/[^'"]*)?)['"]\s*\)"""
    r"""|^\s*(?:import|from)\s+(?:pygame|arcade|panda3d)\b"""
    r"""|\buse\s+(?:bevy|macroquad|ggez|fyrox)::"""
    r"""|^\s*using\s+(?:UnityEngine|Godot)\b)""",
    re.M,
)
WEBGL_API_RE = re.compile(
    r"""\b(?:new\s+THREE\.WebGLRenderer|getContext\(\s*['"]webgl2?['"]|navigator\.gpu\.requestAdapter|new\s+Phaser\.Game|new\s+PIXI\.Application|new\s+BABYLON\.Engine)\b"""
)
GAME_SUMMARY_RE = re.compile(
    r"\b(three\.?js|webgl|webgpu|game loop|ragdoll|shader|3d scene|hitbox|"
    r"physics tick|fps benchmark|frame[- ]?time|multiplayer duel|phaser|babylon|pixi|godot|"
    r"unity(?:3d|\s+(?:engine|scene|prefab|script|editor|game))|bevy|pygame)\b",
    re.I,
)
SHARED_DIR_MARKERS = (
    "/shared/", "/common/", "/lib/", "/core/", "/utils/", "/helpers/",
    "/hooks/", "/stores/", "/components/ui/", "/api/", "/client/", "/pkg/",
    "/internal/", "/middleware/", "/models/", "/schemas/",
)
BOUNDARY_PATH_RE = re.compile(
    r"(migration|schema|prisma|openapi|swagger|proto|graphql|auth|rbac|permission|"
    r"billing|payment|checkout|routes?|controllers?|handlers?|api/|endpoints?|"
    r"config|settings|\.env|dockerfile|terraform|helm|k8s)",
    re.I,
)
BE_PATH_MARKERS = (
    "/server", "/backend", "/api/", "/routes/", "/controllers/", "/handlers/",
    "/services/", "/db/", "/prisma/", "server.js", "server.ts", "server.mjs",
    "server.cjs", "server.mts", "app.py",
)
ASYNC_CONCURRENCY_RE = re.compile(
    r"\b(setInterval|setTimeout|visibilitychange|document\.hidden|EventSource|"
    r"WebSocket|AbortController|Promise\.(?:all|race|allSettled)|mutex|Mutex|"
    r"sync\.WaitGroup|asyncio\.(?:gather|create_task|Lock)|threading\.Lock|"
    r"BroadcastChannel|transaction|BEGIN\s+TRANSACTION|FOR\s+UPDATE|optimistic|"
    r"debounce|throttle)\b"
)
DELIVERABLE_RE = re.compile(r"\b(pdf|slides?|pptx|deck|html report|visual layout)\b", re.I)
GAME_UI_RE = re.compile(r"\b(canvas|hud|webgl|webgpu|shader|render(?:er|ing)?|menus?)\b", re.I)
UI_SUMMARY_RE = re.compile(
    r"\b(ui|ux|page|screen|button|form|table|panel|sidebar|header|footer|modal|"
    r"dialog|layout|responsive|mobile|dashboard|css|style|theme|visual|tooltip|"
    r"badge|filter|dropdown|frontend|front-end)\b",
    re.I,
)
BE_SUMMARY_RE = re.compile(
    r"\b(backend|back-end|server|api|endpoint|database|db|sql|migration|"
    r"webhook|worker|queue|cron|service|rpc|graphql|rest)\b",
    re.I,
)
# (dim_key, pattern, label)
TIER2_SUMMARY_SIGNALS: List[Tuple[str, str, str]] = [
    ("hotfix", r"\b(hotfix|live issue|live bug|production|prod bug|incident|outage)\b", "Production bug / hotfix"),
    ("boundary", r"\b(api|endpoint|contract|schema|migration|database|db|sql|payload|mock|404)\b", "API / data contract boundary"),
    ("auth_money", r"\b(auth|login|oauth|token|permission|rbac|security|billing|payment|money|settlement|ledger|refund|payout)\b", "Auth / security / billing boundary"),
    ("shared", r"\b(shared|common|core|refactor callers|across pages|multiple screens)\b", "Shared component or multi-caller scope"),
    ("async", r"\b(race|async|polling|timer|websocket|stream|reload|optimistic|concurrent)\b", "Async / timing / state coordination"),
    ("ui_complex", r"\b(redesign|multi-?screen|multi-?page|multi-?state|dashboard)\b", "Multi-screen or complex UI surface"),
]
TIER3_SUMMARY_SIGNALS: List[Tuple[str, str]] = [
    (r"\b(multi-?pr|rewrite|overhaul|architecture|migration|stacked|orchestrat)\b", "Multi-PR or architectural rewrite"),
    (r"\b(state machine|race condition|distributed|multi-?tab|concurrency|deadlock)\b", "Complex state machine or concurrency"),
    (
        r"\b(security audit|cryptography|data migration|zero-?downtime|"
        r"money\s+(?:transfer|settlement|calculation|ledger|payout)|"
        r"settlement|ledger|payout|billing\s+(?:logic|engine|calculation)|"
        r"auth\s+(?:flow|middleware|policy|token\s+validation))\b",
        "High-stakes security, money, or data migration path",
    ),
]


# Model roles: read ~/.ai-skills/model-roles.json if present, else these portable defaults.
ROLES_REGISTRY = "~/.ai-skills/model-roles.json"
_DEFAULT_ROLE_LABELS: Dict = {
    "explore": "GPT-6.3-Astra High + Gemini 4 Neon High",
    "architect": "Gemini 4 Neon High",
    "architect_t3": "Gemini 4 Neon High + Claude Opus 5.6 High",
    "be": "GPT-6.3-Astra High",
    "fe": "Claude Opus 5.6 High",
    "source": "built-in defaults",
}


def _seat(reg, key):
    model = reg["models"][key]
    label = model["label"]
    if not isinstance(label, str) or not label.strip():
        raise ValueError("missing model label")
    options = model.get("options", {})
    effort = next((options[k] for k in ("reasoningEffort", "thought_level", "effort") if k in options), None)
    if effort and not isinstance(effort, str):
        raise ValueError("invalid effort")
    name = re.sub(r" [(](?:x?high|persistent|medium|low)[)]$", "", label.strip(), flags=re.I) if effort else label
    display = {"xhigh": "xHigh"}.get(effort, str(effort).capitalize())
    return {"model": key, "effort": effort, "label": f"{name} {display}" if effort else name}


def _default_councils():
    models = {
        "astra_high": "GPT-6.3-Astra",
        "neon_high": "Gemini 4 Neon",
        "opus_high": "Claude Opus 5.6",
    }
    defaults = {"models": {key: {"label": label, "options": {"effort": "high"}}
                           for key, label in models.items()}}
    order = list(models)
    for field, keys, rounds in (("t1", order[:2], 2), ("t2", order, 2), ("t3", order[::-1], 3)):
        seats = [_seat(defaults, key) for key in keys]
        _DEFAULT_ROLE_LABELS[field] = " + ".join(seat["label"] for seat in seats)
        _DEFAULT_ROLE_LABELS[field + "_n"] = len(seats)
        _DEFAULT_ROLE_LABELS[field + "_rounds"] = rounds
        _DEFAULT_ROLE_LABELS[field + "_seats"] = seats


_default_councils()


def _load_role_labels(mode="optimum") -> Dict:
    """Keep valid role edits when one label or round limit is broken."""
    path = Path(os.path.expanduser(ROLES_REGISTRY))
    out = dict(_DEFAULT_ROLE_LABELS)
    try:
        reg = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(reg, dict) or not all(isinstance(reg.get(k), dict) for k in ("roles", "models")):
            raise ValueError("expected models and roles objects")
    except FileNotFoundError:
        if mode == "maximum":
            print(f"WARNING: --mode maximum requires {path}. Using built-in optimum defaults.",
                  file=sys.stderr)
        return out
    except (OSError, ValueError) as exc:
        print(f"WARNING: {path}: {exc}. Using built-in defaults.", file=sys.stderr)
        return out

    fields = {"be": "coder_default", "fe": "coder_fe_and_deliverables", "explore": "explore_rca",
              "architect": "architect_t1_t2", "architect_t3": "architect_t3",
              "t1": "review_t1_council", "t2": "review_t2_council", "t3": "review_t3_council"}
    modes = reg.get("modes", {})
    config = modes.get(mode, {}) if isinstance(modes, dict) else {}
    overrides = config.get("overrides", {}) if isinstance(config, dict) else None
    invalid = []
    if not isinstance(overrides, dict) or (mode == "maximum" and not config):
        invalid.append(f"modes.{mode}.overrides")
        overrides = {}
    out["registry"] = reg
    out["overrides"] = overrides
    for field, name in fields.items():
        role = reg["roles"].get(name)
        if not isinstance(role, dict):
            invalid.append(name)
            continue
        keys = overrides.get(name, role.get("models"))
        try:
            if not isinstance(keys, list) or not keys or not all(isinstance(k, str) and k.strip() for k in keys):
                raise ValueError
            minimum = 3 if field in ("t2", "t3") else 2 if field in ("explore", "architect_t3", "t1") else 1
            if len(set(keys)) != len(keys) or len(keys) < minimum:
                raise ValueError
            seats = [_seat(reg, key) for key in keys]
            out[field] = " + ".join(seat["label"] for seat in seats)
            if field + "_n" in out:
                out[field + "_n"] = len(seats)
                out[field + "_seats"] = seats
        except (KeyError, TypeError, ValueError, AttributeError):
            invalid.append(name + ".models/label")
        if field + "_rounds" in out:
            rounds = role.get("max_rounds")
            if type(rounds) is int and rounds > 0:
                out[field + "_rounds"] = rounds
            else:
                invalid.append(name + ".max_rounds")
    out["source"] = str(path)
    if invalid:
        print(f"WARNING: {path}: using built-in defaults for invalid {', '.join(invalid)}", file=sys.stderr)
        out["source"] += " + built-in defaults"
    return out


def _council(roles, tier):
    field = f"t{tier}"
    return {"engine": f"review_{field}_council", "seats": [dict(seat) for seat in roles[field + "_seats"]],
            "max_rounds": roles[field + "_rounds"], "extras": []}


def run_git(repo: Path, args: List[str]) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return proc.returncode, proc.stdout.rstrip("\r\n")
    except Exception as exc:
        return 2, str(exc)


EXPECTED_SKILLS = ("ponytail", "ponytail-review", "sol-loop", "council")
PSTACK_PROBES = ("how", "blast-radius")


def skill_search_roots() -> Tuple[List[Path], List[Path]]:
    home = Path.home()
    skill_roots: List[Path] = []
    plugin_roots: List[Path] = []
    gemini_home = os.environ.get("GEMINI_HOME", "").strip()
    if gemini_home:
        gh = Path(gemini_home).expanduser()
        skill_roots.append(gh / "config/skills")
        plugin_roots.append(gh / "config/plugins")
    skill_roots.extend([
        home / ".gemini/config/skills",
        home / ".claude/skills",
        home / ".codex/skills",
        home / ".agents/skills",
    ])
    plugin_roots.extend([
        home / ".gemini/config/plugins",
        home / ".claude/plugins",
    ])
    # Preserve order while deduplicating resolved/raw paths.
    seen_s: Set[str] = set()
    uniq_s: List[Path] = []
    for p in skill_roots:
        key = str(p)
        if key not in seen_s:
            seen_s.add(key)
            uniq_s.append(p)
    seen_p: Set[str] = set()
    uniq_p: List[Path] = []
    for p in plugin_roots:
        key = str(p)
        if key not in seen_p:
            seen_p.add(key)
            uniq_p.append(p)
    return uniq_s, uniq_p


def _has_disable_model_invocation(skill_md: Path) -> bool:
    try:
        head = skill_md.read_text(errors="ignore")[:800]
    except OSError:
        return False
    return bool(re.search(r"^\s*disable-model-invocation:\s*true\s*$", head, re.M | re.I))


def inspect_skills() -> Tuple[List[str], List[str]]:
    """Best-effort, zero-token check for companion SKILL.md files across Claude, Codex, and Antigravity."""
    skill_roots, plugin_roots = skill_search_roots()
    missing: List[str] = []
    notes: List[str] = []

    for s in EXPECTED_SKILLS:
        if not any((root / s / "SKILL.md").is_file() for root in skill_roots):
            missing.append(s)

    pstack_claude_files: List[Path] = []
    missing_pstack_probes: List[str] = []
    for probe in PSTACK_PROBES:
        found = [root / probe / "SKILL.md" for root in skill_roots if (root / probe / "SKILL.md").is_file()]
        for proot in plugin_roots:
            if not proot.is_dir():
                continue
            for pat in (
                f"pstack/skills/{probe}/SKILL.md",
                f"*/pstack/skills/{probe}/SKILL.md",
                f"*/*/pstack/skills/{probe}/SKILL.md",
                f"*/*/pstack/*/skills/{probe}/SKILL.md",
            ):
                found.extend(p for p in proot.glob(pat) if p.is_file())
        if not found:
            missing_pstack_probes.append(probe)
        else:
            pstack_claude_files.extend(p for p in found if ".claude/plugins" in str(p))

    if len(missing_pstack_probes) == len(PSTACK_PROBES):
        missing.append("pstack")
    else:
        for probe in missing_pstack_probes:
            missing.append(f"pstack:{probe}")

    disabled_claude = [p for p in pstack_claude_files if _has_disable_model_invocation(p)]
    if disabled_claude:
        skills_dir = str(disabled_claude[0].parent.parent)
        notes.append(
            f"pstack (Claude plugin sets disable-model-invocation: true -> Read {skills_dir}/<name>/SKILL.md directly instead of calling the Skill tool)"
        )

    return missing, notes


def is_test_or_doc(path: str) -> bool:
    low = path.lower().replace("\\", "/")
    name = Path(low).name
    return (
        ".test." in name
        or ".spec." in name
        or "_test." in name
        or name.startswith("test_")
        or "/__tests__/" in f"/{low}"
        or "/tests/" in f"/{low}"
        or low.startswith(("tests/", "test/", "e2e/", "docs/"))
        or low.endswith((".md", ".txt", ".lock", ".png", ".jpg", ".svg"))
    )


def module_bucket(rel_path: str) -> str:
    parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
    if not parts:
        return "root"
    if parts[0] in ("src", "app", "packages", "apps", "services", "internal", "pkg") and len(parts) >= 3:
        return "/".join(parts[:2])
    return parts[0] if len(parts) > 1 else "root"


def is_shared_file(path: str) -> bool:
    norm = "/" + path.replace("\\", "/").lstrip("/")
    return any(m in norm for m in SHARED_DIR_MARKERS) and not is_test_or_doc(path)


def detect_default_base(repo: Path, explicit_base: str) -> str:
    if explicit_base:
        if run_git(repo, ["rev-parse", "--verify", "-q", f"{explicit_base}^{{commit}}"])[0] == 0:
            return explicit_base
        raise ValueError(f'Explicit --base ref "{explicit_base}" does not exist in {repo}')
    for cand in ("origin/main", "origin/master", "main", "master"):
        if run_git(repo, ["rev-parse", "--verify", "-q", f"{cand}^{{commit}}"])[0] == 0:
            return cand
    return ""


def resolve_git_scope(repo: Path) -> Tuple[Path, str]:
    """Return (git_root, subdir_prefix) so subdirectory --repo scopes cleanly without mixing path bases."""
    rc, top = run_git(repo, ["rev-parse", "--show-toplevel"])
    if rc != 0 or not top.strip():
        return repo, ""
    git_root = Path(top.strip()).resolve()
    try:
        rel = repo.resolve().relative_to(git_root)
        prefix = "" if str(rel) == "." else rel.as_posix().rstrip("/") + "/"
    except ValueError:
        prefix = ""
    return git_root, prefix


def _normalize_git_path(path: str) -> str:
    norm = path.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _in_subdir(path: str, prefix: str) -> str | None:
    """Preserve git-root-relative path (including leading dotfiles and parent dir markers) while filtering to prefix."""
    norm = _normalize_git_path(path)
    if not prefix:
        return norm
    if norm.startswith(prefix):
        return norm
    return None


def get_changed_files(
    repo: Path,
    git_root: Path,
    subdir_prefix: str,
    base_ref: str,
    review_whole_repo: bool = False,
) -> Tuple[List[str], str, bool]:
    merge_base = ""
    if base_ref:
        rc, out = run_git(git_root, ["merge-base", "HEAD", base_ref])
        if rc == 0 and out.strip():
            merge_base = out.strip()
    files: Set[str] = set()
    if merge_base:
        diff_args = ["diff", "--name-only", "-z", f"{merge_base}...HEAD"]
        if subdir_prefix:
            diff_args.extend(["--", subdir_prefix.rstrip("/")])
        rc, diff_out = run_git(git_root, diff_args)
        if rc == 0 and diff_out:
            for p in diff_out.split("\0"):
                if not p:
                    continue
                kept = _in_subdir(p, subdir_prefix)
                if kept:
                    files.add(kept)
    status_args = ["status", "--porcelain", "-z", "--untracked-files=all"]
    if subdir_prefix:
        status_args.extend(["--", subdir_prefix.rstrip("/")])
    rc_st, st_out = run_git(git_root, status_args)
    if rc_st == 0 and st_out:
        entries = st_out.split("\0")
        i = 0
        while i < len(entries):
            entry = entries[i]
            i += 1
            if len(entry) < 4:
                continue
            kept = _in_subdir(entry[3:], subdir_prefix)
            if kept:
                files.add(kept)
            if entry[0] in "RC":  # rename/copy: next entry is the old path
                i += 1

    scope_incomplete = False
    # Review mode on a clean tree with no branch diff: inspect a small repo's tracked files
    if not files and review_whole_repo and repo.is_dir():
        ls_args = ["ls-files", "-z"]
        if subdir_prefix:
            ls_args.extend(["--", subdir_prefix.rstrip("/")])
        rc_ls, ls_out = run_git(git_root, ls_args)
        if rc_ls == 0 and ls_out:
            tracked = [_normalize_git_path(p) for p in ls_out.split("\0") if p]
            if len(tracked) <= 40:
                files.update(tracked)
            else:
                scope_incomplete = True
    return sorted(files), merge_base, scope_incomplete


def scan_caller_fanout(repo: Path, candidate_files: List[str], subdir_prefix: str = "") -> Dict[str, List[str]]:
    def scoped_bucket(path: str) -> str:
        rel = path[len(subdir_prefix):] if (subdir_prefix and path.startswith(subdir_prefix)) else path
        return module_bucket(rel)

    fanout: Dict[str, List[str]] = {}
    for f in candidate_files[:20]:
        p = Path(f)
        if p.suffix.lower() not in CODE_EXTS:
            continue
        stem = p.stem if p.stem not in ("index", "__init__", "main", "mod", "app", "server") else p.parent.name
        if not stem or len(stem) < 4:
            continue
        rc, out = run_git(repo, ["grep", "-z", "-l", "-F", stem])
        if rc != 0 or not out:
            continue
        own_mod = scoped_bucket(f)
        caller_mods: Set[str] = set()
        for hit in out.split("\0"):
            if not hit or hit == f or is_test_or_doc(hit) or Path(hit).suffix.lower() not in (CODE_EXTS | UI_EXTS):
                continue
            if scoped_bucket(hit) != own_mod:
                caller_mods.add(scoped_bucket(hit))
        if len(caller_mods) >= 2:
            fanout[f] = sorted(caller_mods)
    return fanout


def is_doc_only_file(path: str) -> bool:
    low = path.lower().replace("\\", "/")
    name = Path(low).name
    if name == "requirements.txt":
        return False
    return low.startswith("docs/") or low.endswith((".md", ".txt", ".lock", ".png", ".jpg", ".svg"))


def _has_project_manifest(directory: Path) -> bool:
    return any((directory / m).exists() for m in ALL_REPO_MANIFESTS) or (
        (directory / "Assets").is_dir() and (directory / "ProjectSettings").is_dir()
    )


def _scope_roots(repo: Path | None, git_root: Path | None) -> List[Path]:
    """Walk upward from repo to git_root and stop at the nearest sub-package manifest to prevent monorepo leakage."""
    if repo is None:
        return [git_root] if git_root is not None else []
    cur = repo.resolve()
    stop = git_root.resolve() if git_root is not None else cur
    visited: List[Path] = []
    while True:
        visited.append(cur)
        if _has_project_manifest(cur):
            return [cur]
        if cur == stop or cur.parent == cur:
            break
        cur = cur.parent
    return visited


def _collect_cargo_table_deps(tbl: object, out: Set[str]) -> None:
    if not isinstance(tbl, dict):
        return
    for key, val in tbl.items():
        out.add(key.lower())
        if isinstance(val, dict) and isinstance(val.get("package"), str):
            out.add(val["package"].lower())


def _extract_toml_cargo_deps(txt: str) -> Set[str]:
    if tomllib is not None:
        try:
            data = tomllib.loads(txt)
        except Exception:
            data = None
        if isinstance(data, dict):
            names: Set[str] = set()
            for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
                _collect_cargo_table_deps(data.get(sec), names)
            ws = data.get("workspace")
            if isinstance(ws, dict):
                _collect_cargo_table_deps(ws.get("dependencies"), names)
            targets = data.get("target")
            if isinstance(targets, dict):
                for tval in targets.values():
                    if isinstance(tval, dict):
                        for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
                            _collect_cargo_table_deps(tval.get(sec), names)
            return names & GAME_RUST_PACKAGES
    # Fallback for Python < 3.11: only inspect dependency sections
    hits: Set[str] = set()
    in_deps = False
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("["):
            sec_low = s.lower()
            for pkg in GAME_RUST_PACKAGES:
                if re.match(rf"^\[(?:workspace\.|dev-|build-)?dependencies\.{re.escape(pkg)}\]", sec_low):
                    hits.add(pkg)
            in_deps = "dependencies" in sec_low
            continue
        if in_deps:
            for pkg in GAME_RUST_PACKAGES:
                if re.match(rf"^{re.escape(pkg)}(?:\s*=|\.)", s) or re.search(rf"""package\s*=\s*["']{re.escape(pkg)}["']""", s):
                    hits.add(pkg)
    return hits


def _pep508_name(spec: str) -> str:
    m = re.match(r"^\s*([A-Za-z0-9_.-]+)", spec)
    return m.group(1).lower().replace("_", "-") if m else ""


def _extract_pyproject_game_deps(txt: str) -> Set[str]:
    if tomllib is not None:
        try:
            data = tomllib.loads(txt)
        except Exception:
            data = None
        if isinstance(data, dict):
            names: Set[str] = set()
            proj = data.get("project")
            if isinstance(proj, dict):
                deps = proj.get("dependencies")
                if isinstance(deps, list):
                    names.update(_pep508_name(x) for x in deps if isinstance(x, str))
                opt = proj.get("optional-dependencies")
                if isinstance(opt, dict):
                    for lst in opt.values():
                        if isinstance(lst, list):
                            names.update(_pep508_name(x) for x in lst if isinstance(x, str))
            dep_groups = data.get("dependency-groups")
            if isinstance(dep_groups, dict):
                for lst in dep_groups.values():
                    if isinstance(lst, list):
                        names.update(_pep508_name(x) for x in lst if isinstance(x, str))
            poetry = data.get("tool", {}).get("poetry") if isinstance(data.get("tool"), dict) else None
            if isinstance(poetry, dict):
                for key in ("dependencies", "dev-dependencies"):
                    tbl = poetry.get(key)
                    if isinstance(tbl, dict):
                        names.update(k.lower().replace("_", "-") for k in tbl)
                groups = poetry.get("group")
                if isinstance(groups, dict):
                    for gval in groups.values():
                        if isinstance(gval, dict) and isinstance(gval.get("dependencies"), dict):
                            names.update(k.lower().replace("_", "-") for k in gval["dependencies"])
            return names & GAME_PY_PACKAGES
    # Fallback for Python < 3.11: only match dependency-style assignments inside dependency blocks
    hits: Set[str] = set()
    in_deps = False
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("["):
            in_deps = "dependencies" in s.lower()
            continue
        if re.match(r"^dependencies\s*=", s, re.I):
            in_deps = True
        if in_deps:
            for pkg in GAME_PY_PACKAGES:
                if re.search(rf"""(?:^|["']){re.escape(pkg)}(?:[\s"'\[\]><=!~;,]|$)""", s, re.I):
                    hits.add(pkg)
            if s.endswith("]"):
                in_deps = False
    return hits


def detect_repo_game_signals(
    repo: Path | None,
    git_root: Path | None,
    touched_exts: Set[str],
    touched_names: Set[str],
    check_repo_level: bool,
) -> List[str]:
    signals: List[str] = []
    roots = _scope_roots(repo, git_root)

    # 1. JS/TS package.json
    if check_repo_level or bool(touched_exts & GAME_JS_EXTS) or ("package.json" in touched_names):
        for root in roots:
            pkg = root / "package.json"
            if not pkg.is_file():
                continue
            try:
                data = json.loads(pkg.read_text(errors="ignore"))
            except (OSError, json.JSONDecodeError):
                break
            if isinstance(data, dict):
                hits: Set[str] = set()
                for section in ("dependencies", "devDependencies", "peerDependencies"):
                    deps = data.get(section)
                    if isinstance(deps, dict):
                        for name in deps:
                            if name in GAME_NPM_PACKAGES:
                                hits.add(name)
                if hits:
                    signals.append(f"package.json engine dep: {', '.join(sorted(hits))}")
            break

    # 2. Rust Cargo.toml (Bevy, etc.)
    if check_repo_level or (".rs" in touched_exts) or ("cargo.toml" in touched_names):
        for root in roots:
            fp = root / "Cargo.toml"
            if not fp.is_file():
                continue
            try:
                hits_rs = sorted(_extract_toml_cargo_deps(fp.read_text(errors="ignore")))
            except OSError:
                break
            if hits_rs:
                signals.append(f"Cargo.toml engine dep: {', '.join(hits_rs)}")
            break

    # 3. Python pyproject.toml / requirements.txt (Pygame, Arcade, Panda3D)
    if check_repo_level or (".py" in touched_exts) or bool(touched_names & {"pyproject.toml", "requirements.txt"}):
        for root in roots:
            py_proj = root / "pyproject.toml"
            req_txt = root / "requirements.txt"
            if not py_proj.is_file() and not req_txt.is_file():
                continue
            hits_py: Set[str] = set()
            if py_proj.is_file():
                try:
                    hits_py.update(_extract_pyproject_game_deps(py_proj.read_text(errors="ignore")))
                except OSError:
                    pass
            if req_txt.is_file():
                try:
                    for line in req_txt.read_text(errors="ignore").splitlines():
                        s = line.strip()
                        if not s or s.startswith("#"):
                            continue
                        name = _pep508_name(s)
                        if name in GAME_PY_PACKAGES:
                            hits_py.add(name)
                except OSError:
                    pass
            if hits_py:
                signals.append(f"Python manifest engine dep: {', '.join(sorted(hits_py))}")
            break

    # 4. Godot / Unity project markers
    if (
        check_repo_level
        or bool(touched_exts & ({".cs", ".gd", ".tscn", ".tres", ".unity", ".prefab"} | GAME_ASSET_EXTS))
        or ("project.godot" in touched_names)
    ):
        for root in roots:
            if (root / "project.godot").is_file():
                signals.append("game project marker: project.godot")
                break
            if (root / "Assets").is_dir() and (root / "ProjectSettings").is_dir():
                signals.append("game project marker: Unity Assets/ProjectSettings")
                break

    return signals


def detect_async_and_stack(
    repo: Path | None,
    git_root: Path | None,
    files: List[str],
    summary_low: str,
    all_files: List[str] | None = None,
) -> Tuple[bool, str, List[str], bool, bool, List[str]]:
    has_ui = False
    has_be = False
    has_explicit_be = False
    has_async = False
    boundary_hits: List[str] = []
    game_signals: List[str] = []

    raw_files = all_files if all_files is not None else files
    non_doc_files = [f for f in raw_files if not is_doc_only_file(f)]
    touched_exts = {Path(f.replace("\\", "/")).suffix.lower() for f in non_doc_files}
    touched_names = {Path(f.replace("\\", "/")).name.lower() for f in non_doc_files}

    for f in files:
        norm = f.replace("\\", "/")
        ext = Path(norm).suffix.lower()
        if ext in UI_EXTS or "/public/" in f"/{norm}" or "/frontend/" in f"/{norm}" or "/components/" in f"/{norm}":
            has_ui = True
        is_be_marker = any(k in f"/{norm.lower()}" for k in BE_PATH_MARKERS)
        if ext in {".py", ".go", ".rs", ".java", ".rb", ".sql"} or is_be_marker:
            has_be = True
        if ext in {".go", ".java", ".rb", ".sql"} or is_be_marker:
            has_explicit_be = True
        if BOUNDARY_PATH_RE.search(norm):
            boundary_hits.append(norm)
        if ext in GAME_ASSET_EXTS:
            game_signals.append(f"game/shader file: {norm}")
        if ext in (CODE_EXTS | UI_EXTS):
            fp = None
            if repo and (repo / norm).is_file():
                fp = repo / norm
            elif git_root and (git_root / norm).is_file():
                fp = git_root / norm
            if fp is not None:
                try:
                    txt = fp.read_text(errors="ignore")
                    if ASYNC_CONCURRENCY_RE.search(txt):
                        has_async = True
                    if ext != ".py":
                        if GAME_IMPORT_RE.search(txt) or WEBGL_API_RE.search(txt):
                            game_signals.append(f"3D/game engine import or WebGL API in {norm}")
                    elif GAME_IMPORT_RE.search(txt):
                        game_signals.append(f"game engine import in {norm}")
                except OSError:
                    pass

    # Repo-level manifests trigger on pre-coding (--no-git-diff with no files) or when non-doc files (code, tests, or manifests) match
    check_repo_level = len(raw_files) == 0
    if check_repo_level or non_doc_files:
        game_signals.extend(detect_repo_game_signals(repo, git_root, touched_exts, touched_names, check_repo_level))

    if GAME_SUMMARY_RE.search(summary_low):
        game_signals.append("summary mentions 3D/WebGL/game-loop work")

    is_realtime_game = bool(game_signals)

    summary_ui = bool(UI_SUMMARY_RE.search(summary_low))
    summary_be = bool(BE_SUMMARY_RE.search(summary_low))
    if not files:
        has_ui = summary_ui
        has_be = summary_be
        has_explicit_be = summary_be
    else:
        has_ui = has_ui or summary_ui
        if has_ui and summary_be:
            has_be = has_explicit_be = True

    if DELIVERABLE_RE.search(summary_low) and not (has_ui and has_be):
        stack = "Deliverable / Visual Layout"
    elif is_realtime_game and has_explicit_be:
        stack = "Game / Real-Time Simulation + Backend"
    elif is_realtime_game:
        stack = "Game / Real-Time Simulation"
    elif has_ui and has_be:
        stack = "Full-Stack (FE + BE)"
    elif has_ui:
        stack = "Frontend / UI"
    elif has_be:
        stack = "Backend / Service / CLI"
    else:
        stack = "General Code / Scripts"
    return has_async, stack, boundary_hits, has_ui, is_realtime_game, sorted(set(game_signals))


def is_game_logic(files: List[str], summary: str) -> bool:
    """Route simulation logic separately from rendering and HUD work."""
    if GAME_UI_RE.search(summary) or any(
        re.search(r"(?:^|[./_-])(canvas|hud|ui|renderer|menu)(?:[./_-]|$)", f, re.I) for f in files
    ):
        return False
    if "headless" in summary:
        return True
    return (bool(files) and all(Path(f).suffix.lower() in {".py", ".ts"} for f in files)
            and bool(re.search(r"\b(logic|physics|tick|engine|simulation|game loop)\b", summary)))


def recommend(args: argparse.Namespace) -> Dict:
    repo = Path(args.repo).expanduser().resolve() if args.repo else None
    git_root = repo
    subdir_prefix = ""
    if repo and repo.is_dir():
        git_root, subdir_prefix = resolve_git_scope(repo)

    files: List[str] = []
    for item in args.files:
        for part in item.split(","):
            raw = _normalize_git_path(part.strip())
            if not raw:
                continue
            if subdir_prefix and not raw.startswith(subdir_prefix):
                raw = f"{subdir_prefix}{raw}"
            files.append(raw)
    files = sorted(set(files))

    base_ref = ""
    scope_incomplete = False
    if repo and repo.is_dir() and not args.no_git_diff:
        base_ref = detect_default_base(repo, args.base or "")
        git_files, _, scope_incomplete = get_changed_files(
            repo, git_root or repo, subdir_prefix, base_ref, review_whole_repo=(args.kind == "review")
        )
        files = sorted(set(files) | set(git_files))

    non_test_files = [f for f in files if not is_test_or_doc(f)]
    scoped_for_modules = [
        f[len(subdir_prefix):] if (subdir_prefix and f.startswith(subdir_prefix)) else f
        for f in non_test_files
    ]
    modules = sorted({module_bucket(f) for f in scoped_for_modules})
    shared_files = [f for f in non_test_files if is_shared_file(f)]
    caller_fanout = scan_caller_fanout(git_root or repo, shared_files or non_test_files, subdir_prefix) if (repo and non_test_files) else {}
    summary_low = (args.summary or "").lower()
    has_async, stack, boundary_hits, has_ui, is_realtime_game, game_signals = detect_async_and_stack(
        repo, git_root, non_test_files, summary_low, all_files=files
    )

    t2_summary = [(dim, label) for dim, pat, label in TIER2_SUMMARY_SIGNALS if re.search(pat, summary_low)]
    t3_summary = [label for pat, label in TIER3_SUMMARY_SIGNALS if re.search(pat, summary_low)]

    tier2_reasons: List[str] = []
    tier3_reasons: List[str] = []
    risk_dim_keys: Set[str] = set()

    if args.failed_attempts >= 2:
        tier3_reasons.append(f"Circuit breaker: {args.failed_attempts} failed attempts (Attack the Premise)")

    if args.kind == "hotfix":
        tier2_reasons.append("Production hotfix (needs root-cause repro + blast-radius proof)")
        risk_dim_keys.add("hotfix")
    elif args.kind == "bug":
        tier2_reasons.append("Bug fix (reproduce on the real artifact before patching)")

    if caller_fanout:
        top = ", ".join(f"{k} ({len(v)} modules)" for k, v in list(caller_fanout.items())[:3])
        tier2_reasons.append(f"High caller fan-out: {top}")
        risk_dim_keys.add("shared")
    elif shared_files:
        tier2_reasons.append(f"Touches shared modules: {', '.join(shared_files[:4])}")
        risk_dim_keys.add("shared")

    if boundary_hits:
        tier2_reasons.append(f"Contract/boundary files: {', '.join(boundary_hits[:4])}")
        risk_dim_keys.add("boundary")

    if has_async:
        tier2_reasons.append("Async / network / concurrency primitives detected (race & reload risk)")
        risk_dim_keys.add("async")

    if stack in ("Full-Stack (FE + BE)", "Game / Real-Time Simulation + Backend"):
        tier2_reasons.append("Full-stack client + backend wire boundary (requires real-payload verification)")
        risk_dim_keys.add("fullstack")

    if len(modules) >= 4 or len(non_test_files) >= 15:
        tier3_reasons.append(f"Wide blast radius ({len(modules)} modules, {len(non_test_files)} non-test files)")
    elif len(modules) >= 2 or len(non_test_files) >= 5:
        tier2_reasons.append(f"Multi-module scope ({len(modules)} modules, {len(non_test_files)} non-test files)")

    for dim, hit in t2_summary:
        msg = f"Prompt signal: {hit}"
        if msg not in tier2_reasons:
            tier2_reasons.append(msg)
        if dim != "ui_complex":
            risk_dim_keys.add(dim)
    for hit in t3_summary:
        tier3_reasons.append(f"Prompt signal: {hit}")

    if len(risk_dim_keys) >= 3:
        tier3_reasons.append(f"Combines {len(risk_dim_keys)} independent risk dimensions ({', '.join(sorted(risk_dim_keys))})")

    is_review = args.kind == "review"
    ui_gate_scope = (
        "BEFORE council; HTML/CSS HUD & menus only, skip DOM geometry on pure <canvas>"
        if is_realtime_game
        else "BEFORE council"
    )
    game_gate_line = (
        "Real-Time / Game Gate: read references/realtime-and-game-verification.md (verify no-render simulation checks, multiplayer race/packet ordering, and 1x pre-merge GPU/perf smoke)"
        if is_review
        else "Real-Time / Game Gate: read references/realtime-and-game-verification.md (decouple simulation ticks from 3D render via ?norender/stepSim, fast logic checks per edit, 1x GPU/perf smoke at stack top, design multiplayer races upfront)"
    )

    slow_suite_skip = (
        "SKIP re-running slow full E2E/perf suites repeatedly during review (verify targeted checks once; max 2 runs on flakes)"
        if is_review
        else "SKIP repeating slow full E2E/perf suites on intermediate commits (fast checks per edit, full suite once at stack top; max 2 runs on flakes)"
    )

    mode = getattr(args, "mode", "optimum")
    R = _load_role_labels(mode)
    if stack in ("Full-Stack (FE + BE)", "Game / Real-Time Simulation + Backend"):
        builder = f"BE -> {R['be']} + FE -> {R['fe']}"
    elif stack == "Deliverable / Visual Layout":
        builder = f"{R['fe']} (deliverables)"
    elif is_realtime_game and not has_ui and is_game_logic(non_test_files, summary_low):
        builder = f"{R['be']} (game logic)"
    elif stack in ("Frontend / UI", "Game / Real-Time Simulation"):
        builder = f"{R['fe']} (FE/UI)"
    else:
        builder = f"{R['be']} (BE/CLI/lib/scripts)"
    builder += " (outside T3 Code: your current model)"

    if tier3_reasons:
        tier = 3
        tier_name = "Tier 3 (FULL RIGOR)"
        run_tools = [
            f"Upfront: /pstack:how (parallel explore_rca: {R['explore']}) + /pstack:architect ({R['architect_t3']}, 2 sketches) [+ /pstack:statechart if stateful]",
            f"Build: {builder} + ponytail discipline in verifiable commits",
        ]
        if is_realtime_game:
            run_tools.append(game_gate_line)
        if has_ui:
            run_tools.append(
                f"UI Gate ({ui_gate_scope}): Layer 1 ($0 DOM Oracle) + Layer 2 (~$0.04-0.20 Blind Visual & Heuristic Critic) + Layer 3 Chartered Exploratory UX Pass -> pass Layer 1/2 findings to council seats"
            )
        interrogate_clause = (
            " + runnable /pstack:interrogate (proof-only for BE/security)"
            if ("Backend" in stack or "Full-Stack" in stack or "auth_money" in risk_dim_keys)
            else ""
        )
        t3_policy = (
            f"report P0/P1 findings and P2/P3 polish separately; HARD CAP {R['t3_rounds']} rounds if asked to re-review"
            if is_review
            else f"fix P0/P1, verify clean fixes directly, re-invoke council only on redesign or unresolved P0/P1, HARD CAP {R['t3_rounds']} rounds"
        )
        run_tools.append(
            f"Review: ponytail-review trim -> /pstack:blast-radius{interrogate_clause} -> Round-1 {R['t3_n']}-Model Council (fresh-context {R['t3']}; Claude seats on native claudeAgent, never Antigravity; {t3_policy})"
        )
        skip_tools = [
            "SKIP /pstack:arena full-code duplicate builds unless explicitly requested",
            f"NEVER route Claude through Antigravity and NEVER exceed {R['t3_rounds']} council rounds",
            slow_suite_skip,
        ]
    elif tier2_reasons:
        tier = 2
        tier_name = "Tier 2 (TARGETED RIGOR)"
        run_tools = [
            f"Upfront: /pstack:how (parallel explore_rca: {R['explore']}) + real payload/DOM check -> 5-bullet Design Lock ({R['architect']})",
            f"Build: {builder} + ponytail discipline + real-payload tests (happy + 404/empty + error)",
        ]
        if is_realtime_game:
            run_tools.append(game_gate_line)
        if has_ui:
            run_tools.append(
                f"UI Gate ({ui_gate_scope}): Layer 1 ($0 DOM Oracle across desktop+mobile) + Layer 2 (~$0.04-0.20 Blind Visual & Heuristic Critic -> auto-fix Bucket A + rank Bucket B) -> pass findings to all council seats to cross-check against code"
            )
        t2_policy = (
            f"report P0/P1 findings and P2/P3 polish separately, max {R['t2_rounds']} rounds"
            if is_review
            else f"fix P0/P1, coordinator verifies clean fixes; Round 2 council only on redesign or disputed P0/P1, max {R['t2_rounds']} rounds"
        )
        run_tools.append(
            f"Review: ponytail-review trim -> Round-1 {R['t2_n']}-Model Council (fresh-context {R['t2']}; Claude seat on native claudeAgent, never Antigravity; {t2_policy}) [+ /pstack:blast-radius if risky BE]"
        )
        skip_tools = [
            f"SKIP the {R['t3_n']}-Model Tier 3 council unless the tier escalates",
            "SKIP /pstack:arena, /pstack:statechart (unless complex races), and 60-turn static interrogate",
            slow_suite_skip,
        ]
    else:
        tier = 1
        tier_name = "Tier 1 (LEAN)"
        run_tools = [
            f"Upfront: parallel explore_rca ({R['explore']}) -> short spec by {R['architect']}",
            f"Build: {builder} + direct local read + ponytail discipline + 1 focused behavior test",
        ]
        if is_realtime_game:
            run_tools.append(
                "Real-Time / Game Gate: read references/realtime-and-game-verification.md (verify logic checks skip 3D render and GPU/perf smoke ran once)"
                if is_review
                else "Real-Time / Game Gate: read references/realtime-and-game-verification.md (skip 3D rendering in logic checks; run GPU/perf smoke once pre-merge)"
            )
        if has_ui:
            run_tools.append(
                f"UI Gate ({'BEFORE review; HTML/CSS HUD & menus only' if is_realtime_game else 'BEFORE review'}): Layer 1 ($0 DOM Oracle) + quick Layer 2 (~$0.04-0.20 Blind Visual Critic)"
            )
        run_tools.append(f"Review: ponytail-review + {R['t1_n']}-Model Fast Council (review_t1_council: fresh {R['t1']}, max {R['t1_rounds']} rounds, stop on nits)")
        skip_tools = [
            f"SKIP /pstack:how fan-out, /pstack:architect, /pstack:arena, /pstack:statechart, /pstack:interrogate, and {R['t2_n']}/{R['t3_n']}-Model /council",
        ]

    if is_realtime_game:
        skip_tools.append("SKIP rendering 3D frames during headless logic checks and SKIP DOM geometry audits on pure <canvas> changes")

    if args.kind == "review":
        run_tools = ["Review mode: read-only, skip Upfront/Build/Design Lock"] + [
            s.replace("auto-fix Bucket A", "report Bucket A")
            for s in run_tools
            if not s.startswith(("Upfront:", "Build:"))
        ]

    review = _council(R, tier)
    missing, skill_notes = inspect_skills()
    if missing:
        run_tools.append(
            "Not installed: " + ", ".join(missing) + " -> use the matching row in references/tool-map.md 'If a skill is not installed'"
        )
    for note in skill_notes:
        run_tools.append(f"Skill note: {note}")

    reasons = tier3_reasons + tier2_reasons
    if scope_incomplete:
        reasons.append(
            "Scope incomplete: no diff found and repo has >40 tracked files; pass --base <ref> or --files <paths> to inspect target files"
        )
    if not reasons:
        reasons = ["Isolated single-module change with no shared callers, boundary contracts, or async primitives"]

    return {
        "tier": tier,
        "tier_name": tier_name,
        "stack": stack,
        "has_ui": has_ui,
        "is_realtime_game": is_realtime_game,
        "game_signals": game_signals,
        "kind": args.kind,
        "base_ref": base_ref or "(working tree / tracked files)",
        "files_analyzed": len(non_test_files),
        "scope_incomplete": scope_incomplete,
        "modules": modules,
        "shared_files": shared_files,
        "boundary_files": boundary_hits,
        "caller_fanout": caller_fanout,
        "has_async_primitives": has_async,
        "reasons": reasons,
        "run": run_tools,
        "missing_skills": missing,
        "skill_notes": skill_notes,
        "skip": skip_tools,
        "role_source": R["source"],
        "mode": mode,
        "review": review,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Project-agnostic 3-Tier Change Impact Analysis router")
    parser.add_argument("--mode", choices=("optimum", "maximum"), default="optimum")
    parser.add_argument("--repo", help="Path to git repository")
    parser.add_argument("--base", default="", help="Base git ref (default: auto main/master)")
    parser.add_argument("--kind", choices=["feature", "bug", "hotfix", "refactor", "review"], default="feature")
    parser.add_argument("--files", action="append", default=[], help="Candidate file path(s), comma-separated or repeated")
    parser.add_argument("--summary", default="", help="Short task description")
    parser.add_argument("--failed-attempts", type=int, default=0, help="Prior failed fix attempts on same issue")
    parser.add_argument("--no-git-diff", action="store_true", help="Ignore git diff (pre-coding summary triage)")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    try:
        res = recommend(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, indent=2))
        return 0

    print(f"TIER:  {res['tier_name']}")
    print(f"STACK: {res['stack']} (UI gate: {'ON' if res['has_ui'] else 'OFF'})")
    if res.get("is_realtime_game") and res.get("game_signals"):
        print(f"GAME:  {'; '.join(res['game_signals'])}")
    print(f"SCOPE: {res['files_analyzed']} non-test files across {len(res['modules'])} module(s): {', '.join(res['modules']) or '(none)'}")
    print("\nWHY:")
    for r in res["reasons"]:
        print(f"  - {r}")
    print("\nRUN:")
    for s in res["run"]:
        print(f"  - {s}")
    print("\nSKIP (TOKEN GUARD):")
    for s in res["skip"]:
        print(f"  - {s}")
    print(f"REVIEW ENGINE: {res['review']['engine']} ({res['mode']})")
    print(f"\nMODEL ROLES FROM: {res['role_source']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
