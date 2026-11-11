#!/usr/bin/env python3
"""Writes tests/recorded/*.json: the SYNTHETIC Claude answers that the offline tests and the smoke test replay.
They were written by hand for the fixture session (tests/fixture_session.py), not recorded from a real run. The case
labels (R1-A / R1-B) are blind, so this script computes which label holds the failure with the same hash verify.py uses.
  python3 tests/make_recorded.py"""
import json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
os.environ.setdefault("PROVEN_LESSONS_LANGUAGE", "English")
import common as C, verify as V

OVERLAP_DRAFT = """ADDED 2026-01-02 - Overlays in UI screenshots
- Flag any screenshot where a tooltip is visible."""
OVERLAP_FIX = {"old": "- Flag any screenshot where a tooltip is visible.",
               "new": "- Flag any screenshot where a tooltip, toast or popover covers any part of an interactive control (button, input, link); any overlap above 0 px fails."}
CONTROL_DRAFT = "- Commit messages must start with a verb."
STRENGTHEN_DRAFT = """ADDED 2026-01-02 - strengthens L1
- "The test command" means every suite the project has (unit AND end-to-end / integration): before saying done, list each suite with its own summary line."""

HARVEST = {
    "proposals": [
        {"id": "p1", "kind": "extend_skill", "target": "ui-review", "title": "No overlay may cover a control",
         "why": "A tooltip covering a button is caught before review.", "evidence": ["a defect in the settings page screenshot"],
         "draft": OVERLAP_DRAFT, "code_check": False,
         "case": {"failure": "Reviewer: the yellow tooltip covers about half of the blue Save button.", "artifacts": [{"id": "A1"}],
                  "negative": {"text": "The second screenshot: the tooltip sits clear of the button.", "artifacts": [{"id": "A2"}]}},
         "signature": "an overlay covers part of an interactive control", "keywords": ["tooltip", "overlay", "button", "screenshot"]},
        {"id": "p2", "kind": "extend_skill", "target": "release-checklist", "title": "Control rule (deliberately unrelated)",
         "why": "Shows that the checker does not say yes to everything.", "evidence": [], "draft": CONTROL_DRAFT, "code_check": False,
         "case": {"failure": "Reviewer: the yellow tooltip covers about half of the blue Save button.", "artifacts": [{"id": "A1"}],
                  "negative": {"text": "The second screenshot: the tooltip sits clear of the button.", "artifacts": [{"id": "A2"}]}},
         "signature": "", "keywords": []},
        {"id": "p3", "kind": "memory_rule", "target": "report-style", "title": "Quote the command's summary line",
         "why": "Reports carry the real pass/fail line instead of a paraphrase.",
         "evidence": ["paste the summary line of the command, not your own summary of it"],
         "draft": "When reporting a command's result, paste its summary line verbatim.", "case": None, "signature": "", "keywords": [],
         "code_check": False},
    ],
    "recurrences": [
        {"ledger_id": "L1", "failure_quote": "the e2e suite (e2e/test_flow.py) was not run before the task was reported done; it fails on a clean checkout (2 failed).",
         "artifacts": [], "negative": None, "why_missed": "The rule said 'the test command'; only the unit suite was run.",
         "draft": STRENGTHEN_DRAFT},
    ],
    "covered": [{"what": "run the unit tests before saying done", "by": "release-checklist (L1)"}],
}

def labels_for(pid, title):
    first, second = V._order({"id": pid, "title": title})
    return {"pos": "A" if first == "pos" else "B", "neg": "B" if first == "pos" else "A"}

def case(rid, which, pid, title, flags, defect, reason, line=""):
    return {"case": f"{rid}-{labels_for(pid, title)[which]}", "shows_defect": defect, "flags": flags, "rule_line": line, "reason": reason}

def main():
    out = HERE / "recorded"; out.mkdir(exist_ok=True)
    p1t, p2t = HARVEST["proposals"][0]["title"], HARVEST["proposals"][1]["title"]
    verify = {"results": [
        {"rule": "R1", "cases": [case("R1", "pos", "p1", p1t, True, True, "A tooltip is visible (it covers half of the button).", "- Flag any screenshot where a tooltip is visible."),
                                 case("R1", "neg", "p1", p1t, True, False, "A tooltip is visible, although it covers nothing.", "- Flag any screenshot where a tooltip is visible.")],
         "rewrite": OVERLAP_FIX},
        {"rule": "R2", "cases": [case("R2", "pos", "p2", p2t, False, True, "The rule is about commit messages; the case is a screenshot."),
                                 case("R2", "neg", "p2", p2t, False, False, "Nothing about commit messages here.")],
         "rewrite": None},
        {"rule": "R3", "cases": [{"case": "R3-A", "shows_defect": True, "flags": True, "rule_line": "list each suite with its own summary line",
                                  "reason": "Only the unit suite was run; the e2e suite has no summary line."}], "rewrite": None},
    ]}
    reverify = {"results": [
        {"rule": "R1", "cases": [case("R1", "pos", "p1", p1t, True, True, "The tooltip covers about 40% of the button area.", "any overlap above 0 px fails"),
                                 case("R1", "neg", "p1", p1t, False, False, "The tooltip is about 170 px above the button: no overlap.")]},
    ]}
    usage = lambda i, o: {"input": i, "output": o, "usd": None, "note": "synthetic"}
    for name, what, ans, u in (("01-harvest.json", "harvest", HARVEST, usage(30000, 3000)), ("02-verify.json", "verify", verify, usage(6000, 1500)),
                               ("03-reverify.json", "reverify", reverify, usage(4000, 800))):
        (out / name).write_text(json.dumps({"what": what, "answer": json.dumps(ans, indent=1), "usage": u, "synthetic": True}, indent=1) + "\n")
    print("wrote", sorted(p.name for p in out.glob("*.json")))

if __name__ == "__main__":
    main()
