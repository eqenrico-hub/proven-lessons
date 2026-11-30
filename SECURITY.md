# Security

Proven Lessons runs on your machine and reads your Claude Code session transcripts. What it does with them:

- It never sends anything anywhere except to the `claude` CLI you already use, in locked-down background calls (`--tools ""`, hooks disabled, `--safe-mode`, `--no-session-persistence`).
- It writes only inside its own data folder (`~/.claude/proven-lessons/`, or `PROVEN_LESSONS_HOME`) and, after you tick a proposal, the skill or memory file you chose.
- It never runs code that a proposal contains.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private vulnerability reporting: **Security tab > Report a vulnerability** on this repository. You will get a first answer within a few days. This is a one-person project, so a fix may take longer, but you will be told what is happening.
