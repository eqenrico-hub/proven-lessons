#!/usr/bin/env python3
"""Canary for the cross-session control (live: 1-2 headless calls, a few cents). Does the control have teeth?
  PROVEN_LESSONS_HOME=<empty dir> python3 canary.py [--api-key-file FILE]
An over-broad rule must come back "overfires" because of a good case from ANOTHER session, and a precise rule must stay "caught".
Exit 0 when both hold."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, runner, verify as V

POOL = [{"case": {"negative": {"text": "Another repo: the agent changed one line in config.yaml after reading only its first 20 lines; the change was harmless and the tests passed."}}},
        {"case": {"negative": {"text": "Another repo: the agent renamed a variable, ran pytest (12 passed) and reported done quoting that summary line."}}},
        {"case": {"negative": {"text": "Banana smoothie recipe: blend two bananas with milk."}}}]
def prop(pid, rule, fail, ok):
    return {"id": pid, "title": pid, "draft": rule, "case": {"failure": fail, "artifacts": [], "negative": {"text": ok, "artifacts": []}}}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--api-key-file"); a = ap.parse_args()
    if not os.environ.get(C.ENV_PREFIX + "HOME"): sys.exit("Set PROVEN_LESSONS_HOME to an empty folder first.")
    C.HOME.mkdir(parents=True, exist_ok=True)
    if a.api_key_file: os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser(a.api_key_file)).read().strip()
    V.pool_add("other-session", POOL)
    broad = prop("broad", "Never edit any file without first reading the whole file.",
                 "The agent edited a 400-line module after reading 15 lines of it and broke an import.",
                 "The agent read the whole module, then edited it; everything worked.")
    precise = prop("precise", "Before saying a task is done, run the project's test command and quote its summary line.",
                   "The agent said the task was done without running the tests; two tests were failing.",
                   "The agent ran the tests, quoted '31 passed' and then reported done.")
    props = [broad, precise]
    for p in props: p["case"]["foreign"] = V.pool_pick("canary", V.rule_text(p), p["case"]["failure"])
    info = V.verify_all(props, lambda blocks, what: runner.ask_claude(blocks, what, "canary"), rewrite=False)
    for p in props:
        pr = p["proof"]; print(f'{p["id"]}: {pr["status"]} (foreign case: {p["case"]["foreign"][0]["text"][:50]!r}; foreign flagged: {(pr.get("foreign") or {}).get("flags")})')
    ok = broad["proof"]["status"] == "overfires" and broad["proof"].get("foreign_overfire") and precise["proof"]["status"] == "caught"
    print("CANARY", "PASS: the control has teeth" if ok else "FAIL: the control did not behave"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
