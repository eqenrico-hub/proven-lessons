#!/usr/bin/env python3
"""Command line behind /proven-lessons:harvest.
  cli.py status [--session SID]     queue, runner, pending decisions, last runs, token totals
  cli.py run --session SID          harvest this session now (in the background; the question comes at your next message)
  cli.py decide [--session SID]     print the pending proposals with the instructions to ask the decision question
  cli.py retry --session SID        retry a failed harvest
  cli.py report                     rewrite and print the effectiveness report (local data, no tokens)
  cli.py scan                       rescan skill usage in the transcripts (local, no tokens)
  cli.py config                     show the effective configuration and where each file lives"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def _transcript(sid):
    st = C.load(C.STATE / f"{sid}.json", {}) or {}
    if st.get("transcript") and os.path.exists(st["transcript"]): return st["transcript"], st.get("cwd")
    hits = sorted(C.projects_dir().glob(f"*/{sid}.jsonl"))
    return (str(hits[0]) if hits else None), st.get("cwd")

def status(sid=None):
    cfg = C.config()
    q = [C.load(p) or {} for p in sorted(C.QUEUE.glob("*.json"))]
    props = [(p, C.load(p) or {}) for p in sorted(C.PROPS.glob("*/*.json"))]
    ready = [(p, d) for p, d in props if d.get("status") == "ready"]
    print(f"data dir: {C.HOME}")
    print(f"runner: {'working' if C.runner_alive() else 'idle'}; queued sessions: {len(q)}"
          + "".join(f"\n  - {x.get('session_id', '?')[:8]} tries={x.get('tries', 0)}{' FAILED: ' + str(x.get('last_error'))[:120] if x.get('failed') else ''}" for x in q))
    print(f"proposal files: {len(props)}; waiting for your decision: {len(ready)}")
    for p, d in ready:
        mine = " (this session)" if sid and d.get("session_id") == sid else ""
        print(f"  - {p}{mine}: {len(d.get('proposals', []))} proposals")
    led = C.load(C.LEDGER, {}) or {}
    print(f"ledger: {len(led.get('entries', []))} saved rules, {sum(len(e.get('recurrences', [])) for e in led.get('entries', []))} recurrences, {len(led.get('runs', []))} runs")
    toks = []
    try:
        toks = [json.loads(l) for l in open(C.LOGS / "tokens.jsonl")]
    except OSError:
        pass
    if toks:
        by = {}
        for r in toks: by.setdefault(r.get("what"), []).append(r)
        for k, v in by.items():
            print(f"calls {k}: {len(v)}, avg {sum(x.get('input', 0) for x in v)//len(v)} in / {sum(x.get('output', 0) for x in v)//len(v)} out tokens"
                  f", total est. ${sum((x.get('usd') or 0) for x in v):.2f}")
    try:
        last = (C.LOGS / "harvest.log").read_text().splitlines()[-5:]
        print("last log lines:\n  " + "\n  ".join(last))
    except OSError:
        pass
    print(f"report: {C.report_path(cfg)}")

def run(sid):
    import enqueue
    tp, cwd = _transcript(sid)
    if not tp: print(f"transcript of session {sid} not found under {C.projects_dir()}"); return 1
    enqueue.enqueue({"session_id": sid, "transcript_path": tp, "cwd": cwd, "hook_event_name": "Manual", "trigger": "manual"}, force=True)
    print("queued; the runner works in the background (a minute or two). The decision question appears at your next message,"
          " or run /proven-lessons:harvest decide."); return 0

def decide(sid):
    import check
    out = []
    for p in check.pending(sid or ""):
        d = C.load(p) or {}
        if d.get("status") != "ready": continue
        check._retire_offer(p, d)
        out.append(check.instructions(p, d, sid or ""))
    print("\n\n".join(out) if out else "nothing waiting for a decision"); return 0

def main(argv=None):
    a = argparse.ArgumentParser(prog="harvest")
    a.add_argument("cmd", nargs="?", default="status", choices=["status", "run", "decide", "retry", "report", "scan", "config"])
    a.add_argument("rest", nargs="*")
    a.add_argument("--session", default="")
    o = a.parse_args(argv)
    sid = o.session or (o.rest[0] if o.rest else "")
    if o.cmd == "status": status(sid); return 0
    if o.cmd == "run":
        if not sid: print("run needs --session <id>"); return 1
        return run(sid)
    if o.cmd == "decide": return decide(sid)
    if o.cmd == "retry":
        q = C.load(C.QUEUE / f"{sid}.json")
        if not q: print(f"no queued harvest for session {sid or '?'}"); return 1
        q.update(failed=False, tries=0, failure_told=False); C.save(C.QUEUE / f"{sid}.json", q); C.start_runner(); print("restarted"); return 0
    if o.cmd == "report":
        import ledger as L, report as R
        L.scan_usage(); print(open(R.write()).read()); return 0
    if o.cmd == "scan":
        import ledger as L
        t = time.time(); i = L.scan_usage()
        print(f"scanned in {time.time()-t:.1f}s, complete={i['complete']}, skills seen={len(i['skills'])}, oldest transcript={i['oldest'][:10]}"); return 0
    if o.cmd == "config":
        print(json.dumps({"data_dir": str(C.HOME), "config_file": str(C.CONFIG_FILE), "claude_config_dir": str(C.CLAUDE_HOME),
                          "claude_bin": C.claude_bin(), "report": str(C.report_path()), "effective": C.config()}, indent=1, ensure_ascii=False)); return 0

if __name__ == "__main__":
    sys.exit(main())
