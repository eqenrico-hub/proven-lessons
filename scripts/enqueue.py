#!/usr/bin/env python3
"""PreCompact / SessionEnd hook: put this session in the harvest queue and start the background runner. Must be instant and
never fail the compaction or the exit: every error is logged and swallowed (exit 0)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def enqueue(data, force=False):
    sid, tp = data.get("session_id"), data.get("transcript_path")
    if not (sid and tp): return False
    if C.is_app_session(tp):                                   # a script's / app's `claude -p` call, not a chat
        C.log(f"enqueue {sid}: skipped, app call (claude -p / SDK session)"); return False
    q = C.load(C.QUEUE / f"{sid}.json", {}) or {}
    ev = data.get("hook_event_name") or "PreCompact"
    q.update(session_id=sid, transcript=tp, cwd=data.get("cwd"), trigger=data.get("trigger") or data.get("reason"), event=ev,
             ended=bool(q.get("ended")) or ev == "SessionEnd", queued=time.time(), tries=q.get("tries", 0),
             force=bool(force or q.get("force")))
    C.save(C.QUEUE / f"{sid}.json", q)
    C.log(f"enqueue {sid} ({ev}, {data.get('trigger') or data.get('reason')})")
    C.start_runner()
    return True

if __name__ == "__main__":
    try:
        if not os.environ.get(C.CHILD_ENV):
            enqueue(json.loads(sys.stdin.read() or "{}"))
    except Exception as e:
        try: C.log(f"enqueue ERROR {e!r}")
        except Exception: pass
    sys.exit(0)
