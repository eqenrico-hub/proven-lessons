# Proven Lessons (skill only)

**Rules in your CLAUDE.md that nobody tested are just hopes.** This is the skill-only edition of [Proven Lessons](https://github.com/eqenrico-hub/proven-lessons): one skill, `session-harvest`, that you run by hand.

## What it does
Re-reads the conversation you are in, lists every method you asked for or corrected and every failure that cost time, compares them with the skills and memory you already have, and **proposes** new skills, extensions or memory rules. It saves only what you pick.

## Try it in three prompts
1. `/proven-lessons-lite:session-harvest` : run the method on this conversation.
2. "Is there anything in this chat that should become a skill?" : the skill also triggers on questions like this one.
3. "Check each proposal against the failure it came from before I choose." : asks for the blind check on each rule.

## What it reads, writes and sends
- Reads the current conversation (or the transcript your agent keeps on disk) and your existing skills and memory files, locally.
- Writes only the skill or memory files you choose to save, in the chat.
- Sends nothing anywhere. It has no scripts, no hooks and no network access of its own. See [PRIVACY.md](https://github.com/eqenrico-hub/proven-lessons/blob/main/PRIVACY.md).

## Install

```
/plugin marketplace add eqenrico-hub/proven-lessons
/plugin install proven-lessons-lite@proven-lessons
```

Or in any agent that loads `SKILL.md` skills: `npx skills add eqenrico-hub/proven-lessons --skill session-harvest`.

## Need the automation?
The full plugin adds background harvesting before each compaction, a locked-down blind proof run, a ledger that tracks whether a saved rule stops the mistake from coming back, and an effectiveness report. Install it from the same marketplace instead of this one:

```
/plugin install proven-lessons@proven-lessons
```

## Support
[Issues and discussions](https://github.com/eqenrico-hub/proven-lessons/issues). MIT license.
