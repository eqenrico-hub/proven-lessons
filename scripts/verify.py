"""Proof layer, part 1: every rule born from a failure is tested ON that failure before you see it.

For each proposal with a "case" (the failure text + the files it cites + optionally a negative case where the same thing
was right), ONE independent headless call (fresh context; it never sees the proposal's title, why or evidence, only the
rule text and the cases) judges, for each case, whether the rule applied to the letter flags it. Images (screenshots,
video frames) are attached downscaled to <= 768 px, max 3 per case; videos are cut to frames with ffmpeg; text files are
quoted (head only). Cases are labelled neutrally (R1-A / R1-B, order decided by a hash) so the checker is not told which
one is the failure.
  caught    = the failure is flagged and the good case is not (or there is no good case: negative_tested = false)
  missed    = the failure is not flagged
  overfires = both are flagged
  n/a       = proposal without a failure (a preference, a method that worked)
A missed/overfiring rule gets ONE automatic rewrite (written by the checker from its own reason, in the same call), then ONE
re-verify call for all rewritten rules together (fresh context again). If it still fails, the proposal keeps its original
draft and the "misses" label. Total: 1 call per harvest run, +1 only when something was rewritten.

Nothing here EXECUTES proposed code: scripts / regex / tests in a draft stay text (you pick, then Claude tests them in the
chat). The only processes started are ffmpeg / ffprobe / sips on files the session itself cited."""
import base64, hashlib, os, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

IMG_PX, MAX_IMG_PER_CASE, MAX_IMG_PER_CALL, TEXT_ART_CHARS, FAIL_CHARS = 768, 3, 24, 2500, 1500
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".tif", ".tiff", ".bmp"}
VID_EXT = {".mp4", ".mov", ".webm", ".m4v", ".mkv"}
TXT_EXT = {".json", ".log", ".txt", ".md", ".html", ".csv", ".xml", ".yaml", ".yml"}
MARK_KEY = {"caught": "mark_caught", "missed": "mark_missed", "overfires": "mark_overfires", "n/a": "mark_na", "error": "mark_error"}

VERIFY = """You are an independent checker of rules written for an AI coding assistant. You did not write these rules.
For each RULE below you get one or two CASES taken from real work sessions: a short text and sometimes images (video frames,
screenshots, listed first with their ids) or file excerpts. Cases are labelled neutrally: a case may show a problem or may be
fine; do not assume which, and do not assume the rule is right.

For each case answer:
- "shows_defect": looking only at the case (ignore the rule), is something wrong in it? true/false.
- "flags": apply the rule LITERALLY, as written, to this case. Would the rule (or a check built exactly from its words) flag
  this case as a violation? Judge only what the words say, not what the author probably meant. If the rule needs a
  measurement, estimate it from the images/text and say the estimate in the reason.
- "rule_line": the shortest verbatim quote of the rule line that flags it, or "".
- "reason": one line in {LANGUAGE}, pointing at what you see in the case.
{REWRITE}
Return ONLY a JSON object, no prose:
{"results":[{"rule":"R1","cases":[{"case":"R1-A","shows_defect":true,"flags":true,"rule_line":"...","reason":"..."}]{REWRITE_FIELD}}]}
"""
REWRITE = """
Then, for every rule that does NOT flag a case that shows a defect, or DOES flag a case that is fine, give "rewrite": the
smallest change that makes the rule flag the defect without flagging the fine case:
{"old": "<verbatim line(s) of the rule to replace, or \\"\\" to add a new line>", "new": "<the new text>"}.
The new text must stay general (it must work on future cases of the same kind: no file names, scenes or values specific to
these cases), measurable when possible, in the rule's language. For every other rule: "rewrite": null.
"""

def outcome(pos, neg):
    """(result on the failure, result on the good case or None) -> status. A result is {"flags": bool, ...} or None."""
    if pos is None: return "error"
    if not pos.get("flags"): return "missed"
    if neg is not None and neg.get("flags"): return "overfires"
    return "caught"

def _run(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def _downscale(src, out):
    """<= IMG_PX on the long side, jpeg. sips (macOS), then Pillow, then ffmpeg; raises if none is available."""
    if shutil.which("sips"):
        try:
            r = _run(["sips", "-Z", str(IMG_PX), "-s", "format", "jpeg", str(src), "--out", str(out)])
            if r.returncode == 0 and os.path.getsize(out) > 0: return str(out)
        except Exception:
            pass
    try:
        from PIL import Image
        im = Image.open(src); im.thumbnail((IMG_PX, IMG_PX)); im.convert("RGB").save(out, "JPEG", quality=85)
        return str(out)
    except ImportError:
        pass
    if shutil.which("ffmpeg"):
        r = _run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vf",
                  f"scale='min({IMG_PX},iw)':'min({IMG_PX},ih)':force_original_aspect_ratio=decrease", "-frames:v", "1", str(out)])
        if r.returncode == 0 and os.path.exists(out): return str(out)
    raise RuntimeError("no image tool (sips, Pillow or ffmpeg) to downscale the image")

def _duration(path):
    try:
        r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], 60)
        return float(r.stdout.strip())
    except Exception:
        return None

