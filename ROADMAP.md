# Roadmap

Ideas, not promises. Open an issue if you want one of them sooner.

## Contradiction check between rules

Today each new rule is tested alone, on the failure it came from and on a good case. Two rules that are fine alone can still clash on one specific prompt (for example "keep diffs small" and "update tests and docs when behaviour changes", on "rename `userId` to `accountId`"). Nothing checks that yet.

Sketch:
- Group the rules that touch the same surface (diff scope, tests and docs, dependencies, git actions), so the check doesn't compare every pair.
- For each pair in a group, ask for a concrete prompt where following rule A forces a violation of rule B. A prompt that triggers the clash is more useful than a vague "these may conflict".
- Show the pair and its prompt next to the proposal, so you can decide which rule wins or how to merge them.

## Known limits of the blind check

- A verdict is one model's reading of one or two cases. "The rule applies here" is not the same as "the rule would have prevented it": a failure can come from a tool error or a long context, not from a missing instruction.
- Whether saved rules stop repeats is measured only by the ledger, and the ledger needs weeks of data.
