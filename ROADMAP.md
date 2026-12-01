# Roadmap

Ideas, not promises. Open an issue if you want one of them sooner.

## Contradiction check between rules

Today each new rule is tested alone, on the failure it came from and on a good case. Two rules that are fine alone can still clash on one specific prompt (for example "keep diffs small" and "update tests and docs when behaviour changes", on "rename `userId` to `accountId`"). Nothing checks that yet.

Sketch:
- Group the rules that touch the same surface (diff scope, tests and docs, dependencies, git actions), so the check doesn't compare every pair.
- For each pair in a group, ask for a concrete prompt where following rule A forces a violation of rule B. A prompt that triggers the clash is more useful than a vague "these may conflict".
- Show the pair and its prompt next to the proposal, so you can decide which rule wins or how to merge them.

## Check community skills and rules against your own failures

Catalogs such as skills.sh, SkillsMP and the plugin marketplaces rank skills by popularity (installs, stars), not by whether they work for you. The same blind check could answer a different question: would this skill or rule, taken from somewhere else, have caught the mistakes recorded in *your* chats?

Sketch:
- Import a rule or skill from any source (a file or a URL).
- Run the existing blind check on the failures already in your ledger, and show which ones it would have caught and which good cases it would have flagged.
- Keep the usual usage counts, so you also see if you ever use it.

Not planned: a new shared catalog of rules and skills. Those already exist and do it better than a side project would.

## Known limits of the blind check

- The cross-session control is only as good as the pool: with few sessions there is no foreign good case, and the label says so. The echo check is a token heuristic, so it misses a paraphrase and can flag a rule that legitimately names a file.
- Whether a rule is mechanical is the harvest model's call (plus a check that the draft carries code). A wrong tag sends a judgment rule to the hook path; Claude still tests it in the chat before saving.
- Not done yet: rules that came from a failure that happened exactly once should expire or need a second occurrence (the ledger already counts recurrences, so the data is there).
- A verdict is one model's reading of one or two cases. "The rule applies here" is not the same as "the rule would have prevented it": a failure can come from a tool error or a long context, not from a missing instruction.
- Whether saved rules stop repeats is measured only by the ledger, and the ledger needs weeks of data.
