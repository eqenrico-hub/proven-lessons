---
name: session-harvest
description: Harvest reusable skills, skill extensions and standing rules from a long work session. Re-read the conversation, list every method the user asked for or corrected, every workflow that worked and every failure that cost time, compare against the existing skills and memory, then PROPOSE new skills, extensions or memory rules and save only the ones the user picks. Use when the user asks "is there anything here that should become a skill?", at the end of a long session that taught new methods, or after a run of corrections on the same theme. The full Proven Lessons plugin (github.com/eqenrico-hub/proven-lessons) runs this method automatically in the background.
license: MIT
compatibility: Any agent that can read its own conversation history. The Claude Code plugin adds automatic background harvesting.
metadata:
  author: Enrico Quaglia
  repository: https://github.com/eqenrico-hub/proven-lessons
---

# Session harvest

## 1. Collect (local only)
- **Source:** the current conversation, or the transcript your agent keeps on disk (Claude Code: JSONL under `~/.claude/projects/<project>/`; other agents keep sessions elsewhere: look in the agent's own data folder, or export the session to a file). Read it locally (jq or Python).
- **Never** send a transcript to a third-party service. It can contain secrets and private data.
- Extract four lists:
  1. **The user's corrections and standards**, quoted verbatim ("don't simplify anything", "the clicked row must not move").
  2. **Workflows that worked**: a sequence of steps, a tool written, a check that caught real defects.
  3. **Failures that cost time**: what was assumed, what broke, and the rule that would have prevented it. Include failed tool calls, subagent shortfalls and defects a reviewer had to catch.
  4. **Facts that only matter to this project.** These go to project notes or memory, **not** into skills.

## 2. Compare with what exists
- List the skills (`~/.claude/skills/*/SKILL.md`, the project's `.claude/skills/`), the CLAUDE.md files and the auto-memory index.
- For each candidate decide:
  - **covered**: say by which skill or rule;
  - **extend**: add a marked section "ADDED <date>" to the existing skill;
  - **new skill**: only for a method that recurs across projects, with clear "when to use" triggers;
  - **memory or standing rule**: a preference or rule, not a procedure.

## 3. Prevention, not just a lesson
- For every costly or repeated failure, write the **prevention**: the concrete, preferably measurable check that would have caught it earlier, placed in the skill where that check belongs.
- Give each such rule a **case**: the failure as it was reported (verbatim), the files that show it, and a **negative case** from the same session where the same thing was right. A rule that cannot be tested against its own failure is a guess.
- Give it a **signature**: one general sentence naming the class of failure it prevents (no project names), plus 3-5 keywords. This is how a recurrence is recognised later.
- Code checks (scripts, regex, tests) are proposed as text. They are run only after the user picks them, on the real files of the case.

## 4. Write (only what the user picks)
- **New skill:** `~/.claude/skills/<kebab-name>/SKILL.md`. Frontmatter has `name` and a `description` that says concretely WHEN to use it. Body: steps, pass/fail criteria, pitfalls learned (each with its cause), and a reference implementation path if there is one.
- **Extension:** append the section, marked "ADDED <date>", to the existing SKILL.md.
- **Memory rule:** save it where this user keeps standing rules, with **Why** (the incident) and **How to apply**.
- **Cite sources** for any number or threshold that comes from research. No unsourced thresholds.

## 5. Report
- In the user's language: new skills, extended skills, memory rules, and what was deliberately not turned into a skill and why. Give the paths.

## Pitfalls
- **Skill sprawl.** Prefer extending an existing skill over creating a near-duplicate.
- **Project facts in a skill.** Names, numbers and paths specific to one project belong in that project's notes.
- **A rule without its why.** Write down the incident that produced it, so future judgment can handle edge cases.
- **A rule that "sounds right".** If it does not flag its own failure, or also flags the case that was fine, rewrite it before saving.
- **Saving without asking.** Every new skill, extension and memory rule is the user's decision.
