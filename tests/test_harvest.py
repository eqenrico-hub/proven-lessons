"""Offline tests of the harvest + proof layer. NO live Claude calls: synthetic answers (tests/recorded/, written by
tests/make_recorded.py) are replayed, and unit tests use hand-written answers. Everything runs in a temporary sandbox
(CLAUDE_CONFIG_DIR / PROVEN_LESSONS_HOME point into it); your real ~/.claude is never read or written.
  python3 -m unittest discover -s tests -v      (or: python3 -m pytest tests)"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPTS = ROOT / "scripts"
SBX = pathlib.Path(tempfile.mkdtemp(prefix="proven_lessons_test_"))
for k in list(os.environ):
    if k.startswith("PROVEN_LESSONS_"): os.environ.pop(k)
os.environ.update(CLAUDE_CONFIG_DIR=str(SBX / "claude"), PROVEN_LESSONS_HOME=str(SBX / "data"),
                  PROVEN_LESSONS_CLAUDE_BIN=str(SBX / "no-live-claude-in-tests"))
for name in ("session-harvest", "release-checklist", "ui-review", "old-unused"):
    (SBX / "claude" / "skills" / name).mkdir(parents=True)
    (SBX / "claude" / "skills" / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test skill {name}\n---\nbody\n")
sys.path.insert(0, str(SCRIPTS)); sys.path.insert(0, str(HERE))
import common as C, runner, verify as V, ledger as L, report as R, check, enqueue
import fixture_session as F

HAVE_FFMPEG = shutil.which("ffmpeg") is not None
REC = HERE / "recorded"
IMAGES = F.images(SBX / "media")
HAVE_IMAGES = all(IMAGES[:2])

def fresh():
    """Empty sandbox data (code and skills stay)."""
    for p in (C.HOME, C.CLAUDE_HOME / "projects"):
        shutil.rmtree(p, ignore_errors=True)
    C.HOME.mkdir(parents=True)

def replay():
    """ask() that returns the recorded answers in order, checking the call kind; records what it was given."""
    seq = [json.loads(p.read_text()) for p in sorted(REC.glob("*.json"))]
    calls = []
    def ask(content, what="harvest", sid=""):
        calls.append({"what": what, "content": content})
        a = seq.pop(0)
        assert a["what"] == what, f"expected a {a['what']} call, got {what}"
        return json.loads(re.search(r"\{.*\}", a["answer"], re.S).group(0))
    return ask, calls

def size_of(jpg):
    try:
        from PIL import Image
        with Image.open(jpg) as im: return im.size
    except ImportError:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(jpg)], capture_output=True, text=True)
        return tuple(int(x) for x in r.stdout.strip().split(","))


class Outcome(unittest.TestCase):
    def test_table(self):
        y, n = {"flags": True}, {"flags": False}
        self.assertEqual(V.outcome(y, n), "caught")
        self.assertEqual(V.outcome(y, None), "caught")
        self.assertEqual(V.outcome(n, n), "missed")
        self.assertEqual(V.outcome(n, y), "missed")
        self.assertEqual(V.outcome(y, y), "overfires")
        self.assertEqual(V.outcome(None, n), "error")

    def test_labels(self):
        self.assertTrue(V.label({"proof": {"status": "caught", "negative_tested": True}}).startswith("✓"))
        self.assertIn("no negative case", V.label({"proof": {"status": "caught", "negative_tested": False}}))
        self.assertTrue(V.label({"proof": {"status": "missed"}}).startswith("✗"))
        self.assertTrue(V.label({"proof": {"status": "overfires"}}).startswith("⚠"))
        self.assertTrue(V.label({"proof": {"status": "n/a"}}).startswith("—"))

    def test_rewrite_apply(self):
        self.assertEqual(V.apply_rewrite("a\nb", {"old": "b", "new": "c"}), "a\nc")
        self.assertEqual(V.apply_rewrite("a", {"old": "", "new": "c"}), "a\nc")
        self.assertEqual(V.apply_rewrite("a", {"old": "zz", "new": "c"}), "a\nc")


class Blinding(unittest.TestCase):
    def test_labels_map_back_whatever_the_order(self):
        """A/B order comes from a hash; verdicts must map back to failure / good case either way."""
        for pid in ("p1", "p2", "p3", "p4"):
            p = {"id": pid, "title": "t", "draft": "rule", "case": {"failure": "bad thing", "artifacts": [], "negative": {"text": "good thing", "artifacts": []}}}
            blocks, key, _ = V.build([p], tempfile.mkdtemp(dir=SBX))
            txt = blocks[-1]["text"]
            pos = [k for k, v in key["R1"].items() if v == "pos"][0]
            neg = [k for k, v in key["R1"].items() if v == "neg"][0]
            self.assertIn(f"CASE {pos}:\nbad thing", txt)
            self.assertNotIn("positive", txt.split("=== R1 ===")[1].lower())      # the checker is not told which is the failure
            ans = {"results": [{"rule": "R1", "cases": [{"case": pos, "flags": True}, {"case": neg, "flags": False}]}]}
            r = V.read_answer(ans, key)[pid]
            self.assertEqual(V.outcome(r["pos"], r["neg"]), "caught")
        orders = {V._order({"id": f"p{i}", "title": "t"}) for i in range(12)}
        self.assertEqual(len(orders), 2, "the failure must not always be case A")

    def test_no_proposal_metadata_reaches_the_checker(self):
        p = {"id": "p1", "title": "SECRET-TITLE", "why": "SECRET-WHY", "evidence": ["SECRET-EVIDENCE"], "draft": "rule text",
             "case": {"failure": "f", "artifacts": [], "negative": None}}
        blocks, _, _ = V.build([p], tempfile.mkdtemp(dir=SBX))
        self.assertNotIn("SECRET", json.dumps(blocks))


class Controls(unittest.TestCase):
    """Critiques from the Reddit thread: echo of the source chat, over-flags weigh more than misses, mechanical rules are hooks."""
    def mk(self, pid="p1", rule="never touch files nobody asked about", foreign=None, **kw):
        return {"id": pid, "title": pid, "draft": rule, **kw, "case": {"failure": "the agent rewrote src/app/main.py unasked", "artifacts": [],
                "negative": {"text": "ok edit", "artifacts": []}, "foreign": foreign or []}}

    def answer(self, flag_fn):
        def ask(blocks, what):
            txt = blocks[-1]["text"]; res = []
            for rid in re.findall(r"=== (R\d+) ===", txt):
                res.append({"rule": rid, "cases": [{"case": c, "flags": flag_fn(body)} for c, body in re.findall(rf"CASE ({rid}-[ABC]):\n(.*)", txt)], "rewrite": None})
            return {"results": res}
        return ask

    def test_echo_check_is_deterministic(self):
        e = V.echo_check("Never edit src/app/main.py unasked", "the agent rewrote src/app/main.py unasked")
        self.assertTrue(e["risk"]); self.assertIn("src/app/main.py", e["shared"])
        self.assertFalse(V.echo_check("Run the suite before saying done", "e2e tests were skipped")["risk"])
        self.assertFalse(V.echo_check("Stop a job that grows past 4 gb. Check the chat.", "the job reached 4 gb in the chat.")["risk"])   # one number, a plain word before a full stop
        self.assertTrue(V.echo_check("Cap at 400 mb or 5 gb", "it reached 400 mb and 5 gb")["risk"])                                      # two copied numbers

    def test_foreign_good_case_is_a_blind_third_case_and_overflag_is_reported(self):
        p = self.mk(foreign=[{"text": "ZZ fine rename in another repo", "sid": "other"}])
        blocks, key, _ = V.build([p], tempfile.mkdtemp(dir=SBX))
        self.assertEqual(sorted(v for k, v in key["R1"].items() if k != "pid"), ["neg", "pos", "xneg"])
        self.assertNotIn("foreign", blocks[-1]["text"].lower().split("=== r1 ===")[1])
        V.verify_all([p], self.answer(lambda body: body.startswith("the agent") or body.startswith("ZZ")), rewrite=False)
        self.assertEqual(p["proof"]["status"], "overfires"); self.assertTrue(p["proof"]["foreign_overfire"])
        self.assertIn("ANOTHER session", V.label(p))

    def test_no_foreign_case_is_said_not_hidden(self):
        p = self.mk()
        V.verify_all([p], self.answer(lambda body: body.startswith("the agent")), rewrite=False)
        self.assertEqual(p["proof"]["status"], "caught"); self.assertFalse(p["proof"]["cross_tested"])
        self.assertIn("not cross-checked", V.label(p))

    def test_mechanical_rule_gets_no_model_call(self):
        p = self.mk(rule="Block imports of requests```python\nimport re\n```", check_kind="mechanical", code_check=True)
        calls = []
        V.verify_all([p], lambda b, w: calls.append(w) or {"results": []})
        self.assertEqual(calls, []); self.assertEqual(p["proof"]["status"], "mechanical")
        self.assertIn("hook", V.label(p))
        q = self.mk(rule="no code here", check_kind="mechanical")                      # tagged mechanical but no check in the draft
        self.assertTrue(V.testable(q))

    def test_tally_separates_overflags_and_gives_the_rate(self):
        ps = [{"proof": {"status": s}} for s in ("caught", "caught", "missed", "overfires", "mechanical", "n/a")]
        t = V.tally(ps)
        self.assertEqual((t["caught"], t["missed"], t["overfires"], t["mechanical"]), (2, 1, 1, 1)); self.assertEqual(t["fp_rate"], 0.25)

    def test_pool_picks_hardest_good_case_of_another_session(self):
        fresh()
        V.pool_add("s1", [{"case": {"negative": {"text": "rewrote the unrelated billing module as asked"}}},
                          {"case": {"negative": {"text": "banana smoothie recipe"}}}])
        V.pool_add("s2", [{"case": {"negative": {"text": "own session case about files"}}}])
        got = V.pool_pick("s2", "never touch files nobody asked about", "rewrote main.py unasked")
        self.assertEqual(got[0]["sid"], "s1"); self.assertIn("billing", got[0]["text"])
        self.assertEqual(V.pool_pick("s1", "x", "y")[0]["sid"], "s2")
        self.assertEqual(V.pool_pick("only", "x", "y")[0]["sid"] in ("s1", "s2"), True)


class MalformedJson(unittest.TestCase):
    def test_one_retry_then_a_clear_error(self):
        outs = iter(['{"a": 1 "b": 2}', '{"a": 1}'])
        def fake(cmd, **kw):
            res = {"type": "result", "is_error": False, "result": next(outs), "usage": {"input_tokens": 1, "output_tokens": 1}, "total_cost_usd": 0}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(res) + "\n", "")
        real = runner.subprocess.run; runner.subprocess.run = fake
        try:
            self.assertEqual(runner.ask_claude("x", "harvest", "s"), {"a": 1})                 # first malformed, second good
            outs = iter(['{"a": 1 "b": 2}', '{"a": 1 "b": 2}'])
            with self.assertRaisesRegex(RuntimeError, "bad JSON from harvest"): runner.ask_claude("x", "harvest", "s")
        finally:
            runner.subprocess.run = real


class VerifyCalls(unittest.TestCase):
    def mk(self, pid, neg=True):
        return {"id": pid, "title": pid, "draft": f"rule {pid}", "case": {"failure": f"fail {pid}", "artifacts": [],
                "negative": {"text": "ok", "artifacts": []} if neg else None}}

    def test_one_call_for_all_and_one_reverify(self):
        props = [self.mk("p1"), self.mk("p2"), self.mk("p3", neg=False), {"id": "p4", "title": "pref", "draft": "x", "case": None}]
        calls = []
        def ask(blocks, what):
            calls.append(what); txt = blocks[-1]["text"]
            res = []
            for rid in re.findall(r"=== (R\d+) ===", txt):
                cases = re.findall(rf"CASE ({rid}-[AB]):\n(.*)", txt)
                rule = re.search(rf"=== {rid} ===\nRULE:\n(.*?)\nCASE", txt, re.S).group(1)
                out = []
                for c, body in cases:
                    is_fail = body.startswith("fail")
                    flags = is_fail and ("p2" not in rule or "fixed" in rule)     # p2 misses until rewritten
                    out.append({"case": c, "shows_defect": is_fail, "flags": flags, "rule_line": "", "reason": "r"})
                res.append({"rule": rid, "cases": out, "rewrite": {"old": "", "new": "fixed line"} if "p2" in rule and what == "verify" else None})
            return {"results": res}
        V.verify_all(props, ask)
        self.assertEqual(calls, ["verify", "reverify"])                    # 1 call for all + 1 re-verify, never 1 per proposal
        st = {p["id"]: p["proof"]["status"] for p in props}
        self.assertEqual(st, {"p1": "caught", "p2": "caught", "p3": "caught", "p4": "n/a"})
        p2 = props[1]
        self.assertTrue(p2["proof"]["rewritten"]); self.assertEqual(p2["proof"]["first_pass"]["status"], "missed")
        self.assertIn("fixed line", p2["draft"]); self.assertEqual(p2["draft_original"], "rule p2")
        self.assertFalse(props[2]["proof"]["negative_tested"])
        self.assertIn("only after the automatic rewrite", V.label(p2))

    def test_rewrite_that_still_misses_keeps_original(self):
        props = [self.mk("p1")]
        def ask(blocks, what):
            cases = re.findall(r"CASE (R1-[AB]):", blocks[-1]["text"])
            return {"results": [{"rule": "R1", "cases": [{"case": c, "flags": False} for c in cases], "rewrite": {"old": "", "new": "still bad"}}]}
        V.verify_all(props, ask)
        self.assertEqual(props[0]["proof"]["status"], "missed"); self.assertEqual(props[0]["draft"], "rule p1")
        self.assertEqual(props[0]["proof"]["rewrite_also_failed"], "missed")
        self.assertIn("misses its failure", V.label(props[0]))

    def test_reverify_failure_keeps_first_verdict(self):
        props = [self.mk("p1")]
        def ask(blocks, what):
            if what == "reverify": raise RuntimeError("usage limit")
            cases = re.findall(r"CASE (R1-[AB]):", blocks[-1]["text"])
            return {"results": [{"rule": "R1", "cases": [{"case": c, "flags": False} for c in cases], "rewrite": {"old": "", "new": "x"}}]}
        V.verify_all(props, ask)
        self.assertEqual(props[0]["proof"]["status"], "missed"); self.assertIn("rewrite_error", props[0]["proof"])

    @unittest.skipUnless(HAVE_IMAGES, "no Pillow or ffmpeg to draw the test images")
    def test_images_downscaled_and_deduplicated(self):
        bad, ok, vid = IMAGES
        case = {"failure": "f", "artifacts": [{"path": str(bad), "t": None}], "negative": {"text": "n", "artifacts": [{"path": str(ok), "t": None}]}}
        props = [{"id": "p1", "title": "a", "draft": "r1", "case": json.loads(json.dumps(case))},
                 {"id": "p2", "title": "b", "draft": "r2", "case": json.loads(json.dumps(case))}]
        blocks, key, media = V.build(props, tempfile.mkdtemp(dir=SBX))
        self.assertEqual(len([b for b in blocks if b["type"] == "image"]), 2)          # shared by both rules: attached once
        for _, jpg, _ in media.images:
            self.assertLessEqual(max(size_of(jpg)), V.IMG_PX)

    @unittest.skipUnless(HAVE_FFMPEG and IMAGES[2], "ffmpeg missing")
    def test_video_frames(self):
        vid = IMAGES[2]
        m = V.Media(tempfile.mkdtemp(dir=SBX))
        ids, _ = m.case([{"path": str(vid), "t": 1.5}])
        self.assertEqual(len(ids), 1)
        ids, _ = m.case([{"path": str(vid), "t": None}])                             # no moment: frames spread over the clip
        self.assertEqual(len(ids), 3)

    def test_send_images_off(self):
        m = V.Media(tempfile.mkdtemp(dir=SBX), send_images=False)
        ids, texts = m.case([{"path": str(SBX / "x.png"), "t": None}])
        self.assertEqual(ids, []); self.assertIn("send_images is off", texts[0])

    def test_verify_runs_no_proposed_code(self):
        """A draft full of code is only text: verify never starts anything except ffmpeg / ffprobe / sips."""
        started, real = [], subprocess.run
        marker = SBX / "PWNED"
        def spy(cmd, *a, **k):
            started.append(os.path.basename(cmd[0])); return real(cmd, *a, **k)
        V.subprocess.run = spy
        try:
            p = {"id": "p1", "title": "t", "draft": f"```bash\ntouch {marker}\n```\n```python\nopen('{marker}','w')\n```",
                 "code_check": True, "case": {"failure": "f", "artifacts": [{"path": str(IMAGES[0]), "t": None}] if IMAGES[0] else [], "negative": None}}
            V.verify_all([p], lambda b, w: {"results": [{"rule": "R1", "cases": [{"case": "R1-A", "flags": True}]}]})
        finally:
            V.subprocess.run = real
        self.assertTrue(set(started) <= {"ffmpeg", "ffprobe", "sips"}, started)
        self.assertFalse(marker.exists())


class Extraction(unittest.TestCase):
    def setUp(self): fresh()

    def test_excerpt_keeps_queued_user_and_peer_messages(self):
        tp = SBX / "t.jsonl"
        rows = [{"type": "attachment", "timestamp": "2026-01-01T10:00:00Z", "attachment": {"type": "queued_command", "prompt": "why is the build red"}},
                {"type": "attachment", "timestamp": "2026-01-01T10:01:00Z", "attachment": {"type": "queued_command", "prompt": "<agent-message from=\"x\">defect found</agent-message>"}},
                {"type": "attachment", "timestamp": "2026-01-01T10:02:00Z", "attachment": {"type": "queued_command", "prompt": "<task-notification>done</task-notification>"}},
                {"type": "user", "timestamp": "2026-01-01T10:03:00Z", "message": {"content": "why is the build red"}},
                {"type": "user", "timestamp": "2026-01-01T10:03:30Z", "message": {"content": "hi<system-reminder>secret context</system-reminder>"}},
                {"type": "attachment", "timestamp": "2026-01-01T10:04:00Z", "attachment": {"type": "deferred_tools_record"}}]
        tp.write_text("".join(json.dumps(r) + "\n" for r in rows))
        txt, n = runner.excerpt(str(tp), 0)
        self.assertEqual(n, 6)
        self.assertEqual(txt.count("USER: why is the build red"), 1)       # queued + normal line = counted once
        self.assertIn("PEER/AGENT (not the user):", txt); self.assertNotIn("task-notification", txt)
        self.assertNotIn("secret context", txt)

    def test_failures_main_and_subagent(self):
        tp = F.build(C.projects_dir(), *IMAGES[:2])
        txt, offs = runner.failures(str(tp), {})
        self.assertIn("MAIN SESSION failed tool calls", txt); self.assertIn("3 failed, 41 passed", txt)
        self.assertIn("SUBAGENT \"review the migration\"", txt); self.assertIn("e2e suite", txt)
        again, _ = runner.failures(str(tp), {"fail_offsets": offs})
        self.assertEqual(again, "")                                          # incremental: nothing new the second time

    def test_artifacts_only_existing_files_no_secrets_cwd_relative(self):
        (SBX / "w").mkdir(exist_ok=True)
        img = SBX / "w" / "frame one.png"; img.write_bytes(b"x")
        rel = SBX / "w" / "out" / "m.json"; rel.parent.mkdir(exist_ok=True); rel.write_text("{}")
        sec = SBX / "w" / "token.json"; sec.write_text("{}")
        txt = f"see `{img}` and {SBX}/w/missing.png and out/m.json and {sec} and {img}"
        self.assertEqual(runner.artifacts([txt], str(SBX / "w")), [str(img), str(rel)])

    def test_model_can_only_reference_offered_artifacts(self):
        arts = ["/a/one.png", "/a/two.mp4"]
        got = runner._refs([{"id": "A2", "t": "2.0"}, {"id": "A9"}, {"id": "/etc/passwd"}, "A1"], arts)
        self.assertEqual(got, [{"path": "/a/two.mp4", "t": 2.0}, {"path": "/a/one.png", "t": None}])

    def test_inventory_reads_skills_claude_md_and_memory(self):
        proj = SBX / "proj"; (proj / ".claude" / "skills" / "proj-skill").mkdir(parents=True, exist_ok=True)
        (proj / ".claude" / "skills" / "proj-skill" / "SKILL.md").write_text("---\nname: proj-skill\ndescription: project only\n---\n")
        (proj / "CLAUDE.md").write_text("PROJECT RULE ONE")
        tp = C.projects_dir() / "-proj" / "s.jsonl"; (tp.parent / "memory").mkdir(parents=True, exist_ok=True)
        (tp.parent / "memory" / "MEMORY.md").write_text("- MEMORY LINE")
        skills, mem = runner.inventory(str(proj), str(tp))
        self.assertIn("- proj-skill: project only", skills); self.assertIn("- release-checklist:", skills)
        self.assertIn("PROJECT RULE ONE", mem); self.assertIn("MEMORY LINE", mem)


class LedgerAndMark(unittest.TestCase):
    def setUp(self): fresh()

    def mark(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "mark.py"), *args], capture_output=True, text=True, env=dict(os.environ))

    def test_mark_writes_ledger_once_and_strengthening_updates_entry(self):
        pf = F.saved_rule_file(C.PROPS)
        self.assertEqual(self.mark(str(pf), "--saved", "p1").stdout.strip(), "ok")
        self.mark(str(pf), "--saved", "p1")
        d = L.load(); self.assertEqual(len(d["entries"]), 1)
        e = d["entries"][0]
        self.assertEqual((e["id"], e["target"], e["proof"]), ("L1", "release-checklist", "caught"))
        self.assertEqual(e["signature"], F.TEST_SIGNATURE); self.assertIn("L1 | extend_skill -> release-checklist", L.prompt_text())
        self.assertTrue(L.add_recurrence("L1", "s", "e2e not run", "f#p2", 123.0))
        self.assertFalse(L.add_recurrence("L1", "s", "e2e not run", "f#p2", 124.0))         # same failure: once
        pf2 = C.PROPS / "s" / "x.json"
        C.save(pf2, {"proposals": [{"id": "p2", "kind": "extend_skill", "target": "release-checklist", "draft": "- every suite", "strengthens": "L1", "proof": {"status": "caught"}}]})
        L.record_saved(str(pf2), ["p2"])
        e = L.load()["entries"][0]
        self.assertIn("- every suite", e["rule"]); self.assertEqual(len(e["strengthened"]), 1); self.assertTrue(e["recurrences"][0]["closed"])

    def test_mark_survives_broken_ledger(self):
        pf = F.saved_rule_file(C.PROPS); C.LEDGER.write_text("{not json")
        r = self.mark(str(pf), "--saved", "p1")
        self.assertEqual(r.returncode, 0); self.assertEqual(json.loads(pf.read_text())["status"], "decided")


class Usage(unittest.TestCase):
    def setUp(self): fresh()

    def write(self, path, rows, mode="w"):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, mode) as f:
            for r in rows: f.write(json.dumps(r) + "\n")

    def test_counts_dedupe_incremental(self):
        a = C.projects_dir() / "-p" / "s1.jsonl"
        tu = lambda i, name, inp, ts: {"type": "assistant", "timestamp": ts, "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}
        self.write(a, [tu("t1", "Skill", {"skill": "ui-review"}, "2026-01-09T10:00:00Z"),
                       tu("t1", "Skill", {"skill": "ui-review"}, "2026-01-09T10:00:00Z"),                 # same id again: once
                       tu("t2", "Read", {"file_path": "/x/skills/release-checklist/SKILL.md"}, "2026-01-08T10:00:00Z"),
                       tu("t3", "Bash", {"command": "cat ~/.claude/skills/ui-review/SKILL.md; ls ~/.claude/skills/*/SKILL.md"}, "2026-01-08T11:00:00Z"),
                       tu("t4", "Read", {"file_path": "/m/memory/feedback_x.md"}, "2026-01-08T12:00:00Z"),
                       tu("t7", "Skill", {"skill": "some-plugin:ui-review"}, "2026-01-08T13:00:00Z"),
                       {"type": "user", "uuid": "u1", "timestamp": "2026-01-07T10:00:00Z", "message": {"content": "<command-name>/ui-review</command-name>"}},
                       {"type": "api-request-blob", "message": {"content": [{"type": "tool_use", "id": "t9", "name": "Skill", "input": {"skill": "ui-review"}}]}}])
        self.write(C.projects_dir() / "-p" / "s1" / "subagents" / "agent-1.jsonl", [tu("t5", "Skill", {"skill": "release-checklist"}, "2026-01-10T10:00:00Z")])
        idx = L.scan_usage()
        u = L.skill_usage(idx, "ui-review")
        self.assertEqual(u["n"], 4); self.assertEqual(u["by"], {"tool": 2, "bash": 1, "slash": 1})
        self.assertEqual(L.skill_usage(idx, "release-checklist")["n"], 2)
        self.assertEqual(idx["memory"]["feedback_x"]["n"], 1)
        self.write(a, [tu("t6", "Skill", {"skill": "ui-review"}, "2026-01-10T09:00:00Z")], mode="a")
        idx = L.scan_usage()
        self.assertEqual(L.skill_usage(idx, "ui-review")["n"], 5)               # only the appended line was new
        self.assertEqual(L.skill_usage(idx, "ui-review")["last"][:10], "2026-01-10")

    def test_matches_manual_grep(self):
        """The counter on a transcript = grep of its Skill tool_use blocks (unique ids)."""
        a = C.projects_dir() / "-p" / "s2.jsonl"
        rows = [{"type": "assistant", "timestamp": f"2026-01-0{1+i%5}T10:00:00Z", "message": {"content": [{"type": "tool_use", "id": f"x{i}", "name": "Skill", "input": {"skill": ["ui-review", "release-checklist"][i % 2]}}]}} for i in range(9)]
        self.write(a, rows)
        manual = {}
        for m in re.findall(r'"name": "Skill", "input": \{"skill": "([^"]*)"', a.read_text()):
            manual[m] = manual.get(m, 0) + 1
        idx = L.scan_usage()
        self.assertEqual(manual, {k: idx["skills"][k]["by"]["tool"] for k in manual})


class Report(unittest.TestCase):
    def setUp(self): fresh()

    def test_statuses(self):
        now = time.time(); day = 86400
        iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
        C.save(C.USAGE, {"oldest": iso(now - 100 * day), "complete": True,
                         "skills": {"ui-review": {"n": 3, "by": {"tool": 3}, "weeks": {R._week(now - 2 * day): 3}, "last": iso(now - 2 * day)},
                                    "release-checklist": {"n": 1, "by": {"tool": 1}, "weeks": {}, "last": iso(now - 40 * day)}},
                         "slash_as_skill": {}, "memory": {}})
        old = C.CLAUDE_HOME / "skills" / "old-unused" / "SKILL.md"; os.utime(old, (now - 90 * day, now - 90 * day))
        C.save(C.LEDGER, {"entries": [{"id": "L1", "target": "session-harvest", "kind": "extend_skill", "saved_at": now - 10 * day,
                                       "recurrences": [{"at": now, "run": now, "failure_quote": "q"}], "strengthened": []}],
                          "runs": [{"at": now - 5 * day}, {"at": now}], "next": 2})
        rows = {r["name"]: r for r in R.rows(now)[0]}
        self.assertEqual(rows["ui-review"]["status"], "useful")
        self.assertEqual(rows["session-harvest"]["status"], "strengthen")
        self.assertEqual(rows["session-harvest"]["runs_after"], 1)      # 2 runs after the save, 1 had the recurrence
        if (now - R._born(old)) / day >= 60:                               # birthtime cannot be set back on every filesystem
            self.assertEqual(rows["old-unused"]["status"], "retire")
        p = R.write(now); self.assertEqual(p, str(C.HOME / "effectiveness.md"))
        txt = pathlib.Path(p).read_text()
        self.assertIn("| session-harvest | skill |", txt); self.assertIn("needs strengthening", txt)

    def test_report_path_from_config(self):
        target = SBX / "notes" / "My report.md"
        C.save(C.CONFIG_FILE, {"report_path": str(target)})
        try:
            self.assertEqual(R.write(), str(target)); self.assertTrue(target.exists())
        finally:
            C.CONFIG_FILE.unlink()


class Config(unittest.TestCase):
    def setUp(self): fresh()

    def test_layers(self):
        self.assertEqual(C.config()["language"], "English")
        C.save(C.CONFIG_FILE, {"language": "German", "min_new_chars": 10, "unknown_key": 1})
        cfg = C.config(); self.assertEqual((cfg["language"], cfg["min_new_chars"]), ("German", 10)); self.assertNotIn("unknown_key", cfg)
        os.environ["PROVEN_LESSONS_MIN_NEW_CHARS"] = "7"; os.environ["PROVEN_LESSONS_VERIFY"] = "false"
        try:
            cfg = C.config(); self.assertEqual(cfg["min_new_chars"], 7); self.assertIs(cfg["verify"], False)
        finally:
            del os.environ["PROVEN_LESSONS_MIN_NEW_CHARS"], os.environ["PROVEN_LESSONS_VERIFY"]

    def test_translation_file_overrides_labels(self):
        f = ROOT / "i18n" / "testlang.json"
        f.write_text(json.dumps({"mark_caught": "OK-TRANSLATED"}))
        os.environ["PROVEN_LESSONS_LANGUAGE"] = "testlang"; C._LABELS = None
        try:
            self.assertEqual(C.t("mark_caught"), "OK-TRANSLATED"); self.assertTrue(C.t("mark_missed").startswith("✗"))
        finally:
            f.unlink(); del os.environ["PROVEN_LESSONS_LANGUAGE"]; C._LABELS = None


class Hooks(unittest.TestCase):
    def setUp(self): fresh()

    def run_hook(self, name, stdin, **env):
        e = dict(os.environ); e.pop(C.CHILD_ENV, None); e.pop(C.ENTRY_ENV, None); e.update(env)
        return subprocess.run([sys.executable, str(SCRIPTS / name)], input=stdin, capture_output=True, text=True, env=e, timeout=30)

    def test_hooks_exit_zero_on_garbage(self):
        for h in ("enqueue.py", "check.py"):
            self.assertEqual(self.run_hook(h, "{garbage").returncode, 0, h)

    def test_child_processes_do_nothing(self):
        r = self.run_hook("enqueue.py", json.dumps({"session_id": "s", "transcript_path": "/x"}), **{C.CHILD_ENV: "1"})
        self.assertEqual(r.returncode, 0); self.assertFalse((C.QUEUE / "s.json").exists())

    def test_session_start_records_model(self):
        r = self.run_hook("check.py", json.dumps({"session_id": "s1", "hook_event_name": "SessionStart", "transcript_path": "/t/s1.jsonl", "cwd": "/w", "model": "some-model"}))
        self.assertEqual(r.returncode, 0)
        st = C.load(C.STATE / "s1.json"); self.assertEqual((st["model"], st["transcript"], st["cwd"]), ("some-model", "/t/s1.jsonl", "/w"))
        self.assertEqual(runner._model_for("s1"), "some-model")

    def test_check_labels_codecheck_instruction_and_monthly_retire_offer(self):
        sid = "sess-check"
        C.save(C.PROPS / sid / "20260110-000000.json", {"session_id": sid, "status": "ready", "proposals": [
            {"id": "p1", "kind": "extend_skill", "target": "ui-review", "title": "No overlay over a control", "why": "w",
             "case": {"failure": "the tooltip covers the button"}, "proof": {"status": "caught", "negative_tested": True, "positive": {"reason": "covers ~40%"}}},
            {"id": "p2", "kind": "memory_rule", "target": "x", "title": "Wrong rule", "why": "w", "case": {"failure": "f"}, "proof": {"status": "missed"}, "code_check": True},
            {"id": "p3", "kind": "memory_rule", "target": "y", "title": "Preference", "why": "w", "case": None, "proof": {"status": "n/a"}}]})
        now = time.time(); day = 86400
        C.save(C.USAGE, {"oldest": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 100 * day)), "skills": {}, "slash_as_skill": {}, "memory": {}})
        r = self.run_hook("check.py", json.dumps({"session_id": sid, "hook_event_name": "UserPromptSubmit"}))
        self.assertEqual(r.returncode, 0)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("✓ catches its failure · No overlay over a control", ctx)
        self.assertIn("✗ misses its failure · Wrong rule", ctx)
        self.assertIn("— no failure to test · Preference", ctx)
        self.assertIn('failure: "the tooltip covers the button"', ctx)
        self.assertIn("NEVER executed by the harvest", ctx); self.assertIn("[CODE CHECK", ctx)
        self.assertIn("mark.py", ctx); self.assertIn("the user always decides", ctx)
        self.assertGreater(L.load().get("last_retire_offer", 0), 0)
        r2 = self.run_hook("check.py", json.dumps({"session_id": sid, "hook_event_name": "UserPromptSubmit"}))
        self.assertEqual(r2.stdout.strip(), "")                                # asked once; again only after reask_after_prompts

    def test_closed_session_offered_once_in_another_chat(self):
        C.save(C.PROPS / "closed" / "a.json", {"session_id": "closed", "status": "ready", "ended": True, "proposals": [
            {"id": "p1", "kind": "memory_rule", "target": "y", "title": "T", "why": "w", "proof": {"status": "n/a"}}]})
        a = self.run_hook("check.py", json.dumps({"session_id": "chat-a", "hook_event_name": "UserPromptSubmit"}))
        b = self.run_hook("check.py", json.dumps({"session_id": "chat-b", "hook_event_name": "UserPromptSubmit"}))
        self.assertIn("ANOTHER chat that was closed", a.stdout); self.assertEqual(b.stdout.strip(), "")


def transcript(path, turns, entrypoint=None):
    """Write a small transcript. turns = [("user"|"assistant"|"tool_use"|"tool_result", text)]."""
    lines = []
    for kind, text in turns:
        if kind == "user": d = {"type": "user", "message": {"role": "user", "content": text}}
        elif kind == "assistant": d = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
        elif kind == "tool_use": d = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}}
        else: d = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": text}]}}
        if entrypoint: d["entrypoint"] = entrypoint
        lines.append(json.dumps(d))
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("\n".join(lines) + "\n")
    return str(path)

APP_PROMPT = "You are the classifier of a product. " + "Context line. " * 140 + "Return ONLY a JSON object with keys a and b."
APP_REPLY = '```json\n{"a": 1, "b": "two"}\n```'


class AppCalls(unittest.TestCase):
    """Automated `claude -p` / Agent SDK sessions (an app's product prompts) are never queued, harvested or asked."""
    def setUp(self):
        fresh(); self.d = SBX / "app_calls"; shutil.rmtree(self.d, ignore_errors=True)
        self.started = []; self._sr = C.start_runner; C.start_runner = lambda: self.started.append(1)
    def tearDown(self): C.start_runner = self._sr

    def test_entrypoint_field_decides(self):
        sdk = transcript(self.d / "sdk.jsonl", [("user", "hi"), ("assistant", "hello")], "sdk-cli")
        cli = transcript(self.d / "cli.jsonl", [("user", APP_PROMPT), ("assistant", APP_REPLY)], "cli")
        self.assertTrue(C.is_app_call(sdk))
        self.assertFalse(C.is_app_call(cli))                     # the field wins over a content that looks automated
        self.assertTrue(C.is_app_call(transcript(self.d / "ts.jsonl", [("user", "x")], "sdk-ts")))

    def test_content_fallback_without_entrypoint(self):
        self.assertTrue(C.is_app_call(transcript(self.d / "a.jsonl", [("user", APP_PROMPT), ("assistant", APP_REPLY)])))
        self.assertFalse(C.is_app_call(transcript(self.d / "b.jsonl", [("user", APP_PROMPT), ("assistant", "Sure, here it is: a=1")])))
        self.assertFalse(C.is_app_call(transcript(self.d / "c.jsonl", [("user", "Return ONLY a JSON object."), ("assistant", APP_REPLY)])))
        self.assertFalse(C.is_app_call(transcript(self.d / "d.jsonl", [("user", APP_PROMPT), ("tool_use", ""), ("tool_result", "ok"), ("assistant", APP_REPLY)])))
        self.assertFalse(C.is_app_call(transcript(self.d / "e.jsonl", [("user", APP_PROMPT), ("assistant", APP_REPLY)] * 3)))
        self.assertFalse(C.is_app_call(self.d / "missing.jsonl"))
        self.assertFalse(C.is_app_call(str(F.build(self.d / "fixture"))))   # the synthetic chat used everywhere else

    def test_hook_environment(self):
        self.assertTrue(C.is_app_session(None, {C.ENTRY_ENV: "sdk-cli"}))
        self.assertFalse(C.is_app_session(None, {C.ENTRY_ENV: "cli"}))
        self.assertFalse(C.is_app_session(None, {}))

    def test_sdk_session_is_not_queued_interactive_one_is(self):
        env = dict(os.environ); os.environ.pop(C.ENTRY_ENV, None)
        try:
            sdk = transcript(self.d / "sdk.jsonl", [("user", "hi"), ("assistant", "hello")], "sdk-cli")
            self.assertFalse(enqueue.enqueue({"session_id": "app1", "transcript_path": sdk, "hook_event_name": "SessionEnd"}))
            self.assertFalse((C.QUEUE / "app1.json").exists()); self.assertEqual(self.started, [])
            cli = transcript(self.d / "cli.jsonl", [("user", "hi"), ("assistant", "hello")], "cli")
            self.assertTrue(enqueue.enqueue({"session_id": "chat1", "transcript_path": cli, "hook_event_name": "SessionEnd"}))
            self.assertTrue((C.QUEUE / "chat1.json").exists()); self.assertEqual(self.started, [1])
            os.environ[C.ENTRY_ENV] = "sdk-cli"                    # the hook runs inside a claude -p process
            self.assertFalse(enqueue.enqueue({"session_id": "chat2", "transcript_path": cli, "hook_event_name": "SessionEnd"}))
        finally:
            os.environ.clear(); os.environ.update(env)

    def test_runner_skips_with_no_model_call(self):
        sdk = transcript(self.d / "sdk.jsonl", [("user", APP_PROMPT * 3), ("assistant", APP_REPLY)], "sdk-cli")
        def ask(*a, **k): raise AssertionError("no model call for an app session")
        out = runner.process({"session_id": "app2", "transcript": sdk, "force": True}, ask=ask)
        self.assertIn("app call", out); self.assertEqual(C.load(C.STATE / "app2.json")["skipped"], "app_call")
        self.assertEqual(list(C.PROPS.glob("app2/*.json")), [])

    def test_app_session_never_gets_the_question(self):
        C.save(C.PROPS / "closed" / "a.json", {"session_id": "closed", "status": "ready", "ended": True, "proposals": [
            {"id": "p1", "kind": "memory_rule", "target": "y", "title": "T", "why": "w", "proof": {"status": "n/a"}}]})
        e = dict(os.environ); e.pop(C.CHILD_ENV, None); e[C.ENTRY_ENV] = "sdk-cli"
        r = subprocess.run([sys.executable, str(SCRIPTS / "check.py")], input=json.dumps({"session_id": "app3", "hook_event_name": "UserPromptSubmit"}),
                           capture_output=True, text=True, env=e, timeout=30)
        self.assertEqual(r.stdout.strip(), ""); self.assertIsNone(C.load(C.PROPS / "closed" / "a.json").get("claimed_by"))

    def test_own_headless_calls_cannot_be_harvested(self):
        """The plugin's own claude -p: hooks disabled, no transcript kept, marked as our child, and left to be marked sdk-cli."""
        seen = {}
        class R: returncode = 0; stderr = ""; stdout = json.dumps({"type": "result", "result": "{}", "usage": {}, "total_cost_usd": 0})
        def fake_run(cmd, **kw): seen.update(cmd=cmd, env=kw["env"]); return R()
        real, runner.subprocess.run = runner.subprocess.run, fake_run
        os.environ[C.ENTRY_ENV] = "cli"
        try: runner.ask_claude("x", "harvest", "")
        finally: runner.subprocess.run = real; os.environ.pop(C.ENTRY_ENV, None)
        cmd = seen["cmd"]
        self.assertIn("--no-session-persistence", cmd)
        self.assertTrue(json.loads(cmd[cmd.index("--settings") + 1])["disableAllHooks"])
        self.assertEqual(seen["env"][C.CHILD_ENV], "1"); self.assertNotIn(C.ENTRY_ENV, seen["env"])


class RecordedRun(unittest.TestCase):
    """The whole pipeline on the synthetic session, replaying the synthetic answers: no tokens."""
    def setUp(self): fresh()

    def test_replay(self):
        tp = F.build(C.projects_dir(), *IMAGES[:2])
        pf = F.saved_rule_file(C.PROPS); L.record_saved(str(pf), ["p1"])
        ask, calls = replay()
        msg = runner.process({"session_id": F.SID, "transcript": str(tp), "cwd": str(SBX)}, ask=ask)
        self.assertEqual([c["what"] for c in calls], ["harvest", "verify", "reverify"])
        prompt = calls[0]["content"]
        self.assertIn("L1 | extend_skill -> release-checklist", prompt)
        self.assertIn("PEER/AGENT (not the user): <agent-message", prompt)       # the mid-turn reviewer message is in the excerpt
        self.assertIn("3 failed, 41 passed", prompt)                              # the failed tool call is in FAILURES
        if HAVE_IMAGES:
            self.assertIn("A1: ", prompt)
            self.assertEqual(sum(1 for b in calls[1]["content"] if b["type"] == "image"), 2)
        d = json.loads(sorted((C.PROPS / F.SID).glob("*.json"))[-1].read_text())
        P = {p["id"]: p for p in d["proposals"]}
        self.assertEqual(P["p1"]["proof"]["status"], "caught")                   # overfired, rewritten, then caught
        self.assertEqual(P["p1"]["proof"]["first_pass"]["status"], "overfires")
        self.assertIn("any overlap above 0 px fails", P["p1"]["draft"]); self.assertIn("draft_original", P["p1"])
        self.assertEqual(P["p2"]["proof"]["status"], "missed")                   # the unrelated control rule is not waved through
        self.assertEqual(P["p3"]["proof"]["status"], "n/a")
        self.assertEqual((P["p4"]["strengthens"], P["p4"]["kind"], P["p4"]["target"]), ("L1", "extend_skill", "release-checklist"))
        self.assertEqual(P["p4"]["proof"]["status"], "caught"); self.assertFalse(P["p4"]["proof"]["negative_tested"])
        self.assertTrue(L.load()["entries"][0]["recurrences"])
        self.assertTrue((C.HOME / "effectiveness.md").exists()); self.assertTrue(pathlib.Path(d["note"]).exists())
        self.assertIn("proof: caught 2, missed 1, n/a 1", msg)
        st = C.load(C.STATE / f"{F.SID}.json")
        self.assertGreater(st["offset"], 0)
        again = runner.process({"session_id": F.SID, "transcript": str(tp), "cwd": str(SBX)}, ask=lambda *a: self.fail("no new text: no call"))
        self.assertTrue(again.startswith("skip"))


def tearDownModule():
    shutil.rmtree(SBX, ignore_errors=True)

if __name__ == "__main__":
    unittest.main(verbosity=2)
