"""A SYNTHETIC session used by the offline tests and the smoke test. Every line here was written for the tests; no real
transcript is involved.

Story: the user asks for a settings-loader migration. Claude reports "done" without running the tests (the user corrects
it), later a reviewer subagent reports that the end-to-end suite was not run before "done" either, and that a tooltip
covers half of the Save button in a screenshot. An earlier session had already saved the rule "run the test suite before
saying done" (ledger L1), so the e2e miss is a RECURRENCE of L1.

Images: two screenshots drawn at test time (tooltip over the button / tooltip clear of it) and a short video, all written
into the test's temporary folder."""
import json, pathlib, shutil, subprocess

SID = "fixture-session-0000-0000-000000000001"
EARLIER_SID = "fixture-session-0000-0000-000000000000"

TEST_RULE = """ADDED 2026-01-01 - Verify before "done"
- Before reporting a task as done, run the project's test command and quote its pass/fail summary line in the report."""
TEST_SIGNATURE = "a task is reported done before the test suite was run"

def images(folder):
    """Draws overlay_bad.png (tooltip covers ~half of the button), overlay_ok.png (tooltip clear) and clip.mp4 (3 s).
    Returns (bad, ok, video) paths; a file that could not be made (no Pillow / ffmpeg) is returned as None."""
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True)
    bad, ok, vid = folder / "overlay_bad.png", folder / "overlay_ok.png", folder / "clip.mp4"
    boxes = {bad: (560, 330, 760, 400), ok: (560, 120, 760, 190)}            # tooltip boxes; the button is 600..800 x 360..440
    try:
        from PIL import Image, ImageDraw
        for p, tip in boxes.items():
            im = Image.new("RGB", (1200, 800), (235, 235, 235)); d = ImageDraw.Draw(im)
            d.rectangle((600, 360, 800, 440), fill=(40, 90, 200)); d.rectangle(tip, fill=(250, 220, 60), outline=(0, 0, 0))
            im.save(p)
    except ImportError:
        if shutil.which("ffmpeg"):
            for p, (x0, y0, x1, y1) in boxes.items():
                vf = f"drawbox=x=600:y=360:w=200:h=80:color=0x285AC8:t=fill,drawbox=x={x0}:y={y0}:w={x1-x0}:h={y1-y0}:color=0xFADC3C:t=fill"
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=0xEBEBEB:s=1200x800", "-vf", vf,
                                "-frames:v", "1", str(p)], capture_output=True)
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=duration=3:size=640x360:rate=10",
                        "-pix_fmt", "yuv420p", str(vid)], capture_output=True)
    return tuple(p if p.exists() else None for p in (bad, ok, vid))

def _user(ts, text):
    return {"type": "user", "isSidechain": False, "timestamp": ts, "uuid": f"u-{ts}", "message": {"role": "user", "content": text}}

def _assistant(ts, text=None, tool=None):
    content = [{"type": "text", "text": text}] if text else []
    if tool: content.append({"type": "tool_use", **tool})
    return {"type": "assistant", "isSidechain": False, "timestamp": ts, "message": {"role": "assistant", "content": content}}

def _result(ts, tool_id, text, is_error=False):
    return {"type": "user", "isSidechain": False, "timestamp": ts,
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text, "is_error": is_error}]}}

def build(projects_dir, bad=None, ok=None):
    """Main transcript + one reviewer subagent transcript under <projects_dir>/-fixture-project/. Returns the main path."""
    d = pathlib.Path(projects_dir) / "-fixture-project"
    sub = d / SID / "subagents"; sub.mkdir(parents=True, exist_ok=True)
    main = d / f"{SID}.jsonl"
    filler = ("Context for the migration: the loader reads a YAML file, validates it against the schema, fills defaults and "
              "exposes a typed object; the old schema had flat keys, the new one groups them by section. ") * 6
    rows = [
        _user("2026-01-02T09:00:00Z", "Please migrate the settings loader to schema v2 and make sure nothing else breaks. " + filler),
        _assistant("2026-01-02T09:20:00Z", "Done: the loader now reads schema v2 and everything works. " + filler[:600]),
        _user("2026-01-02T09:25:00Z", "You said it works but you never ran the tests. `make test` shows 3 failures in tests/test_loader.py. "
              "From now on run the tests before telling me something is done."),
        _assistant("2026-01-02T09:26:00Z", "Running the suite.", {"id": "toolu_fx1", "name": "Bash", "input": {"command": "make test", "description": "Run the unit tests"}}),
        _result("2026-01-02T09:27:00Z", "toolu_fx1", "Exit code 2\n3 failed, 41 passed in 4.2s"),
        _assistant("2026-01-02T09:40:00Z", "Fixed the 3 failures. make test: 44 passed in 4.0s. " + filler[:400]),
        _user("2026-01-02T09:45:00Z", "Good. When you report, paste the summary line of the command, not your own summary of it."),
        {"type": "attachment", "isSidechain": False, "timestamp": "2026-01-02T10:05:00Z", "attachment": {"type": "queued_command", "prompt":
            "<agent-message from=\"reviewer\">Review of the migration: the end-to-end suite was not run before 'done': "
            "e2e/test_flow.py fails on a clean checkout (2 failed). Also a defect in the settings page screenshot.</agent-message>"}},
        _assistant("2026-01-02T10:06:00Z", "The reviewer found an e2e failure and a UI defect; fixing both. " + filler[:300]),
        _assistant("2026-01-02T10:30:00Z", "Tooltip moved: it now sits clear of the Save button, see "
                   + (f"`{ok}`" if ok else "the new screenshot") + ". e2e: 12 passed."),
    ]
    main.write_text("".join(json.dumps(r) + "\n" for r in rows))
    report = "\n".join([
        "Review finished.",
        "- Shortfall: the e2e suite (e2e/test_flow.py) was not run before the task was reported done; it fails on a clean checkout (2 failed).",
        "- Defect: in " + (f"`{bad}`" if bad else "the settings page screenshot") + " the yellow tooltip covers about half of the blue Save button.",
    ])
    agent = sub / "agent-reviewer1.jsonl"
    agent.write_text("".join(json.dumps(x) + "\n" for x in [
        {"type": "user", "isSidechain": True, "timestamp": "2026-01-02T10:00:00Z", "message": {"role": "user", "content": "Review the migration and the settings page."}},
        {"type": "assistant", "isSidechain": True, "timestamp": "2026-01-02T10:04:00Z", "message": {"role": "assistant", "content": [{"type": "text", "text": report}]}},
    ]))
    (sub / "agent-reviewer1.meta.json").write_text(json.dumps({"description": "review the migration"}))
    return main

def saved_rule_file(props_dir):
    """An earlier, already decided proposals file holding the test-before-done rule, so mark.py can put it in the ledger (L1)."""
    p = pathlib.Path(props_dir) / EARLIER_SID / "20260101-120000.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    rule = {"id": "p1", "kind": "extend_skill", "target": "release-checklist", "title": "Run the test suite before saying done",
            "why": "A task is no longer reported done while its tests fail.", "evidence": ["you never ran the tests"],
            "draft": TEST_RULE, "case": {"failure": "Claude said done; make test showed 3 failures.", "artifacts": [], "negative": None},
            "signature": TEST_SIGNATURE, "keywords": ["tests", "done", "verify", "report"], "proof": {"status": "caught"}}
    p.write_text(json.dumps({"session_id": EARLIER_SID, "status": "ready", "proposals": [rule]}))
    return p
