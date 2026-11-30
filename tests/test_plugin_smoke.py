"""Smoke test of the plugin as Claude Code would run it, in a throwaway HOME and CLAUDE_CONFIG_DIR (your real ~/.claude is
never touched; the test checks that your settings.json is unchanged).

A. Hooks: the commands in hooks/hooks.json are run through `sh -c` with ${CLAUDE_PLUGIN_ROOT} substituted, as Claude Code
   does, on the synthetic session. A stand-in `claude` (tests/fake_claude.py) answers with the synthetic recorded answers,
   so the whole loop runs offline: SessionStart -> PreCompact -> background runner -> UserPromptSubmit asks the question.
B. Real CLI (only when `claude` is on PATH; skip with SKIP_CLAUDE_CLI_TEST=1): `claude plugin validate`, then
   `claude plugin marketplace add` + `claude plugin install` into the temp config dir, and the installed hooks resolve."""
import json, os, pathlib, pwd, re, shutil, subprocess, sys, tempfile, time, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import fixture_session as F

REAL_SETTINGS = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir) / ".claude" / "settings.json"
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith(("PROVEN_LESSONS_", "CLAUDE_"))}

def sandbox():
    t = pathlib.Path(tempfile.mkdtemp(prefix="proven_lessons_smoke_"))
    (t / "home").mkdir(); (t / "claude").mkdir()
    env = dict(CLEAN, HOME=str(t / "home"), CLAUDE_CONFIG_DIR=str(t / "claude"))
    return t, env

def hook_commands():
    d = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    return {ev: [h["command"] for g in groups for h in g["hooks"]] for ev, groups in d.items()}

def run_hook(event, payload, env):
    out = []
    for cmd in hook_commands()[event]:
        cmd = cmd.replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT))
        r = subprocess.run(["sh", "-c", cmd], input=json.dumps({"hook_event_name": event, **payload}), capture_output=True,
                           text=True, env=dict(env, CLAUDE_PLUGIN_ROOT=str(ROOT)), timeout=30)
        out.append(r)
    return out

class Manifests(unittest.TestCase):
    def test_hooks_json_shape_and_paths(self):
        cmds = hook_commands()
        self.assertEqual(set(cmds), {"PreCompact", "SessionEnd", "SessionStart", "UserPromptSubmit"})
        for ev, lst in cmds.items():
            for c in lst:
                self.assertIn("${CLAUDE_PLUGIN_ROOT}", c, ev)
                self.assertNotIn("/", c.replace("${CLAUDE_PLUGIN_ROOT}/scripts/hook.sh", ""), "no absolute paths in hooks")
                script = c.split()[-1]
                self.assertTrue((ROOT / "scripts" / script).exists(), script)

    def test_plugin_and_marketplace_names_agree(self):
        p = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        m = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(m["plugins"][0]["name"], p["name"]); self.assertEqual(m["plugins"][0]["source"], "./")
        self.assertFalse(p["name"].startswith(("claude-", "anthropic-")), "reserved prefix")

class HookLoop(unittest.TestCase):
    def setUp(self):
        self.before = REAL_SETTINGS.stat().st_mtime if REAL_SETTINGS.exists() else None
        self.t, self.env = sandbox()
        self.log = self.t / "fake_claude.jsonl"
        self.env.update(PROVEN_LESSONS_CLAUDE_BIN=str(HERE / "fake_claude.py"), FAKE_CLAUDE_LOG=str(self.log))
        self.data = self.t / "claude" / "proven-lessons"                      # the default data dir under CLAUDE_CONFIG_DIR

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)
        if self.before is not None: self.assertEqual(REAL_SETTINGS.stat().st_mtime, self.before, "real settings.json changed")

    def test_full_loop(self):
        bad, ok, _ = F.images(self.t / "media")
        tp = F.build(self.t / "claude" / "projects", bad, ok)
        base = {"session_id": F.SID, "transcript_path": str(tp), "cwd": str(self.t)}
        r = run_hook("SessionStart", {**base, "source": "startup", "model": "test-model"}, self.env)[0]
        self.assertEqual(r.returncode, 0, r.stderr)
        pf = F.saved_rule_file(self.data / "proposals")                       # an earlier session saved rule L1
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "mark.py"), str(pf), "--saved", "p1"], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.stdout.strip(), "ok", r.stderr)
        t0 = time.time()
        r = run_hook("PreCompact", {**base, "trigger": "auto", "custom_instructions": None}, self.env)[0]
        self.assertEqual(r.returncode, 0, r.stderr); self.assertLess(time.time() - t0, 5, "PreCompact must return at once")
        deadline, files = time.time() + 90, []
        while time.time() < deadline:
            files = list((self.data / "proposals" / F.SID).glob("*.json"))
            if files and not (self.data / "runner.lock").exists(): break
            time.sleep(0.5)
        self.assertTrue(files, "the background runner wrote no proposals: " + (self.data / "logs" / "harvest.log").read_text()
                        if (self.data / "logs" / "harvest.log").exists() else "no log")
        calls = [json.loads(l) for l in self.log.read_text().splitlines()]
        self.assertEqual([c["what"] for c in calls], ["harvest", "verify", "reverify"])
        for c in calls:
            a = c["argv"]
            self.assertIn("-p", a); self.assertEqual(a[a.index("--tools") + 1], ""); self.assertIn("--safe-mode", a)
            self.assertIn("--no-session-persistence", a); self.assertEqual(a[a.index("--model") + 1], "test-model")
            self.assertTrue(json.loads(a[a.index("--settings") + 1])["disableAllHooks"])
        if bad and ok: self.assertEqual(calls[1]["images"], 2)
        r = run_hook("UserPromptSubmit", {**base, "prompt": "hello"}, self.env)[0]
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        for s in ("SKILL HARVEST READY", "✓ catches its failure", "✗ misses its failure", "— no failure to test", "strengthens L1", "mark.py"):
            self.assertIn(s, ctx)
        st = subprocess.run([sys.executable, str(ROOT / "scripts" / "cli.py"), "status", "--session", F.SID], capture_output=True, text=True, env=self.env)
        self.assertIn("waiting for your decision: 1", st.stdout, st.stdout + st.stderr)
        self.assertTrue((self.data / "effectiveness.md").exists())
        r = run_hook("SessionEnd", {**base, "reason": "other"}, self.env)[0]
        self.assertEqual(r.returncode, 0)

    def test_missing_python_is_reported_not_fatal(self):
        bindir = self.t / "bin"; bindir.mkdir()
        for tool in ("dirname", "grep"):
            os.symlink(shutil.which(tool), bindir / tool)
        env = dict(self.env, PATH=str(bindir))
        cmd = hook_commands()["SessionStart"][0].replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT)).replace("sh ", shutil.which("sh") + " ", 1)
        r = subprocess.run([shutil.which("sh"), "-c", cmd], input=json.dumps({"hook_event_name": "SessionStart", "session_id": "x"}),
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Python 3.9+ not found", r.stderr)
        self.assertIn("inactive", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])

