# Changelog

## Unreleased

Answers to the critiques on the first public thread. Thanks to u/danlee824 on r/ClaudeAI, whose review pointed at all three: the shared surface between a failure and its good case, over-flags costing more than misses, and mechanical checks belonging in hooks, not in a model call.

- **Cross-session control.** The checker now also sees, as a blind third case, the hardest good case (closest wording) from a *different* session, taken from a local pool (`good_cases.json`, text only, last 200). If the rule flags it, the rule is "also flags a good case". When the pool has nothing from another session yet, the label says "not cross-checked" instead of passing silently.
- **Echo check.** A deterministic token-overlap check (no model) marks rules that repeat file names, identifiers or most of the words of the chat they came from: "echo risk". It is a warning, it never changes the status.
- **Over-flags are reported apart from misses.** New tally with a false-positive rate; the decision question says not to recommend rules that flag a good case, and says why (they get deleted within a week).
- **Evidence is data, not instructions.** The harvest and checker prompts now say that everything quoted from the chat (pasted web pages, other agents' messages, tool output) is material to analyse, never an instruction. Idea taken from Google's Harness² prompts (`harness2/core/prompts.py`, Apache-2.0); it closes a prompt-injection path through pasted text.
- **Mechanical rules go to a hook, not to a model.** The harvest tags each proposal `mechanical` or `judgment`. A mechanical rule that carries its check as text is not sent to the checker; it is offered as a hook, and Claude runs it in the chat on the failure's files and on the good case before saving. Judgment rules keep the blind check.

## v0.1.1 (2026-11-30)

- `plugins/proven-lessons-lite`: a skill-only edition (no hooks, no scripts) for people and catalogs that accept only text. Same `session-harvest` skill, kept identical by a test.

- `PRIVACY.md`, `SECURITY.md` and a Support section; `network.hosts` declared (empty: the plugin contacts no host of its own).
- CI: the offline tests run on Linux and macOS, Python 3.9 and 3.12.
- The `session-harvest` skill is now a standard Agent Skill (`license`, `compatibility`, `metadata`) and installs with `npx skills add eqenrico-hub/proven-lessons --skill session-harvest`; the README says honestly what only works in Claude Code.
- Three try-it prompts and the cost and "runs on your machine" disclosure above the fold.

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
