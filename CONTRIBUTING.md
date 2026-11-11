# Contributing

Thanks for looking. This is a small project kept by one person, so short, focused changes are easiest to review.

## Before you open a pull request

- Open an issue first for anything bigger than a bug fix, so we can agree on the approach.
- Run the tests: `python3 -m unittest discover -s tests -v`. They run offline in a throwaway `HOME` and never touch your real `~/.claude`.
- If you have the `claude` CLI, also run `claude plugin validate .`.
- Keep the standard library only. No new dependencies.

## Rules the code keeps

- Nothing is saved without the user's pick. The background run only writes inside the plugin's data folder.
- No generated code is executed by the harvest. Scripts, regexes and tests in a proposal stay text until the user picks them.
- The background `claude -p` calls stay locked down (`--tools ""`, hooks disabled, `--safe-mode`, `--no-session-persistence`).
- New user-facing text goes into `i18n/en.json`, not into the code.

## Reporting a bad verdict

The most useful issue is a rule that got the wrong verdict (✓ when it should miss, or the reverse). Include the rule text and a description of the failure case. Remove anything private first: the proposals file under `~/.claude/proven-lessons/proposals/` holds the full cases.