def _frame(path, t, out):
    if not shutil.which("ffmpeg"): raise RuntimeError("ffmpeg is not installed: video frames cannot be attached")
    r = _run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{max(0.0, float(t)):.3f}", "-i", str(path), "-frames:v", "1", str(out)], 180)
    if r.returncode != 0 or not os.path.exists(out): raise RuntimeError(f"ffmpeg {pathlib.Path(path).name}@{t}: {r.stderr[-200:]}")
    return str(out)

class Media:
    """Collects the images of ONE call (deduplicated by file + time) and the text excerpts of each case."""
    def __init__(self, workdir, send_images=True):
        self.dir, self.images, self.keys, self.dropped, self.send = pathlib.Path(workdir), [], {}, 0, send_images

    def image(self, path, t=None, label=""):
        key = (str(path), None if t is None else round(float(t), 2))
        if key in self.keys: return self.keys[key]
        if len(self.images) >= MAX_IMG_PER_CALL:
            self.dropped += 1; return None
        n = len(self.images) + 1
        src = path
        if pathlib.Path(path).suffix.lower() in VID_EXT:
            src = _frame(path, t or 0.0, self.dir / f"f{n}.png")
        jpg = _downscale(src, self.dir / f"i{n}.jpg")
        iid = f"I{n}"
        self.images.append((iid, jpg, label or (pathlib.Path(path).name + (f" @ {float(t):.2f} s" if t is not None else ""))))
        self.keys[key] = iid; return iid

    def case(self, arts):
        """artifacts [{"path", "t"?}] -> (image ids, text excerpts). Max MAX_IMG_PER_CASE images per case."""
        ids, texts = [], []
        for a in arts or []:
            p = pathlib.Path(a["path"]); ext = p.suffix.lower()
            try:
                if ext in IMG_EXT or ext in VID_EXT:
                    if not self.send:
                        texts.append(f"(image {p.name} not attached: send_images is off)"); continue
                    times = [a.get("t")]
                    if ext in VID_EXT and a.get("t") is None:          # no moment given: spread frames over the video
                        d = _duration(p) or 0.0
                        times = [round(d * f, 2) for f in (0.1, 0.5, 0.9)] if d > 0 else [0.0]
                    for t in times:
                        if len(ids) >= MAX_IMG_PER_CASE: break
                        iid = self.image(p, t)
                        if iid: ids.append(iid)
                elif ext in TXT_EXT:
                    texts.append(f"file excerpt ({p.name}):\n" + p.read_text(errors="ignore")[:TEXT_ART_CHARS])
            except Exception as e:
                texts.append(f"(artifact {p.name} could not be read: {str(e)[:120]})")
        return ids, texts

    def blocks(self):
        out = []
        for iid, jpg, label in self.images:
            out.append({"type": "text", "text": f"IMAGE {iid}: {label}"})
            out.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                    "data": base64.b64encode(pathlib.Path(jpg).read_bytes()).decode()}})
        return out

def rule_text(p):
    """What is tested: the draft, or for a recurrence the saved rule + the strengthening draft."""
    return ((p.get("proof_base") or "").strip() + "\n\n" + (p.get("draft") or "").strip()).strip()

def testable(p):
    c = p.get("case")
    if not isinstance(c, dict): return False
    return bool((c.get("failure") or "").strip()) and bool((p.get("draft") or "").strip())

def _order(p):
    """Blind labels: which of A/B is the failure, decided by a hash (stable, not always A)."""
    h = int(hashlib.sha1((str(p.get("id")) + str(p.get("title"))).encode()).hexdigest(), 16)
    return ("pos", "neg") if h % 2 == 0 else ("neg", "pos")

def build(props, workdir, rewrite=True, language=None, send_images=True):
    """-> (content blocks for ONE call, key {rule id: {"pid", "R1-A": "pos"|"neg", ...}}, media)."""
    media, key, parts = Media(workdir, send_images), {}, []
    for i, p in enumerate(props, 1):
        rid, case = f"R{i}", p["case"]
        cases = {"pos": {"text": case["failure"][:FAIL_CHARS], "artifacts": case.get("artifacts") or []}}
        neg = case.get("negative") or None
        if neg and ((neg.get("text") or "").strip() or neg.get("artifacts")):
            cases["neg"] = {"text": (neg.get("text") or "")[:FAIL_CHARS], "artifacts": neg.get("artifacts") or []}
        order = [x for x in _order(p) if x in cases]
        key[rid] = {"pid": p["id"]}
        seg = [f"=== {rid} ===", "RULE:", rule_text(p)]
        for letter, which in zip("AB", order):
            key[rid][f"{rid}-{letter}"] = which
            ids, texts = media.case(cases[which]["artifacts"])
            seg += [f"CASE {rid}-{letter}:", cases[which]["text"] or "(no text: see the images)"]
            if ids: seg.append("images: " + ", ".join(ids))
            seg += texts
        parts.append("\n".join(seg))
    head = (VERIFY.replace("{LANGUAGE}", language or "English").replace("{REWRITE}", REWRITE if rewrite else "")
            .replace("{REWRITE_FIELD}", ',"rewrite":null' if rewrite else ""))
    blocks = media.blocks() + [{"type": "text", "text": head + "\n\n" + "\n\n".join(parts)}]
    return blocks, key, media

