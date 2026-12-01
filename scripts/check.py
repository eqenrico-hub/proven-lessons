#!/usr/bin/env python3
"""SessionStart / UserPromptSubmit hook.
(1) SessionStart: remember this session's transcript, cwd and model (the harvest uses the same model by default).
(2) Keeps the harvest alive: if this session has a queued harvest and no runner is working, restart it (at most every 10
    minutes); after max_tries failures, tell the user once.
(3) When the proposals of THIS session are ready (or those of a session that was closed) and the user has not decided yet,
    inject context so Claude asks the user, with a multi-select question, which ones to save. Re-asks after
    reask_after_prompts prompts if the user said "later". Never blocks: errors are logged, exit 0.
Proof layer: each option's label carries the outcome of the test on its failure; code checks in a draft are tested by
Claude in the chat on the real files BEFORE saving (never automatically); once a month the question also offers
"retire or merge" for skills unused for retire_after_days days (local data only)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def _short(s, n):
    s = " ".join(str(s or "").split()); return s if len(s) <= n else s[:n - 1] + "…"

def _line(x):
    try:
        import verify as V
        mark = V.label(x)
    except Exception:
        mark = ""
    case = x.get("case") or {}
    fail = f" | {C.t('failure')}: \"{_short(case.get('failure'), 160)}\"" if case.get("failure") else ""
    reason = (((x.get("proof") or {}).get("positive") or {}).get("reason") or "")
    extra = (" [CODE CHECK: test it before saving]" if x.get("code_check") else "") + (f" [strengthens {x['strengthens']}]" if x.get("strengthens") else "")
    return (f"  - {x['id']} [{x['kind']} -> {x['target']}] " + (f"{mark} · " if mark else "") + f"{x.get('title')}: {x.get('why')}"
            + fail + (f" | {C.t('checker')}: {_short(reason, 160)}" if reason else "") + extra)

def _retire_offer(p, d):
    """Once a month (ledger last_retire_offer), add "retire or merge" options for the candidates to this question."""
    try:
        import ledger as L, report as R
        led = L.load()
        if time.time() - led.get("last_retire_offer", 0) < C.config()["observe_days"] * R.DAY: return
        cands = R.retire_candidates()
        led["last_retire_offer"] = time.time(); C.save(C.LEDGER, led)
        if not cands: return
        ids = {x.get("id") for x in d.get("proposals", [])}
        for i, r in enumerate(cands[:4], 1):
            rid = f"r{i}"
            while rid in ids: rid += "x"
            days = r["idle_days"] if r["idle_days"] is not None else C.t("retire_never")
            d["proposals"].append({"id": rid, "kind": "retire_or_merge", "target": r["name"], "title": C.t("retire_title", name=r["name"]),
                                   "why": C.t("retire_why", days=days, n=r["n"]), "proof": {"status": "n/a"}})
        C.save(p, d)
    except Exception as e:
        C.log(f"retire offer ERROR {e!r}"[:300])

def instructions(p, d, sid):
    """The context that makes Claude ask the decision question for one proposals file."""
    lst = "\n".join(_line(x) for x in d.get("proposals", []))
    proofed = any((x.get("proof") or {}).get("status") for x in d.get("proposals", []))
    marks = " / ".join(C.t(k) for k in ("mark_caught", "mark_missed", "mark_overfires", "mark_mechanical", "mark_na"))
    skills, retired = C.CLAUDE_HOME / "skills", C.CLAUDE_HOME / "skills_retired"
    mark = f'"{C.PY}" "{C.CODE / "mark.py"}" "{p}" --saved <ids> --rejected <ids>'
    return (("SKILL HARVEST READY (automatic, from earlier in this chat). " if d.get("session_id") == sid else
             f"SKILL HARVEST READY from ANOTHER chat that was closed (session {str(d.get('session_id', ''))[:8]}); say so in the question. ") +
            "These are proposals only; nothing has been saved, and the user always decides.\n"
            f"File: {p}\nMarkdown: {d.get('note')}\n{lst}\n"
            "Do this in your reply: after handling what the user just asked, ask them with AskUserQuestion (multiSelect; at most 4 "
            "options per question, use more questions if needed; label = " +
            (f"the outcome mark ({marks}) + the title; description = why + which failure it was tested on + kind/target" if proofed else
             "the title; description = why + kind/target") +
            f") which ones to save. Write the question in {C.config().get('language') or 'English'}. Then, ONLY for the ones they pick: "
            f"new_skill -> write {skills}/<target>/SKILL.md from the 'draft' in the file (check the name is free); extend_skill -> "
            "append the draft section to the SKILL.md of <target> (find it among the user's skills); memory_rule -> save it the "
            "way this user keeps standing rules (their auto-memory, or ask: project CLAUDE.md or user CLAUDE.md); retire_or_merge -> "
            f"ask which: retire (move the folder to {retired}/, nothing is deleted) or merge into which skill, and do only that. "
            "ORDER AND WARNINGS: list the proposals that catch their failure first. Do not recommend a proposal marked as also flagging "
            "a good case (or a good case from another session): such rules make the assistant tiptoe around normal work and usually get "
            "deleted within a week; say so in its description. A 'caught' mark with 'echo risk' means the rule may only repeat its own "
            "chat: say so. MECHANICAL ones (a check a program can decide) were not judged by a model: offer to install the check as a "
            "hook in the user's settings instead of a CLAUDE.md line, and only after the user picks it, run it here on the files of its "
            "case: it must flag the failure and pass the good case before you save it. "
            "CODE CHECKS: if a picked draft contains a script, regex or test (code_check true, or code in the draft), it was NEVER "
            "executed by the harvest: before saving, run it yourself here on the real file(s) of its case ('case' -> 'artifacts'): "
            "it must flag the failure and pass the good case; show the result and save it only if it behaves, otherwise say so and "
            "fix it with the user. REWRITTEN rules (label says 'only after the automatic rewrite'): the checker rewrote the draft "
            "after it failed its case; when one is picked, show 'draft_original' vs 'draft' and save the version the user chooses. "
            f"Finally run: {mark} (it also records the saved ones in the ledger that measures whether they work). If the user says "
            "'later', save nothing; the question comes back later.")

def pending(sid):
    """Proposals files to offer in this session: its own, plus ready files of CLOSED sessions (claimed first-come, so two
    open chats never both ask)."""
    own = sorted((C.PROPS / sid).glob("*.json")) if (C.PROPS / sid).exists() else []
    orphans = []
    for p in sorted(C.PROPS.glob("*/*.json")):
        if p.parent.name == sid: continue
        d = C.load(p) or {}
        if d.get("status") == "ready" and d.get("ended") and d.get("claimed_by") in (None, sid):
            if d.get("claimed_by") is None:
                d["claimed_by"] = sid; C.save(p, d)
                if (C.load(p) or {}).get("claimed_by") != sid: continue
            orphans.append(p)
    return own + orphans

def main():
    if os.environ.get(C.CHILD_ENV): return
    data = json.loads(sys.stdin.read() or "{}")
    sid, event = data.get("session_id"), data.get("hook_event_name") or "UserPromptSubmit"
    if not sid: return
    if C.is_app_session(data.get("transcript_path")): return   # never inject the question into an app's `claude -p` prompt
    cfg = C.config()
    if event == "SessionStart":
        st = C.load(C.STATE / f"{sid}.json", {}) or {}
        upd = {k: v for k, v in (("transcript", data.get("transcript_path")), ("cwd", data.get("cwd")), ("model", data.get("model"))) if v}
        if any(st.get(k) != v for k, v in upd.items()): C.save(C.STATE / f"{sid}.json", {**st, **upd})
    notes = []
    q = C.load(C.QUEUE / f"{sid}.json")
    if q:
        if q.get("failed"):
            if not q.get("failure_told"):
                notes.append(f"The automatic skill harvest of this session FAILED {q.get('tries')} times (last error: {q.get('last_error')}). "
                             f"Tell the user in one line; it can be retried with /proven-lessons:harvest retry (or: \"{C.PY}\" \"{C.CODE / 'retry.py'}\" {sid}).")
                q["failure_told"] = True; C.save(C.QUEUE / f"{sid}.json", q)
        elif not C.runner_alive() and time.time() - q.get("last_kick", 0) > 600:
            q["last_kick"] = time.time(); C.save(C.QUEUE / f"{sid}.json", q); C.start_runner(); C.log(f"kick runner for {sid}")
    for p in pending(sid):
        d = C.load(p) or {}
        if d.get("status") != "ready": continue
        d["prompts_since_ask"] = d.get("prompts_since_ask", 0) + 1
        if d.get("asked_at") and d["prompts_since_ask"] < int(cfg["reask_after_prompts"]):
            C.save(p, d); continue
        d["asked_at"], d["prompts_since_ask"] = time.time(), 0
        C.save(p, d)
        _retire_offer(p, d)
        notes.append(instructions(p, d, sid))
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": "\n\n".join(notes)}}))

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        try: C.log(f"check ERROR {e!r}")
        except Exception: pass
    sys.exit(0)
