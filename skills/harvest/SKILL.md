---
name: harvest
description: Status and controls of the proven-lessons background harvest - show status, harvest this session now, answer pending proposals, retry a failed run, print the effectiveness report. Claude Code plugin only: do not use in other agents.
argument-hint: "[status|run|decide|retry|report|config]"
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/cli.py" *), Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/cli.py" *)
---

# proven-lessons: harvest

Run the plugin's command line with the subcommand the user gave (default `status`), for this session:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/cli.py" $ARGUMENTS --session ${CLAUDE_SESSION_ID}
```

(If `python3` is not found, use `python`. If no argument was given, the subcommand is `status`.)

Then, by subcommand:

- **status**: summarise the output in a few lines: is a harvest running or queued, how many proposal files wait for a decision, ledger size, token cost so far. Offer `decide` if something is waiting.
- **run**: tell the user the harvest of this session is running in the background (a minute or two, one harvest call plus one verify call on their own Claude account) and that the decision question will appear at their next message, or with `/proven-lessons:harvest decide`.
- **decide**: the output contains the pending proposals and the exact instructions. Follow them: ask the user with AskUserQuestion which proposals to save, save only the picked ones, test any code check on its real files before saving, then run the `mark.py` command it gives. If it says "nothing waiting for a decision", say so.
- **retry**: confirm that the failed harvest was restarted.
- **report**: show the effectiveness table as it is, then point out (one line each) the rules marked "needs strengthening" and the skills marked "retire candidate". Change nothing.
- **config**: show where the data, the config file and the report live, and the effective settings. To change a setting, the user edits the config file shown there (a JSON object with any of the listed keys).

Never save, retire or edit a skill or memory rule unless the user picked it in this conversation.
