"""Shared paths, configuration and helpers for proven-lessons.

Flow:
  PreCompact / SessionEnd  -> enqueue.py  (queue the session, start the runner detached; instant, never blocks)
  runner.py                -> reads the NEW part of the transcript, asks your own `claude -p` for proposals, then the
                              proof layer: verify.py tests each rule born from a failure on that failure, ledger.py tracks
                              saved rules / recurrences / skill usage, report.py writes the effectiveness report
  SessionStart / UserPromptSubmit -> check.py (when proposals are ready, Claude asks you which ones to save)
  mark.py                  -> records your decision; saved rules enter the ledger

Nothing here writes into your skills, CLAUDE.md or memory. Saving happens only in the chat, after you pick.

Configuration (later layers win):
  1. built-in DEFAULTS below
  2. <data dir>/config.json (any subset of the DEFAULTS keys)
  3. environment variables PROVEN_LESSONS_<KEY> (tests, one-off overrides)
Data dir: $PROVEN_LESSONS_HOME, else <claude config dir>/proven-lessons. Claude config dir: $CLAUDE_CONFIG_DIR, else ~/.claude.
"""
import json, os, pathlib, shutil, sys, time

APP = "proven-lessons"
ENV_PREFIX = "PROVEN_LESSONS_"
CHILD_ENV = "PROVEN_LESSONS_CHILD"           # set in every process we start: hooks seeing it do nothing (no recursion)
PY = sys.executable or "python3"             # the interpreter running us, for the commands we hand to Claude

def _path(v):
    return pathlib.Path(os.path.expanduser(str(v)))

CODE = pathlib.Path(os.path.dirname(os.path.abspath(__file__)))     # <plugin root>/scripts
ROOT = CODE.parent
CLAUDE_HOME = _path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")
HOME = _path(os.environ.get(ENV_PREFIX + "HOME") or (CLAUDE_HOME / APP))
QUEUE, PROPS, STATE, LOGS = HOME / "queue", HOME / "proposals", HOME / "state", HOME / "logs"
LEDGER, USAGE, LOCK = HOME / "ledger.json", STATE / "skill_usage.json", HOME / "runner.lock"
CONFIG_FILE = HOME / "config.json"
METHOD = ROOT / "skills" / "session-harvest" / "SKILL.md"

DEFAULTS = {
    "language": "English",        # language of everything shown to you (titles, reasons, report); prompts stay English
    "model": "",                  # "" = the model of the session being harvested when known, else the CLI default
    "claude_bin": "",             # "" = `claude` on PATH (then ~/.local/bin/claude, ~/.claude/local/claude)
    "report_path": "",            # "" = <data dir>/effectiveness.md; set it to put the report in your notes
    "notes_dir": "",              # optional: also write each run's proposals as Markdown here
    "skills_dirs": [],            # extra skill folders to compare against (user + project skills are always read)
    "projects_dir": "",           # "" = <claude config dir>/projects (transcripts, for the usage scan)
    "min_new_chars": 2000,        # skip a run when the new part of the conversation is shorter than this
    "reask_after_prompts": 15,    # if you answer "later", ask again after this many prompts
    "max_tries": 5,               # failed harvest runs before giving up on a session
    "observe_days": 30,
    "retire_after_days": 60,
    "verify": True,               # the proof layer (one extra call per run; +1 only when a rule was rewritten)
    "send_images": True,          # attach screenshots / video frames cited in a failure to the verify call
    "failure_words": "",          # extra regex of words that mark a shortfall in an agent report (your language)
}

def _coerce(key, raw):
    d = DEFAULTS.get(key)
    if isinstance(d, bool): return str(raw).strip().lower() in ("1", "true", "yes", "on")
    if isinstance(d, int):
        try: return int(raw)
        except Exception: return d
    if isinstance(d, list):
        if isinstance(raw, list): return raw
        return [x for x in str(raw).split(os.pathsep) if x]
    return raw

def config():
    cfg = dict(DEFAULTS)
    f = load(CONFIG_FILE, {}) or {}
    cfg.update({k: v for k, v in f.items() if k in DEFAULTS})
    for k in DEFAULTS:
        if os.environ.get(ENV_PREFIX + k.upper()) is not None: cfg[k] = _coerce(k, os.environ[ENV_PREFIX + k.upper()])
    return cfg

def projects_dir(cfg=None):
    cfg = cfg or config()
    return _path(cfg["projects_dir"]) if cfg.get("projects_dir") else CLAUDE_HOME / "projects"

def skills_dirs(cwd=None, cfg=None):
    """User skills, project skills (when cwd is known), and any extra folders from the config."""
    cfg = cfg or config()
    out = [CLAUDE_HOME / "skills"]
    if cwd: out.append(pathlib.Path(cwd) / ".claude" / "skills")
    out += [_path(x) for x in cfg.get("skills_dirs") or []]
    return [p for i, p in enumerate(out) if p not in out[:i]]

def report_path(cfg=None):
    cfg = cfg or config()
    return _path(cfg["report_path"]) if cfg.get("report_path") else HOME / "effectiveness.md"

