# Proven Lessons

**Rules in your CLAUDE.md that nobody tested are just hopes.** Proven Lessons tests each rule on the mistake it came from, and tells you when the mistake comes back anyway.

A Claude Code plugin that turns your sessions into skill and memory proposals, tests each rule on the failure it came from before you see it, and then tracks whether the rules you saved actually stop that failure from coming back.

[![tests](https://github.com/eqenrico-hub/proven-lessons/actions/workflows/test.yml/badge.svg)](https://github.com/eqenrico-hub/proven-lessons/actions/workflows/test.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-orange.svg)](#install)

**Install in 30 seconds**, inside Claude Code:

```
/plugin marketplace add eqenrico-hub/proven-lessons
/plugin install proven-lessons@proven-lessons
```

Nothing is saved without your tick, and your data stays on your machine. It does run background `claude -p` calls on your own Claude Code (about $0.60 per harvest at API prices; on a subscription they count against your limits), and it works in Claude Code only for now. [How it works and the real numbers](#what-is-different-here) · [Privacy](PRIVACY.md)


![Demo: the decision question with each rule's verdict, then the effectiveness report (synthetic data)](assets/demo.gif)

## The problem

Claude repeats the same mistakes across sessions. It says "done" without running the tests, misses the same layout defect again, retries the command that failed last week.

Memory helps, but most memory is written by vibes. A lesson is noted down because it *sounds* right. Nobody checks that the rule would have caught the mistake it was written for, or notices when the mistake comes back anyway. Over time, skills pile up that no one uses.

## What is different here

| | |
|---|---|
| **Rules proven on their own failure** | Every rule born from a failure is sent to a second, independent Claude call. That call sees only the rule text, the failure as it was reported (with its screenshots or video frames) and a case from the same session where things were fine. It does not know which case is which. The verdict is ✓ the rule catches its failure, ✗ the rule misses it, or ⚠ the rule also flags the good case. A rule that fails gets one automatic rewrite and one re-check, and you see both versions. |
| **Controls against a rule that only echoes its chat** | The checker also gets, as a blind third case, the hardest good case (closest wording) from another session. A deterministic overlap check marks rules that mostly repeat their own chat ("echo risk"). Over-flags are counted apart from misses, with a false-positive rate, because those rules get deleted. |
| **Mechanical rules become hooks** | A rule a program can decide (a forbidden import, a path outside the repo) is not sent to a model: it is offered as a hook and tested by Claude on the failure's files before you save it. Judgment rules keep the blind check. |
| **Recurrence tracking** | Each rule you save goes into a ledger with a *signature*: the class of failure it should prevent. Every later harvest checks new failures against those signatures. When a saved rule did not stop its failure, you get a proposal to strengthen it, and the ledger counts the recurrence. |
| **Effectiveness report** | A local Markdown table, rewritten after every run, shows each skill and rule with when it was saved, how often it was used (counted from your transcripts, no tokens), how many runs passed without a recurrence, and a status: *useful*, *needs strengthening*, *unused for 30 days*, or *retire candidate*. |
| **Retire suggestions** | Once a month, skills unused for 60 days are offered as "retire or merge". Retiring moves the folder to `~/.claude/skills_retired/`. Nothing is deleted. |
| **You always decide** | Nothing is saved automatically. When proposals are ready, Claude asks you a multi-select question. It saves only what you tick. |
| **No generated code runs on its own** | If a proposal contains a script, regex or test, the harvest never runs it. After you pick it, Claude runs it in the chat on the real files of the failure before saving it. |

## A short demo (synthetic)

You work as usual. Before a compaction, or when you close the chat, the session is queued. A background run reads the new part of the transcript, including failed tool calls, subagent shortfalls and reviewer reports. At your next message, Claude asks:

```
 Skill harvest from this chat: which ones should I save?  (nothing is saved yet)

 [x] ✓ catches its failure · No overlay may cover a control
       extend_skill -> ui-review · tested on: "the yellow tooltip covers about half of
       the blue Save button" + a clean screenshot. Passed only after the automatic
       rewrite (first: ⚠ also flags the good case); compare before/after.
 [x] ✓ catches its failure (no negative case) · Strengthen "Run the test suite
       before saying done": the failure came back
       extend_skill -> release-checklist · the rule saved on 2026-01-01 (L1) did not
       prevent: "the e2e suite was not run before the task was reported done"
 [ ] ✗ misses its failure · Commit messages must start with a verb
       the checker: "the rule is about commit messages; the case is a screenshot"
 [ ] — no failure to test · Quote the command's summary line
       memory_rule -> report-style · from: "paste the summary line, not your summary"
```

A month later, the effectiveness report (`~/.claude/proven-lessons/effectiveness.md`) looks like this:

| Skill / rule | Kind | Saved on | Used (n) | Last | Last 30 days | Runs without recurrence | Recurrences (open) | Status |
|---|---|---|---|---|---|---|---|---|
| release-checklist | skill | 2026-01-01 | 14 (tool 9, read 5) | 2026-02-03 | 11 | 23 | 1 (1) | needs strengthening |
| legacy-deploy | skill | before the ledger (file from 2025-10-02) | 0 | — | 0 | — | 0 (0) | retire candidate |
| ui-review | skill | 2026-01-02 | 6 (tool 6) | 2026-02-01 | 6 | 24 | 0 (0) | useful |
| report-style | memory rule | 2026-01-02 | 3 (read 3) | 2026-01-29 | 3 | 24 | 0 (0) | useful |

## Numbers from the author's own use

On the author's first 3 real chats (a few hours, one long chat harvested 22 times as it grew), the harvest made 103 proposals. 60 of them came from a concrete failure and were tested on it. On the first check, 49 caught their failure, 6 missed it and 5 also flagged the good case. The automatic rewrite fixed 4 of the 6 it tried, so 53 of 60 passed in the end. He saved 96 and rejected 6. Recurrence tracking has no meaningful data yet: the ledger was hours old. How each number was counted: [launch/numbers.md](launch/numbers.md).

## Try it in three prompts

After a few chats (or right away, on the chat you are in), inside Claude Code:

1. `/proven-lessons:session-harvest` — run the method by hand on this conversation. You get the multi-select question with each rule's verdict.
2. `/proven-lessons:harvest status` — see what is queued, running or waiting for your decision, and what it has cost so far.
3. `/proven-lessons:harvest report` — print the effectiveness report: which saved rules are used, which let the failure come back, which are retire candidates.

## Install

Inside Claude Code:

```
/plugin marketplace add eqenrico-hub/proven-lessons
/plugin install proven-lessons@proven-lessons
```

Then restart Claude Code, or run `/reload-plugins`. That's it: Claude Code registers the plugin's hooks when the plugin is enabled. You don't edit `settings.json` by hand, and no install script touches it.

### Skill-only edition

Prefer no hooks and no background process? `plugins/proven-lessons-lite` is the same method as a single skill you run by hand (no scripts, no hooks): `/plugin install proven-lessons-lite@proven-lessons`. The full plugin above is the one with the automation and the ledger.

### Other agents (manual mode)

The background automation is a Claude Code plugin. The method itself is also a plain Agent Skill, so you can use it by hand in other agents that load `SKILL.md` skills (Codex, OpenCode, Cursor, Gemini CLI and others):

```
npx skills add eqenrico-hub/proven-lessons --skill session-harvest
```

| | Claude Code plugin | Other agents (skill only) |
|---|---|---|
| Run the method on a conversation, you pick what to save | yes | yes, you ask for it |
| Automatic background harvest before compaction / at chat end | yes | no |
| Each rule tested blind on its own failure | yes | only if the agent can start a second call |
| Ledger, recurrence tracking, effectiveness report | yes | no |

Tested only in Claude Code so far. If it does not work in your agent, please [open an issue](https://github.com/eqenrico-hub/proven-lessons/issues/new/choose) and say which one.

**Requirements:** Claude Code with plugin support (tested on 2.1.322), and Python 3.9+ on `PATH` (standard library only). Optional: `ffmpeg` to attach video frames. For screenshots, any one of `sips` (built into macOS), Pillow or `ffmpeg`. Tested on macOS; Linux should work. On Windows the hooks need Git Bash (`sh`), which is untested. If Python is missing, the hooks do nothing and Claude tells you once.

## Use

- **Automatic:** nothing to do. The harvest runs in the background before each compaction and when a chat ends. Proposals from a chat you already closed are offered in the next chat you open, once.
- `/proven-lessons:harvest status` shows what is queued, running or waiting for your decision, and the token cost so far.
- `/proven-lessons:harvest run` harvests this session now.
- `/proven-lessons:harvest decide` brings back the pending question (if you answered "later").
- `/proven-lessons:harvest report` prints the effectiveness report.
- `/proven-lessons:harvest config` shows where everything lives.
- `/proven-lessons:session-harvest` runs the same method by hand, in the chat, on the current conversation.

## Configuration

Put any of these keys in `~/.claude/proven-lessons/config.json`. Every key is optional.

| Key | Default | What it does |
|---|---|---|
| `language` | `"English"` | Language of the proposals, the decision question and the report. The UI labels come from `i18n/en.json`. To translate them, copy that file to `i18n/<language>.json`. |
| `model` | `""` | Model for the harvest and verify calls (`"opus"`, `"sonnet"`, …). Empty means the model of the session being harvested, else your CLI default. |
| `report_path` | `""` | Where the effectiveness report goes, for example a file in your notes folder. Empty means `~/.claude/proven-lessons/effectiveness.md`. |
| `notes_dir` | `""` | Also write each run's proposals as Markdown into this folder. |
| `skills_dirs` | `[]` | Extra skill folders to compare against. `~/.claude/skills` and the project's `.claude/skills` are always read. |
| `verify` | `true` | The proof layer. Turning it off saves one call per run. |
| `send_images` | `true` | Attach screenshots and video frames cited in a failure to the verify call. |
| `min_new_chars` | `2000` | Skip a run when the new part of the chat is shorter than this. |
| `reask_after_prompts` | `15` | If you answer "later", the question comes back after this many prompts. |
| `observe_days` / `retire_after_days` | `30` / `60` | Thresholds for "unused" and "retire candidate". |
| `failure_words` | `""` | Extra regex marking a shortfall in an agent report, for reports written in your own language. |
| `claude_bin` | `""` | Path to the `claude` CLI if it is not on `PATH`. |

Environment overrides: `PROVEN_LESSONS_<KEY>`, for example `PROVEN_LESSONS_MODEL=sonnet`. The data dir is `$PROVEN_LESSONS_HOME`, else `<CLAUDE_CONFIG_DIR or ~/.claude>/proven-lessons`.

## Safety and privacy

- **Local first.** Transcripts are read on your machine. The excerpt, the failures and the cited images are sent only to **your own `claude -p`**: the same CLI, account and provider your sessions already use. No other service is called.
- **The background calls are locked down.** They run with `--tools ""` (no tools at all, so they cannot read files, run commands or browse; images are passed inline), with all hooks disabled, with `--safe-mode` (none of your CLAUDE.md, skills, plugins or MCP servers load), and with `--no-session-persistence` (they leave no transcripts).
- **What the checker can see is restricted.** It sees only files that the session itself cited and that exist on disk. The harvest model refers to them by id from a fixed list, so it cannot add a path of its own. Paths that look like secrets are skipped: `.ssh`, `.env`, keys, tokens, credentials, `settings.json`.
- **Nothing is auto-saved.** Your skills, CLAUDE.md files and memory are written only in the chat, after you pick.
- **No generated code is auto-executed.** The only processes the plugin starts are your `claude` CLI, `ffmpeg`/`ffprobe`/`sips` on cited media, and its own scripts.
- **Data stays in one folder:** `~/.claude/proven-lessons/`. It holds the queue, proposals (JSON + Markdown), the ledger, the usage index, logs and the report.

### Cost

Each run makes **one harvest call plus one verify call**. A second verify call happens only when a rule was rewritten. Measured on 17 runs over real chats:

| Call | Input tokens (median, range) | Output tokens (median) | API-equivalent cost, Opus-class model |
|---|---|---|---|
| harvest | 53k (41k – 84k) | 7.0k | ~$0.57 |
| verify | 6k (4k – 18k) | 2.0k | ~$0.08 |
| re-verify (5 of 17 runs) | 4k | 0.9k | ~$0.04 |

Per run: median ~$0.61 (range $0.50 – $1.50).

These are client-side estimates. On a subscription, they count against your usage limits instead. Each call also carries a fixed ~3.6k-token CLI overhead. To spend less, use a smaller `model`, raise `min_new_chars`, or set `verify: false`. Every call is logged in `~/.claude/proven-lessons/logs/tokens.jsonl`.

## Support

Questions, a wrong verdict or a bug: [open an issue](https://github.com/eqenrico-hub/proven-lessons/issues/new/choose) or start a [discussion](https://github.com/eqenrico-hub/proven-lessons/discussions). Security problems: see [SECURITY.md](SECURITY.md).

## Uninstall

```
/plugin uninstall proven-lessons@proven-lessons
/plugin marketplace remove proven-lessons
```

This removes the hooks and skills. Two things stay on purpose:
- The skills and rules you saved belong to you, and they stay where you saved them.
- The plugin's data folder `~/.claude/proven-lessons/` stays too. Look inside, then delete it yourself if you no longer want the ledger.

## Compared with what exists

**Built-in memory (CLAUDE.md + auto memory).**
- Zero setup, always on, no extra calls. Auto memory lets Claude write notes about your corrections into `~/.claude/projects/<project>/memory/` as it works.
- Use it. Proven Lessons doesn't replace it: it reads it, so it can say "already covered" instead of proposing duplicates.
- What it adds is the part built-in memory doesn't do: a test of each rule against its own failure, a ledger of recurrences, and usage and retirement data.

**Community projects** (from their READMEs, checked 2026-11-11):
- **[claude-reflect](https://github.com/BayramAnnakov/claude-reflect)**, about 1.9k stars, is the closest in spirit and the most mature. Hooks capture your corrections, each gets a confidence score with decay, and `/reflect` lets you review them before they are synced to CLAUDE.md / AGENTS.md. It also spots repeated workflows as skill candidates.
- **[claude-memory-compiler](https://github.com/coleam00/claude-memory-compiler)**, about 1.3k stars, uses SessionEnd/PreCompact hooks and the Agent SDK to compile sessions into knowledge articles that are injected at session start.
- **[claude-diary](https://github.com/rlancemartin/claude-diary)**, about 385 stars, writes diary entries via `/diary` or a PreCompact hook, and `/reflect` updates CLAUDE.md from them.
- **[ECC continuous-learning-v2](https://github.com/affaan-m/ECC)** observes tool use through hooks and builds confidence-weighted "instincts" that can be promoted to skills.
- **[skill-drilla](https://github.com/kingfly55/skill-drilla)** mines transcripts for recurring patterns and skills.
- The [claude-skills](https://github.com/HehewCrew/claude-skills) collection has an on-demand `skill-harvest` skill that proposes up to five candidates.
- **[task-observer (one-skill-to-rule-them-all)](https://github.com/rebelytics/one-skill-to-rule-them-all)**, about 3.8k stars, is a meta-skill that logs corrections and gaps during sessions and turns them into skill updates and new skill candidates, each with its evidence. Nothing changes until you approve it.
- **[darwin-skill](https://github.com/alchaincyf/darwin-skill)**, about 6.9k stars, optimises existing skills against a rubric, with independent judges and test prompts. It keeps a change or reverts it.
- **[compounded](https://github.com/ankitkr3/compounded)** puts approved lessons on a trust ladder: a rule earns trust through clean uses, and one correction sends it a step back.
- **[nomore](https://github.com/globalmpc/nomore)** finds instructions you keep repeating, without an LLM, turns them into CLAUDE.md rules, and flags rules you still have to repeat.

How this one differs, honestly:
- The confidence scores above estimate whether a learning is *real*, from how often and how explicitly it appeared. Here the question is whether the rule, *read literally, would have flagged the failure it was written for* without flagging a good case. That is checked by a separate blind call, with the screenshots when there are any.
- darwin-skill also tests, but it scores a whole skill against a rubric and test prompts. The test here is narrower: one rule against the one failure it was born from.
- Recurrence signals exist elsewhere too: compounded demotes a rule after a correction, and nomore flags rules you keep repeating. The ledger here matches new failures against each saved rule's failure class, then proposes a fix to that rule. On top of that come usage counts from your transcripts and retirement suggestions.

The other projects do things this one doesn't: AGENTS.md sync, knowledge articles, real-time capture of corrections without a model call. If you want any of those, they are good choices, and this plugin can run next to them.

**Limits.**
- "✓ catches its failure" is one model's judgement on one or two cases. It is not a proof of correctness. It filters out rules that don't even match the failure they were written for.
- A prevented failure leaves no trace, so "prevented" is measured indirectly: harvest runs after the save in which that class of failure did not come back.
- Usage history starts at the oldest transcript on disk. Claude Code deletes old transcripts after `cleanupPeriodDays`, though the plugin's index keeps the counts it has seen. Retire suggestions therefore need about 60 days of observation.

## FAQ

**Does it change my skills or CLAUDE.md on its own?** No. Saving only happens in the chat, after you tick a proposal in the question.

**Does it run on my scripts' `claude -p` calls?** No. `SessionEnd` also fires when a script, an app or the Agent SDK calls Claude headlessly, and those sessions are your product's prompts, not a chat with you. The plugin recognises them (the transcript's `entrypoint` is `sdk-cli` / `sdk-ts` / `sdk-py`, or the same value is in the hook's `CLAUDE_CODE_ENTRYPOINT`; for old transcripts without the field, a content test is used instead). It doesn't queue them, harvest them, spend a model call on them, or put the decision question into their prompt. This was a real bug in the author's pre-release build: his own apps' calls produced 191 harvest runs in under two hours. The plugin's own background calls are excluded the same way, and they also run with hooks disabled and leave no transcript.

**Will it slow down my sessions?** No. The hooks only queue the session and return immediately, well inside the 1.5 s budget Claude Code gives `SessionEnd`. The work runs in a detached background process, one at a time.

**What if I'm offline or out of usage?** The run fails, stays queued, and is retried at most every 10 minutes. After 5 failures, Claude tells you once and `/proven-lessons:harvest retry` restarts it.

**Two chats open at once?** Each session's proposals are asked in that session. Proposals from a closed chat are claimed by the first chat that sees them, so you're never asked twice.

**API key, Bedrock or Vertex?** The plugin calls your `claude` CLI, so it uses whatever that CLI is configured with.

**Can I see exactly what was sent?** Yes. The proposals file records the cases, the artifact list and the token counts. The prompts are in `scripts/runner.py` (`PROMPT`) and `scripts/verify.py` (`VERIFY`).

## Development

```
python3 -m unittest discover -s tests -v     # or: python3 -m pytest tests
```

The tests run offline in a throwaway `HOME` / `CLAUDE_CONFIG_DIR` and never touch your real `~/.claude`. The session and the "recorded" Claude answers are synthetic: `tests/fixture_session.py` and `tests/make_recorded.py`. The smoke test runs the real `hooks/hooks.json` commands end to end against a stand-in `claude` (`tests/fake_claude.py`). When the `claude` CLI is on `PATH`, it also runs `claude plugin validate` and installs the plugin into the temporary config dir.

## License

MIT, see [LICENSE](LICENSE).
