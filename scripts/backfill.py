#!/usr/bin/env python3
"""Backfill: run the harvest + proof layer over OLD sessions from your transcript history, to seed the pool of good cases
(for the cross-session control) and to measure how the checks behave on a spread of real projects.

  PROVEN_LESSONS_HOME=/some/empty/dir python3 backfill.py --n 20 --budget 12 [--seed 1] [--api-key-file FILE]

Always use a separate PROVEN_LESSONS_HOME: the proposals, ledger and good-case pool of the backfill stay there, so none of
the old proposals is offered to you in a chat. Your transcripts are only read. A random sample of real chats inside a size window, stops when the spend reaches --budget. Sessions are processed in order, so the first ones
have an empty pool: the report separates results WITH and WITHOUT the cross-session control.
--api-key-file: the file holds an Anthropic API key, passed to the headless `claude -p` calls as ANTHROPIC_API_KEY (bills API
credits instead of a subscription). The key is never printed or logged."""
import argparse, os, random, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import runner, verify as V

MIN_B, MAX_B = 40_000, 60_000_000

def candidates(pdir):
    """Every real chat inside the size window (app calls and scratch folders are skipped). Most people work from one or two
    folders, so the sample is spread over sessions, not over projects."""
    out = []
    for proj in sorted(pdir.iterdir()):
        if not proj.is_dir() or re.search(r"private-tmp|scratchpad|/tmp|-tmp-", proj.name): continue
        fs = []
        for f in proj.glob("*.jsonl"):
            try: size = f.stat().st_size
            except OSError: continue
            if MIN_B <= size <= MAX_B and not C.is_app_call(str(f)): fs.append((size, f))
        out += [(proj.name, f) for _, f in fs]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20); ap.add_argument("--budget", type=float, default=12.0)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--api-key-file")
    a = ap.parse_args()
    if not os.environ.get(C.ENV_PREFIX + "HOME"):
        sys.exit("Set PROVEN_LESSONS_HOME to an empty folder first: the backfill must not write into your real data.")
    C.HOME.mkdir(parents=True, exist_ok=True)
    if a.api_key_file:
        os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser(a.api_key_file)).read().strip()
    cands = candidates(C.projects_dir())
    random.Random(a.seed).shuffle(cands)
    spent, rows = 0.0, []
    for proj, tp in cands[:a.n]:
        if spent >= a.budget: print(f"STOP: budget {a.budget} reached"); break
        sid = tp.stem
        pool_before = len(C.load(V.pool_file(), []) or [])
        try:
            msg = runner.process({"session_id": sid, "transcript": str(tp), "force": True})
        except Exception as e:
            print(f"{proj}: ERROR {repr(e)[:160]}"); continue
        m = re.search(r"\$([\d.]+)\)", msg); cost = float(m.group(1)) if m else 0.0
        spent += cost
        pf = sorted((C.PROPS / sid).glob("*.json"))
        props = (C.load(pf[-1]) or {}).get("proposals", []) if pf else []
        rows.append({"proj": proj, "sid": sid, "pool_before": pool_before, "props": props, "cost": cost})
        print(f"{proj[:40]}: {msg[:110]}  (spent ${spent:.2f})", flush=True)
    write_report(rows, spent)

def write_report(rows, spent):
    def part(rs):
        ps = [p for r in rs for p in r["props"]]; t = V.tally(ps)
        echo = sum(1 for p in ps if (p.get("proof") or {}).get("echo", {}).get("risk"))
        return ps, t, echo
    lines = [f"# Backfill report ({time.strftime('%Y-%m-%d')})", "", f"Sessions: {len(rows)}, spent ${spent:.2f}.", "",
             "| set | sessions | proposals | caught | missed | over-flags | mechanical | n/a | fp rate | echo risk | cross-checked |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, rs in (("all", rows), ("empty pool (no cross-check)", [r for r in rows if r["pool_before"] == 0]),
                     ("pool available (cross-checked)", [r for r in rows if r["pool_before"] > 0])):
        ps, t, echo = part(rs)
        cross = sum(1 for p in ps if (p.get("proof") or {}).get("cross_tested"))
        lines.append(f"| {name} | {len(rs)} | {len(ps)} | {t.get('caught',0)} | {t.get('missed',0)} | {t.get('overfires',0)} | "
                     f"{t.get('mechanical',0)} | {t.get('n/a',0)} | {t['fp_rate']} | {echo} | {cross} |")
    foreign = sum(1 for r in rows for p in r["props"] if (p.get("proof") or {}).get("foreign_overfire"))
    lines += ["", f"Rules that passed their own good case but flagged a good case from ANOTHER session: {foreign}.",
              "Statuses are one model's reading of one or two cases (see ROADMAP, known limits)."]
    out = C.HOME / "backfill_report.md"; out.write_text("\n".join(lines) + "\n"); print("\n".join(lines)); print(f"-> {out}")

if __name__ == "__main__":
    main()
