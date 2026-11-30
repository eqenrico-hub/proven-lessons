# Changelog

## v0.1.0 (2026-11-29)

First public version.

- Hooks on `PreCompact` and `SessionEnd` queue the session; a detached background run harvests the new part of the transcript, including failed tool calls, subagent shortfalls and reviewer reports.
- Proposals: new skill, extend an existing skill, or memory rule. Each one is compared with your existing skills, CLAUDE.md files and memory, so already-covered lessons are not proposed again.
- Proof layer: every rule born from a failure is tested by a separate, blind `claude -p` call on that failure and, when there is one, on a good case from the same session. Verdicts: ✓ catches its failure, ✗ misses it, ⚠ also flags the good case. One automatic rewrite and one re-check for rules that fail.
- Decision question at your next message (multi-select). Nothing is saved unless you tick it.
- Ledger with a failure signature per saved rule; recurrences are matched on later harvests and turned into "strengthen" proposals.
- Effectiveness report (Markdown) with usage counts from transcripts, runs without recurrence and a status per skill or rule; monthly retire-or-merge suggestions (retiring moves, never deletes).
- `/proven-lessons:harvest` (status, run, decide, report, config, retry) and `/proven-lessons:session-harvest` (the same method by hand, in the chat).
- Automated sessions are skipped: `claude -p` / Agent SDK calls (entrypoint `sdk-*`, or a content test for transcripts without the field) are never queued, harvested or asked the decision question. The plugin's own calls are excluded too.
- Locked-down background calls (`--tools ""`, hooks disabled, `--safe-mode`, `--no-session-persistence`), per-call token log, Python standard library only.