@unittest.skipIf(not shutil.which("claude") or os.environ.get("SKIP_CLAUDE_CLI_TEST"), "claude CLI not on PATH")
class RealCliInstall(unittest.TestCase):
    def test_validate_add_install_in_temp_config(self):
        before = REAL_SETTINGS.stat().st_mtime if REAL_SETTINGS.exists() else None
        t, env = sandbox()
        try:
            run = lambda *a: subprocess.run(["claude", "plugin", *a], capture_output=True, text=True, env=env, cwd=str(t), timeout=120)
            v = run("validate", str(ROOT)); self.assertIn("Validation passed", v.stdout + v.stderr)
            a = run("marketplace", "add", str(ROOT)); self.assertEqual(a.returncode, 0, a.stdout + a.stderr)
            i = run("install", "proven-lessons@proven-lessons"); self.assertEqual(i.returncode, 0, i.stdout + i.stderr)
            lst = run("list"); self.assertIn("proven-lessons@proven-lessons", lst.stdout); self.assertIn("enabled", lst.stdout)
            det = run("details", "proven-lessons").stdout
            self.assertIn("Hooks (4)", det); self.assertIn("harvest", det); self.assertIn("session-harvest", det)
            m = re.search(r"Read from: (.+)", lst.stdout)
            root = pathlib.Path(m.group(1).strip()) if m else ROOT
            for ev, cmds in hook_commands().items():                           # the installed copy's hooks resolve
                for c in cmds:
                    self.assertTrue((root / "scripts" / c.split()[-1]).exists(), c)
            self.assertTrue((t / "claude" / "settings.json").exists())        # written in the sandbox, not in ~/.claude
        finally:
            shutil.rmtree(t, ignore_errors=True)
        if before is not None: self.assertEqual(REAL_SETTINGS.stat().st_mtime, before, "real settings.json changed")

if __name__ == "__main__":
    unittest.main(verbosity=2)


class LiteEdition(unittest.TestCase):
    """The skill-only edition (plugins/proven-lessons-lite, submitted to the directory) must not drift from the real skill."""
    def test_lite_skill_is_the_same_method(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        a = (root / "skills/session-harvest/SKILL.md").read_text()
        b = (root / "plugins/proven-lessons-lite/skills/session-harvest/SKILL.md").read_text()
        norm = lambda s: s.replace("The proven-lessons plugin also runs this method automatically in the background.", "").replace("The full Proven Lessons plugin (github.com/eqenrico-hub/proven-lessons) runs this method automatically in the background.", "")
        self.assertEqual(norm(a), norm(b))

    def test_lite_has_no_code(self):
        root = pathlib.Path(__file__).resolve().parent.parent / "plugins/proven-lessons-lite"
        allowed = {".md", ".json", ".png"}
        files = [p for p in root.rglob("*") if p.is_file()]
        self.assertTrue(files)
        for p in files:
            self.assertTrue(p.suffix in allowed or p.name == "LICENSE", p)
            self.assertFalse(p.read_bytes().startswith(b"#!"), p)
