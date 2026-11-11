#!/usr/bin/env python3
"""A stand-in for the `claude` CLI used by the smoke test: reads the stream-json message on stdin, decides which call it is
(harvest / verify / reverify) from the prompt, and prints the matching SYNTHETIC answer from tests/recorded/ as a
stream-json result line. Every call's argv is appended to $FAKE_CLAUDE_LOG so the test can check the flags."""
import json, os, pathlib, sys
rec = pathlib.Path(__file__).resolve().parent / "recorded"
msg = json.loads(sys.stdin.readline() or "{}")
text = "\n".join(b.get("text", "") for b in msg.get("message", {}).get("content", []) if b.get("type") == "text")
what = "harvest" if "=== session-harvest method ===" in text else ("verify" if '"rewrite"' in text else "reverify")
images = sum(1 for b in msg.get("message", {}).get("content", []) if b.get("type") == "image")
if os.environ.get("FAKE_CLAUDE_LOG"):
    with open(os.environ["FAKE_CLAUDE_LOG"], "a") as f: f.write(json.dumps({"argv": sys.argv[1:], "what": what, "images": images}) + "\n")
ans = next(json.loads(p.read_text()) for p in sorted(rec.glob("*.json")) if json.loads(p.read_text())["what"] == what)
print(json.dumps({"type": "system", "subtype": "init"}))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": ans["answer"],
                  "usage": {"input_tokens": ans["usage"]["input"], "output_tokens": ans["usage"]["output"]}, "total_cost_usd": 0}))
