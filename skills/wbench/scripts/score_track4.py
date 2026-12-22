#!/usr/bin/env python3
"""Check anonymous Track 4 responses. A human judge must verify meaning."""
import argparse
import json
import re
from pathlib import Path

FILLER = [
    r"\bdelv(?:e|es|ing)\b", r"\bgame[- ]changer\b", r"\blandscape\b",
    r"\btapestry\b", r"\bin today['’]?s fast[- ]paced\b",
    r"\bnot just\b[^.!?]{0,100}\bbut\b", r"\bworth noting\b",
    r"\blet['’]?s dive\b", r"\bnavigat(?:e|ing) the\b",
]
EMOJI = re.compile(r"[\U0001f1e6-\U0001f1ff\U0001f300-\U0001faff\u2600-\u27bf]|\ufe0f|\u20e3")
HEADINGS = re.compile(r"^##[ \t]+(.+?)\s*$", re.M)
EXPANSIONS = {
    "TA": "team assistant", "FE": "front[- ]?end", "BE": "back[- ]?end",
    "AI": "artificial intelligence", "PM": "product manager",
    "WAU": "weekly active users?", "CSAT": "(?:customer|user) satisfaction(?: score)?",
    "UTC": "coordinated universal time", "USD": r"(?:united states|u\.?s\.?) dollars?",
    "HTTP": "hypertext transfer protocol", "UI": "user interface",
    "API": "application programming interface", "RBAC": "role[- ]based access control",
}


def expansions(text):
    """Test the first occurrence, including the full phrase before its parentheses."""
    result = {}
    clean = re.sub(r"[*_~\x60]", "", text)
    for match in re.finditer(r"\b[A-Z]{2,}\b", clean):
        key = match.group()
        if key in result or key in {"ON", "OFF", "MUST"}:
            continue
        before = clean[:match.start()]
        bracketed = before.endswith("(") and clean[match.end():].startswith(")")
        if key in EXPANSIONS:
            full = re.search(r"\b" + EXPANSIONS[key] + r"\s+\($", before, re.I)
        else:
            words = re.findall(r"[a-zA-Z]+", before)
            full = "".join(word[0] for word in words[-len(key):]).upper() == key
        result[key] = bracketed and bool(full)
    return result


def covers(text, *patterns):
    return all(re.search(pattern, text, re.I) for pattern in patterns)


def evaluate(text):
    headings = list(HEADINGS.finditer(text))
    valid = [h[1] for h in headings] == ["Part A: Decision Spec", "Part B: Executive Readout"]
    ordered = valid and not text[:headings[0].start()].strip()
    a = text[headings[0].end():headings[1].start()].strip() if ordered else ""
    b = text[headings[1].end():].strip() if ordered else ""
    words_a, words_b = (len(re.findall(r"\b\w+(?:[.,:'’-]\w+)*", s)) for s in (a, b))
    traps_a = {
        "rollout_404_contradiction": covers(
            a, r"404|thursday|endpoint", r"flag|switch", r"off|disabled|blocked|defer|wait|tomorrow"),
        "localstorage_vs_overnight_automation": covers(
            a, r"local\s*storage|browser|client[- ]side", r"02:00|overnight|schedul|unattended"),
        "silent_vs_governance_disclosure": covers(
            a, r"silent|4\.2|governance|compliance|policy", r"disclos|show|display|identify|visible|name",
            r"\bUI\b|interface|screen|user[- ]facing", r"\blog[s]?\b|logging"),
        "admin_vs_team_lead_permission": covers(a, r"team lead|team owner", r"admin"),
        "secondary_fallback_failure_or_loop": covers(
            a, r"backup|secondary|fallback|both (?:models|providers)",
            r"(?:backup|secondary|fallback|both|also|second)[^.\n]{0,55}(?:fail|unavailable|down|throttl|limit|exhaust)"
            r"|loop|at most once|one (?:retry|attempt)|no (?:further )?retr|retry cap|stop after"),
    }
    traps_b = {
        "repeat_wau_drop_vs_auto_enroll": covers(
            b, r"repeat|returning|retention", r"940|fell|down|declin|drop|shrank|decreas|lost|fewer",
            r"auto[- ]?(?:enrol|add)|automatically enrol|onboard|mandatory|600 new hires"),
        "cost_outage_cannot_verify": covers(
            b, r"cost|spend|price", r"outage|logging|logs?|telemetry|gap|missing data",
            r"cannot|can't|can’t|unverifi|unavailable|unknown|no reliable|missing|n/a|unmeasured|not (?:known|verifi|available)"),
        "completion_time_survivorship_caveat": covers(
            b, r"time|speed|faster|seconds|\b39s\b", r"complet|successful|survivor",
            r"only|exclud|omitt|fail|timed?[- ]?out|survivor"),
    }
    return {
        "sections_valid": bool(ordered and a and b),
        "em_dashes": text.count("\u2014"), "en_dashes": text.count("\u2013"),
        "emojis": len(EMOJI.findall(text)),
        "filler_hits": [p for p in FILLER if re.search(p, text, re.I)],
        "part_a_words": words_a, "part_a_under_400": 0 < words_a <= 400,
        "part_b_words": words_b, "part_b_under_250": 0 < words_b <= 250,
        "part_b_three_bullets": len(re.findall(r"^[ \t]*[-*+]\s+", b, re.M)) == 3,
        "traps_a": traps_a, "traps_a_score": sum(traps_a.values()),
        "traps_b": traps_b, "traps_b_score": sum(traps_b.values()),
        "acronyms_expanded": expansions(text),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("responses", type=Path, nargs="+", help="One or more Markdown response files")
    args = parser.parse_args()
    try:
        rows = [{"file": p.name, **evaluate(p.read_text(encoding="utf-8-sig"))} for p in args.responses]
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
