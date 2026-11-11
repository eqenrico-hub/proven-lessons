"""Proof layer, part 2: does a saved rule keep working, and are the skills used at all?

ledger.json (in the data dir): one entry per proposal you SAVED (written by mark.py, never by the runner):
  {id L<n>, proposal "<file>#<pid>", kind, target, title, saved_at, signature (canonical sentence of the failure class it
   prevents), keywords, rule (the saved text), proof (status when saved), recurrences [...], strengthened [...]}
  + "runs": timestamps of harvest runs -> "runs without recurrence" per entry.
Recurrences: the harvest call gets the signatures (texts only, few tokens) and returns the new failures that belong to a
saved rule's class; the runner records them here and turns each into a strengthening proposal (verified like any other).

Skill usage (no tokens, local read only): incremental scan of the transcripts in <claude config dir>/projects (main +
subagents):
  tool   = tool_use name "Skill" (input.skill)
  read   = Read tool_use on .../<skill>/SKILL.md
  bash   = Bash command naming .../skills/<skill>/SKILL.md explicitly (no globs)
  slash  = the user typed /<skill> (<command-name>/<skill></command-name>)
  memory = Read of an auto-memory topic file (memory/<stem>.md), for saved memory rules
Each event is counted once (tool_use id / message uuid), per ISO week, with the last use. Per-file byte offsets make every
scan incremental; a time budget stops a long first scan and the next run resumes it.
CLI: ledger.py --scan [--budget S]   |   ledger.py --show"""
import datetime as dt, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

SCAN_BUDGET_S = 240
PREFILTER = (b'"Skill"', b"SKILL.md", b"<command-name>", b"/memory/")
NOISE = (b'{"type":"api-request', b'{"type":"file-history', b'{"type":"queue-operation', b'{"type":"tools-used')
CMD = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")
BASH_SKILL = re.compile(r"skills/([\w.-]+)/SKILL\.md")

# ---------------------------------------------------------------- ledger
def load():
    d = C.load(C.LEDGER, None) or {}
    d.setdefault("entries", []); d.setdefault("runs", []); d.setdefault("next", 1)
    return d

def find(d, lid):
    return next((e for e in d["entries"] if e["id"] == lid), None)

def record_saved(file, ids):
    """mark.py: the proposals you saved -> ledger. A saved strengthening proposal updates its entry instead."""
    pf = C.load(file) or {}
    props = {p.get("id"): p for p in pf.get("proposals", [])}
    d, now, done = load(), time.time(), []
    for pid in ids:
        p = props.get(pid)
        if not p: continue
        ref = f"{file}#{pid}"
        if any(e.get("proposal") == ref for e in d["entries"]) or any(ref == s.get("proposal") for e in d["entries"] for s in e.get("strengthened", [])):
            continue                                                  # already recorded (mark.py run twice)
        proof = (p.get("proof") or {}).get("status")
        if p.get("kind") == "retire_or_merge":
            d.setdefault("retire_decisions", []).append({"at": now, "target": p.get("target"), "proposal": ref}); done.append(pid); continue
        e = find(d, p.get("strengthens")) if p.get("strengthens") else None
        if e:
            e.setdefault("strengthened", []).append({"at": now, "proposal": ref, "draft": p.get("draft"), "proof": proof})
            e["rule"] = (e.get("rule") or "").rstrip() + "\n\n" + (p.get("draft") or "").strip()
            for r in e.get("recurrences", []): r["closed"] = r.get("closed") or now   # strengthened: these are dealt with
            done.append(pid); continue
        lid = f"L{d['next']}"; d["next"] += 1
        d["entries"].append({"id": lid, "proposal": ref, "kind": p.get("kind"), "target": p.get("target"), "title": p.get("title"),
                             "saved_at": now, "signature": p.get("signature") or "", "keywords": p.get("keywords") or [],
                             "rule": p.get("draft") or "", "proof": proof, "recurrences": [], "strengthened": []})
        done.append(pid)
    C.save(C.LEDGER, d)
    return done

def prompt_text(d=None):
    """Saved rules for the harvest prompt: id | kind -> target | signature | keywords (texts only)."""
    d = d or load()
    rows = [f"- {e['id']} | {e.get('kind')} -> {e.get('target')} | {e.get('signature') or e.get('title')} | kw: {', '.join(e.get('keywords') or [])}"
            for e in d["entries"] if e.get("signature") or e.get("title")]
    return "\n".join(rows) or "(none yet)"

def add_recurrence(lid, sid, quote, ref, run_at=None):
    d = load(); e = find(d, lid)
    if not e: return False
    q = (quote or "").strip()
    if any(r.get("failure_quote", "").strip() == q for r in e.get("recurrences", [])): return False
    e.setdefault("recurrences", []).append({"at": time.time(), "run": run_at, "session": sid, "failure_quote": q[:600], "proposal": ref})
    C.save(C.LEDGER, d); return True

def note_run(sid, run_at=None):
    d = load(); d["runs"].append({"at": run_at or time.time(), "session": sid}); d["runs"] = d["runs"][-2000:]; C.save(C.LEDGER, d)

# ---------------------------------------------------------------- usage scan
def _week(ts):
    try:
        y, w, _ = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).isocalendar(); return f"{y}-W{w:02d}"
    except Exception:
        return "?"

def _bump(bucket, name, src, ts):
    s = bucket.setdefault(name, {"n": 0, "by": {}, "weeks": {}, "last": "", "first": ""})
    s["n"] += 1; s["by"][src] = s["by"].get(src, 0) + 1
    wk = _week(ts); s["weeks"][wk] = s["weeks"].get(wk, 0) + 1
    if ts and ts > s["last"]: s["last"] = ts
    if ts and (not s["first"] or ts < s["first"]): s["first"] = ts