def read_answer(ans, key):
    """checker JSON -> {pid: {"pos": res|None, "neg": res|None, "has_neg": bool, "rewrite": {...}|None}}"""
    by_rule = {r.get("rule"): r for r in (ans or {}).get("results", []) if isinstance(r, dict)}
    out = {}
    for rid, k in key.items():
        r = by_rule.get(rid) or {}
        got = {c.get("case"): c for c in r.get("cases", []) if isinstance(c, dict)}
        res = {"pos": None, "neg": None, "has_neg": "neg" in k.values(), "rewrite": r.get("rewrite") or None}
        for label, which in k.items():
            if label == "pid": continue
            res[which] = got.get(label)
        out[k["pid"]] = res
    return out

def apply_rewrite(draft, rw):
    old, new = (rw.get("old") or "").strip(), (rw.get("new") or "").strip()
    if not new: return draft
    if old and old in draft: return draft.replace(old, new, 1)
    return draft.rstrip() + "\n" + new

def _summary(r):
    def one(x):
        if not x: return None
        return {k: x.get(k) for k in ("flags", "shows_defect", "rule_line", "reason")}
    return {"positive": one(r["pos"]), "negative": one(r["neg"]), "negative_tested": r["has_neg"]}

def verify_all(proposals, ask, workdir=None, rewrite=True, language=None, send_images=True):
    """Fills p["proof"] for every proposal (in place). ask(content_blocks, what) -> parsed JSON (one headless call).
    Returns {"calls": n, "tested": n, "statuses": {pid: status}, "dropped_images": n}."""
    tests = [p for p in proposals if testable(p)]
    for p in proposals:
        if p not in tests: p["proof"] = {"status": "n/a"}
    info = {"calls": 0, "tested": len(tests), "statuses": {}, "dropped_images": 0}
    if not tests: return info
    own_dir = workdir is None
    workdir = workdir or tempfile.mkdtemp(prefix="proof_")
    try:
        blocks, key, media = build(tests, workdir, rewrite, language, send_images)
        info["dropped_images"] += media.dropped
        info["calls"] += 1
        res = read_answer(ask(blocks, "verify"), key)
        redo = []
        for p in tests:
            r = res.get(p["id"]) or {"pos": None, "neg": None, "has_neg": False, "rewrite": None}
            st = outcome(r["pos"], r["neg"] if r["has_neg"] else None)
            p["proof"] = {"status": st, **_summary(r), "all_images_attached": media.dropped == 0}
            if st in ("missed", "overfires") and rewrite and r.get("rewrite") and (r["rewrite"].get("new") or "").strip():
                p["proof"]["rewrite"] = r["rewrite"]
                redo.append(p)
        if redo:
            trial = [dict(p, draft=apply_rewrite(p["draft"], p["proof"]["rewrite"])) for p in redo]
            redir = os.path.join(workdir, "re"); os.makedirs(redir, exist_ok=True)
            blocks, key, media = build(trial, redir, False, language, send_images)
            info["dropped_images"] += media.dropped
            info["calls"] += 1
            try:
                res2 = read_answer(ask(blocks, "reverify"), key)
            except Exception as e:                                  # first-pass verdicts stand; the rewrite stays a suggestion
                for p in redo: p["proof"]["rewrite_error"] = repr(e)[:200]
                info["statuses"] = {p["id"]: p["proof"]["status"] for p in tests}; info["reverify_error"] = repr(e)[:200]
                return info
            for p, t in zip(redo, trial):
                r = res2.get(p["id"]) or {"pos": None, "neg": None, "has_neg": False}
                st2 = outcome(r["pos"], r["neg"] if r["has_neg"] else None)
                first = {k: v for k, v in p["proof"].items() if k != "rewrite"}
                p["proof"] = {"status": st2, **_summary(r), "rewritten": True, "rewrite": p["proof"]["rewrite"], "first_pass": first}
                if st2 == "caught":
                    p["draft_original"], p["draft"] = p["draft"], t["draft"]
                else:
                    p["proof"]["status"] = first["status"]          # keep the original draft and the first verdict
                    p["proof"]["rewrite_also_failed"] = st2
        info["statuses"] = {p["id"]: p["proof"]["status"] for p in tests}
        return info
    finally:
        if own_dir: shutil.rmtree(workdir, ignore_errors=True)

def mark(status):
    return C.t(MARK_KEY[status]) if status in MARK_KEY else str(status)

def label(p):
    """Short outcome label for the decision question and the notes."""
    pr = p.get("proof") or {}
    st = pr.get("status")
    if not st: return ""
    s = mark(st)
    if st == "caught" and pr.get("rewritten"):
        s += C.t("after_rewrite", first=mark((pr.get("first_pass") or {}).get("status")))
    if st == "caught" and not pr.get("negative_tested", True): s += C.t("no_negative")
    if pr.get("rewrite_also_failed"): s += C.t("rewrite_failed")
    return s
