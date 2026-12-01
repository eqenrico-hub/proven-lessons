# Privacy

Proven Lessons has no server, no account, no telemetry and no analytics. Nothing is sent to the author or to any third party.

## What it reads
- Your Claude Code session transcripts (the `.jsonl` files Claude Code already keeps), and the skill and memory files you already have, so it does not propose a lesson you already have.
- Files and screenshots that a session itself cited, only if they exist on disk. Paths that look like secrets (`.ssh`, `.env`, keys, tokens, credentials, `settings.json`) are skipped.

## What it sends, and to whom
The excerpt, the failures and the cited images go only to **your own `claude -p`** (the same CLI, account and provider your sessions already use), in calls with no tools, hooks off and no saved session. No other host is contacted.

## What it stores
Everything is in one folder, `~/.claude/proven-lessons/`:
- `proposals/`: the proposals and the failure excerpts they came from (this is the folder with the most personal text).
- `ledger`, `state/` and the usage index: which rules you saved and when, and how often they were used.
- `good_cases.json`: up to 200 short texts (600 characters each) of "good cases" from your sessions, used to test new rules against a case from another session. Local only; delete the file to clear it.
- `logs/`: timestamps, session ids, error messages and token counts. No transcript text is written on purpose; error messages are cut to a few hundred characters.
- the effectiveness report.

Your skills, `CLAUDE.md` files and memory are written only after you tick a proposal in the chat.

## How long, and how to delete
Nothing is deleted automatically. To remove everything: uninstall the plugin and delete `~/.claude/proven-lessons/` (or the folder in `PROVEN_LESSONS_HOME`). To remove only the personal text, delete `~/.claude/proven-lessons/proposals/`.

## Contact
Open an issue on this repository, or use GitHub's private vulnerability reporting (see [SECURITY.md](SECURITY.md)).