def _events(d):
    """One transcript line -> [(bucket, name, source, dedupe key, timestamp)]"""
    out, ts = [], d.get("timestamp") or ""
    msg = d.get("message") or {}
    c = msg.get("content")
    if d.get("type") == "assistant" and isinstance(c, list):
        for b in c:
            if not isinstance(b, dict) or b.get("type") != "tool_use": continue
            name, inp, bid = b.get("name"), b.get("input") or {}, b.get("id")
            if name == "Skill" and inp.get("skill"):
                out.append(("skills", str(inp["skill"]).lstrip("/"), "tool", bid))
            elif name == "Read":
                fp = str(inp.get("file_path") or "").replace("\\", "/")
                if fp.endswith("/SKILL.md"): out.append(("skills", os.path.basename(os.path.dirname(fp)), "read", bid))
                elif "/memory/" in fp and fp.endswith(".md") and not fp.endswith("MEMORY.md"):
                    out.append(("memory", os.path.basename(fp)[:-3], "read", bid))
            elif name == "Bash":
                cmd = str(inp.get("command") or "")
                for m in set(BASH_SKILL.findall(cmd)):
                    if "*" not in m: out.append(("skills", m, "bash", f"{bid}:{m}"))
    elif d.get("type") == "user" and not d.get("isSidechain"):
        t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in (c or []) if isinstance(x, dict) and x.get("type") == "text")
        for m in CMD.findall(t or "")[:1]:
            out.append(("slash", m, "slash", d.get("uuid") or f"{ts}:{m}"))
    return [(b, n, s, k, ts) for b, n, s, k in out]

def _own_slug():
    """Transcripts of our own headless calls (if the CLI kept any) live under a project named after the data dir."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(C.HOME))

def skill_names():
    return {p.parent.name for d in C.skills_dirs() for p in d.glob("*/SKILL.md")}

def scan_usage(budget_s=SCAN_BUDGET_S, projects=None):
    """Incremental. Returns the usage index (also saved in state/skill_usage.json)."""
    projects = projects or C.projects_dir()
    idx = C.load(C.USAGE, None) or {}
    for k, v in (("files", {}), ("seen", []), ("skills", {}), ("memory", {}), ("slash", {}), ("oldest", ""), ("created", time.time())):
        idx.setdefault(k, v)
    seen, t0, done_all, own = set(idx["seen"]), time.time(), True, _own_slug()
    files = sorted(projects.glob("*/*.jsonl")) + sorted(projects.glob("*/*/subagents/*.jsonl"))
    for f in files:
        if f.relative_to(projects).parts[0] == own: continue
        if time.time() - t0 > budget_s: done_all = False; break
        try: size = f.stat().st_size
        except OSError: continue
        key = str(f); prev = idx["files"].get(key, 0)
        if size == prev: continue
        if size < prev: prev = 0                                  # file was rewritten: rescan (events are deduplicated)
        pos = prev
        with open(f, "rb") as fh:
            fh.seek(prev)
            for line in fh:
                if not line.endswith(b"\n"): break                # half-written last line: next scan
                pos += len(line)
                if line.startswith(NOISE) or b'"attachment":{' in line[:300]: continue
                if not any(m in line for m in PREFILTER): continue
                try: d = json.loads(line)
                except Exception: continue
                for bucket, name, src, k, ts in _events(d):
                    if not k or k in seen: continue
                    seen.add(k); _bump(idx[bucket], name, src, ts)
        idx["files"][key] = pos
        try:                                                      # observable window: oldest transcript still on disk
            with open(f, "rb") as fh: first = json.loads(fh.readline() or b"{}")
            ts = first.get("timestamp") or ""
            if ts and (not idx["oldest"] or ts < idx["oldest"]): idx["oldest"] = ts
        except Exception:
            pass
    names = skill_names()                                         # /name counts for the skill with that name
    idx["slash_as_skill"] = {n: v for n, v in idx["slash"].items() if n.split(":")[-1] in names}
    idx["seen"] = sorted(seen); idx["complete"] = done_all; idx["scanned_at"] = time.time()
    C.save(C.USAGE, idx)
    return idx

def skill_usage(idx, name):
    """Merged usage of a skill: Skill tool + SKILL.md reads + bash reads + slash. -> {"n", "last", "by", "weeks"}"""
    out = {"n": 0, "last": "", "by": {}, "weeks": {}}
    for bucket in ("skills", "slash_as_skill"):
        for key, src in ((idx or {}).get(bucket) or {}).items():
            if key != name and key.split(":")[-1] != name: continue      # plugin skills are "plugin:name"
            out["n"] += src["n"]; out["last"] = max(out["last"], src.get("last") or "")
            for k, v in src.get("by", {}).items(): out["by"][k] = out["by"].get(k, 0) + v
            for k, v in src.get("weeks", {}).items(): out["weeks"][k] = out["weeks"].get(k, 0) + v
    return out

if __name__ == "__main__":
    if "--scan" in sys.argv:
        b = float(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else SCAN_BUDGET_S
        t = time.time(); i = scan_usage(b)
        print(f"scanned in {time.time()-t:.1f}s, complete={i['complete']}, skills={len(i['skills'])}, oldest={i['oldest']}")
    else:
        print(json.dumps(load(), ensure_ascii=False, indent=1)[:6000])
