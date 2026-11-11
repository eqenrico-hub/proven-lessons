#!/usr/bin/env python3
"""Record the user's decision on a proposals file: mark.py <file> --saved p1,p3 --rejected p2 (either list may be empty).
The saved ones also go into ledger.json (with the signature of the failure they prevent), which measures whether they
keep working."""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("--saved", default=""); a.add_argument("--rejected", default="")
    o = a.parse_args(argv); d = C.load(o.file)
    if d is None: print(f"not a proposals file: {o.file}"); return 1
    d.update(status="decided", decided_at=time.time(), saved=[x for x in o.saved.split(",") if x], rejected=[x for x in o.rejected.split(",") if x])
    C.save(o.file, d); C.log(f"decided {o.file}: saved={d['saved']} rejected={d['rejected']}")
    try:
        import ledger as L
        if d["saved"]: C.log(f"ledger: recorded {L.record_saved(o.file, d['saved'])}")
    except Exception as e:                       # the decision itself is already saved; the ledger must never break it
        C.log(f"ledger ERROR {e!r}"[:400])
    print("ok"); return 0

if __name__ == "__main__":
    sys.exit(main())
