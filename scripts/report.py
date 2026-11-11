"""Proof layer, part 2b: the effectiveness report (Markdown), rewritten at every harvest run from ledger.json and
state/skill_usage.json. No tokens: local data only. Written to <data dir>/effectiveness.md, or to report_path.

Per skill (every <skills dir>/*/SKILL.md) and per saved memory rule of the ledger:
  saved on | used (n, last, last 30 days) | runs without recurrence / recurrences | status
Status (first match wins):
  strengthen  a saved rule's failure class came back and the rule has not been strengthened since
  retire      no use in retire_after_days days, the skill is older than that, and the transcripts cover that window
  unused      same with observe_days days
  new         younger than observe_days, or the transcripts on disk cover less than that
  useful      used in the last observe_days days and no open recurrence
Limits (also written in the report): a prevented failure leaves no trace, so "prevented" is measured as harvest runs after
the save without a recurrence; Claude Code deletes old transcripts, so usage history starts at the oldest transcript still
on disk and grows from the first scan on (the index keeps the counts).
CLI: report.py [--print]"""
import datetime as dt, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import ledger as L

DAY = 86400
ORDER = {"strengthen": 0, "retire": 1, "unused": 2, "new": 3, "useful": 4}

def _ts(iso):
    try: return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except Exception: return 0.0

def _born(p):
    st = p.stat(); return getattr(st, "st_birthtime", None) or st.st_mtime

def _week(t):
    y, w, _ = dt.datetime.fromtimestamp(t).isocalendar(); return f"{y}-W{w:02d}"

def _d(t): return time.strftime("%Y-%m-%d", time.localtime(t)) if t else "—"

def status_label(st, cfg=None):
    cfg = cfg or C.config()
    return {"strengthen": C.t("st_strengthen"), "retire": C.t("st_retire"), "unused": C.t("st_unused", days=cfg["observe_days"]),
            "new": C.t("st_new"), "useful": C.t("st_useful")}.get(st, st)

def rows(now=None, cfg=None):
    now, cfg = now or time.time(), cfg or C.config()
    observe, retire = cfg["observe_days"], cfg["retire_after_days"]
    led, idx = L.load(), C.load(C.USAGE, None) or {}
    window = (now - _ts(idx.get("oldest") or "")) / DAY if idx.get("oldest") else 0.0
    by_target = {}
    for e in led["entries"]: by_target.setdefault(e.get("target"), []).append(e)
    items, seen, out = [], set(), []
    for d in C.skills_dirs(cfg=cfg):
        items += [(p.parent.name, "skill", p) for p in sorted(d.glob("*/SKILL.md"))]
    items += [(e["target"], "memory", None) for e in led["entries"] if e.get("kind") == "memory_rule"]
    for name, kind, path in items:
        if (name, kind) in seen: continue
        seen.add((name, kind))
        ents = [e for e in by_target.get(name, []) if (e.get("kind") == "memory_rule") == (kind == "memory")]
        saved = min((e["saved_at"] for e in ents), default=None)
        born = saved or (_born(path) if path else now)
        if kind == "skill":
            u = L.skill_usage(idx, name)
        else:
            m = (idx.get("memory") or {}).get(name) or {}
            u = {"n": m.get("n", 0), "last": m.get("last", ""), "by": m.get("by", {}), "weeks": m.get("weeks", {})}
        last = _ts(u["last"]) if u["last"] else 0.0
        recent = sum(v for k, v in u["weeks"].items() if k >= _week(now - observe * DAY))
        recs = [r for e in ents for r in e.get("recurrences", [])]
        open_recs = [r for r in recs if not r.get("closed")]
        rec_runs = {r.get("run") for r in recs}
        runs_after = sum(1 for r in led["runs"] if saved and r["at"] > saved and r["at"] not in rec_runs)
        age, idle = (now - born) / DAY, (now - last) / DAY if last else 1e9
        if open_recs: status = "strengthen"
        elif idle >= retire and age >= retire and window >= retire: status = "retire"
        elif idle >= observe and age >= observe and window >= observe: status = "unused"
        elif idle >= observe: status = "new"
        else: status = "useful"
        out.append({"name": name, "kind": kind, "saved": saved, "born": born, "n": u["n"], "last": u["last"][:10], "recent": recent,
                    "by": u["by"], "recurrences": len(recs), "open": len(open_recs), "runs_after": runs_after if saved else None,
                    "ledger": [e["id"] for e in ents], "status": status, "idle_days": None if not last else round(idle)})
    return out, window, idx

def retire_candidates(now=None):
    return [r for r in rows(now)[0] if r["status"] == "retire"]

def render(now=None, cfg=None):
    cfg = cfg or C.config()
    rs, window, idx = rows(now, cfg)
    rs.sort(key=lambda r: (ORDER.get(r["status"], 9), -r["n"], r["name"]))
    lines = [f"# {C.t('report_title', date=time.strftime('%Y-%m-%d %H:%M'))}", "", C.t("report_intro"), "",
             "- " + C.t("report_window", oldest=(idx.get("oldest") or "?")[:10], days=f"{window:.0f}",
                        state=C.t("scan_complete") if idx.get("complete") else C.t("scan_partial")),
             "- " + C.t("report_used_def"), "- " + C.t("report_runs_def"), "",
             C.t("report_cols", days=cfg["observe_days"]), "|---|---|---|---|---|---|---|---|---|"]
    for r in rs:
        by = ", ".join(f"{k} {v}" for k, v in sorted(r["by"].items()))
        saved = _d(r["saved"]) if r["saved"] else C.t("report_before_ledger", date=_d(r["born"]))
        lines.append(f"| {r['name']} | {C.t('kind_skill') if r['kind'] == 'skill' else C.t('kind_memory')} | {saved} | {r['n']}"
                     f"{f' ({by})' if by else ''} | {r['last'] or '—'} | {r['recent']} | "
                     f"{r['runs_after'] if r['runs_after'] is not None else '—'} | {r['recurrences']} ({r['open']}) | {status_label(r['status'], cfg)} |")
    led = L.load()
    recs = [(e, x) for e in led["entries"] for x in e.get("recurrences", [])]
    if recs:
        lines += ["", f"## {C.t('report_recurrences')}",
                  *[f"- {_d(x['at'])} · {e['id']} \"{e.get('title')}\" ({e.get('target')}): \"{x['failure_quote'][:220]}\""
                    f"{C.t('report_closed') if x.get('closed') else ''}" for e, x in recs]]
    return "\n".join(lines) + "\n"

def write(now=None):
    cfg = C.config()
    p = C.report_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".md.tmp"); tmp.write_text(render(now, cfg)); os.replace(tmp, p)
    return str(p)

if __name__ == "__main__":
    path = write()
    print(open(path).read() if "--print" in sys.argv else path)
