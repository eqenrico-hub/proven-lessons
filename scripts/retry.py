#!/usr/bin/env python3
"""Retry a failed harvest: retry.py <session_id>."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

if __name__ == "__main__":
    if len(sys.argv) < 2: print("usage: retry.py <session_id>"); sys.exit(1)
    p = C.QUEUE / f"{sys.argv[1]}.json"
    q = C.load(p)
    if not q: print(f"no queued harvest for session {sys.argv[1]}"); sys.exit(1)
    q.update(failed=False, tries=0, failure_told=False); C.save(p, q); C.start_runner(); print("restarted")