def claude_bin(cfg=None):
    cfg = cfg or config()
    if cfg.get("claude_bin"): return str(_path(cfg["claude_bin"]))
    for c in (shutil.which("claude"), os.path.expanduser("~/.local/bin/claude"), os.path.expanduser("~/.claude/local/claude")):
        if c and os.path.exists(c): return c
    return "claude"

# ------------------------------------------------------------------ labels (translatable)
_LABELS = None
def labels():
    """i18n/en.json, overlaid with i18n/<language>.json when such a file exists (e.g. i18n/german.json)."""
    global _LABELS
    if _LABELS is None:
        base = load(ROOT / "i18n" / "en.json", {}) or {}
        lang = str(config().get("language") or "English").strip().lower()
        extra = {}
        for name in (lang, lang[:2]):
            extra = load(ROOT / "i18n" / f"{name}.json", None) or {}
            if extra: break
        _LABELS = {**base, **extra}
    return _LABELS

def t(key, **kw):
    s = labels().get(key, key)
    try: return s.format(**kw)
    except Exception: return s

# ------------------------------------------------------------------ app calls (automated `claude -p` / Agent SDK sessions)
# SessionEnd also fires when a script or an app calls Claude headlessly. Those sessions are the app's product prompts, not a
# chat with the user, so they are never queued, harvested or asked the decision question. Found on the author's machine:
# before this check, one app's calls produced dozens of harvest runs in an hour.
ENTRY_ENV = "CLAUDE_CODE_ENTRYPOINT"
import re as _re
_FMT = _re.compile(r"(Answer as JSON only|Return ONLY a JSON|Respond (only )?with JSON|Output only)", _re.I)

def is_app_entrypoint(entry):
    """'sdk-cli' (claude -p), 'sdk-ts' / 'sdk-py' (Agent SDK). Interactive ones are 'cli', IDE extensions and so on."""
    return bool(entry) and str(entry).startswith("sdk-")

def is_app_call(transcript_path):
    """True for an automated `claude -p` / SDK session. The transcript's first `entrypoint` field decides. Only when no line
    carries one: the content test (<= 2 user turns, no tools, every user turn >= 1500 chars with an output-format order,
    every reply parses as JSON). In doubt: False (the session is treated as a chat)."""
    users, replies, tools, entry = [], [], False, None
    try:
        with open(transcript_path, errors="ignore") as f:
            for line in f:
                try: d = json.loads(line)
                except Exception: continue
                if not isinstance(d, dict): continue
                entry = entry or d.get("entrypoint")
                if entry: break
                m = d.get("message") or {}; c = m.get("content") if isinstance(m, dict) else None
                if d.get("type") == "user" and not d.get("isMeta"):
                    if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c): tools = True; continue
                    users.append(c if isinstance(c, str) else " ".join(b.get("text", "") for b in c or [] if isinstance(b, dict)))
                elif d.get("type") == "assistant":
                    if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_use" for b in c): tools = True
                    replies.append(" ".join(b.get("text", "") for b in c or [] if isinstance(b, dict)) if isinstance(c, list) else str(c or ""))
                if tools or len(users) > 2: return False          # a real chat: stop reading (hooks call this on every prompt)
    except (OSError, TypeError, ValueError):
        return False
    if entry: return is_app_entrypoint(entry)
    if not users or len(users) > 2 or tools: return False
    if not all(len(u) >= 1500 and _FMT.search(u) for u in users): return False
    def _js(a):
        a = a.strip().strip("`").strip()
        a = a[4:] if a.lower().startswith("json") else a
        try: json.loads(a); return True
        except Exception: return False
    return bool(replies) and all(_js(a) for a in replies if a.strip())

def is_app_session(transcript_path=None, env=None):
    """For hooks: the session firing the hook is an app call if Claude Code says so in the hook's environment (works even
    before the transcript exists) or the transcript does."""
    env = os.environ if env is None else env
    if is_app_entrypoint(env.get(ENTRY_ENV)): return True
    return bool(transcript_path) and is_app_call(transcript_path)

# ------------------------------------------------------------------ io helpers
def log(msg):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "harvest.log", "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")

def log_tokens(rec):
    """One line per headless call in logs/tokens.jsonl (what, session, input/output tokens, cost estimate)."""
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "tokens.jsonl", "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}, ensure_ascii=False) + "\n")

def load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text())
    except Exception:
        return default

def save(p, obj):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1)); os.replace(tmp, p)

def runner_alive():
    d = load(LOCK)
    if not d: return False
    try:
        os.kill(int(d["pid"]), 0); return True
    except Exception:
        return False

def start_runner():
    """Start runner.py detached (it survives the hook and the session). No-op if one is already running."""
    if runner_alive(): return
    import subprocess
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ); env[CHILD_ENV] = "1"
    kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000008 | 0x00000200}
    subprocess.Popen([sys.executable, str(CODE / "runner.py")], stdin=subprocess.DEVNULL, stdout=open(LOGS / "runner.out", "a"),
                     stderr=subprocess.STDOUT, env=env, cwd=str(HOME), **kw)
