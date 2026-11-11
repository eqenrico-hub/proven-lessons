# Real numbers (the author's own machine)

The data is the author's local data folder from the pre-release build (the same pipeline; the folder was called `skill_harvest`). It was read on 2026-11-11 at 03:58 (snapshot) by scripts that only count JSON fields. No rule text, failure text, quotes, file names or project names were copied. The folder changed while it was read because the runner was still working, so later reads give somewhat different counts.

**Real chats vs app calls.** Every harvested session was classified with the plugin's own `is_app_call()` (`scripts/common.py`): the transcript's `entrypoint` field, `cli` for an interactive chat and `sdk-cli` for a `claude -p` call. Of the 194 sessions harvested, **3 were real chats** and **191 were automated `claude -p` calls** made by the author's own apps. The pre-release build had no such check (section "The app-call bug" below). Everything in the first sections counts the real chats only.

**One caveat comes before any number:** this is a few hours of data from 3 chats. One chat was very long and was harvested 22 times as it grew; the other two were harvested once each. The first run started 2026-11-10 22:39, the last one in the snapshot at 2026-11-11 03:14. These numbers show what the harvest and the proof step do. They say nothing yet about whether saved rules prevent failures over weeks.

## Runs (real chats)

| Number | Value | How it was computed |
|---|---:|---|
| Interactive chats harvested | 3 | distinct `session_id` whose transcript has `entrypoint == "cli"` |
| Harvest runs on them | 24 | one `proposals/<session>/<time>.json` file per run. A long chat is harvested again at each compaction |
| ...with the proof step | 17 | files that have a `proof_run` field. The first 7 runs came from a build before the proof step existed |
| Runs that produced at least one proposal | 24 of 24 | `proposals` list not empty |
| "Already covered" notes | 236 | total length of the `covered` lists: a candidate lesson the harvest matched to an existing skill or rule instead of proposing it again |

## Proposals and verdicts (real chats)

| Number | Value | How it was computed |
|---|---:|---|
| Proposals made | 103 | all items in all `proposals` lists (60 extend an existing skill, 36 memory rules, 7 new skills) |
| ...from runs with the proof step | 66 | |
| Born from a failure | **60 of 66** | proof-step proposals with a `case` (the failure it came from). The other 6 are preferences or methods that worked: nothing to test (`n/a`) |
| ...that also had a good case to test against | 29 of 60 | `proof.negative_tested == true`. For the other 31, the chat had no "this was fine" case, so the overfire check couldn't run |
| First verdict: ✓ catches its failure | 49 of 60 (82%) | `proof.first_pass.status` when the rule was rewritten, else `proof.status` |
| First verdict: ✗ misses its failure | 6 of 60 | same |
| First verdict: ⚠ also flags the good case | 5 of 60 | same |
| Automatic rewrites | 6 | `proof.rewritten == true`. 5 of the 11 failing rules got no rewrite because the checker gave none |
| ...rewrite then passed | **4 of 6** | 3 overfiring rules and 1 missing rule became ✓ |
| ...rewrite still failed | 2 of 6 | `proof.rewrite_also_failed`. These keep their original text and the failing label |
| Final verdict: ✓ / ✗ / ⚠ | 53 / 5 / 2 of 60 (88% ✓) | `proof.status` |
| Proposals containing code, a regex or a test | 22 | `code_check == true`. Never run by the harvest |
| Images attached to the checker | 6 | total `images` in the calls. Most failures in these chats were text |

## What the author decided (real chats)

| Number | Value | How it was computed |
|---|---:|---|
| Proposals offered in a question he answered | 102 (23 runs) | runs with `status == "decided"` |
| Saved | 96 | total length of the `saved` lists |
| Rejected | 6 | total length of the `rejected` lists |
| Still waiting for an answer | 1 | `status == "ready"` |
| Saved, by verdict | 50 ✓, 4 ✗, 2 ⚠, 4 n/a, 36 from before the proof step | each saved id joined with its proposal |

He saved 6 of the rules the checker had failed. The label informs the pick; it doesn't decide it.

## Cost per run (real chats)

`usd` is the `total_cost_usd` that `claude -p` reports for each call. It's the CLI's own API-equivalent estimate. On a subscription, the calls count against usage limits instead of money.

| Number | Value | How it was computed |
|---|---:|---|
| Runs with a cost record | 17 | `cost.calls` not empty (the 7 pre-proof runs didn't record cost) |
| Median per run | **$0.61** (range $0.50 to $1.50) | median of `cost.usd`. Every one of these runs proposed something |
| Total | $11.99 | sum of `cost.usd` |
| Calls per run | 12 runs with 2 calls, 5 with 3 | `len(cost.calls)` |
| Harvest call | median 52.8k input tokens (41.4k to 84.1k), 7.0k output, $0.57 | `cost.calls[].what == "harvest"` |
| Verify call | median 6.4k input (3.7k to 18.0k), 2.0k output, $0.08 | `what == "verify"` |
| Re-verify call | median 4.3k input, 0.9k output, $0.04 (5 calls) | `what == "reverify"` |

## Recurrences: too early to say

| Number | Value | How it was computed |
|---|---:|---|
| Ledger age at the snapshot | 4.4 hours | first to last `ledger.runs[].at` |
| Recurrences logged in real chats | 10, on 7 saved rules | `entries[].recurrences` whose `session` is a real chat |
| ...from distinct chats | 1 | distinct `recurrences[].session`. It's the long chat, still active during the snapshot |
| Recurrences logged in app-call sessions | 39 | same, `session` is an app call. These are false: an app's prompt matched a failure class. The app-call check removes them going forward |

All real recurrences come from one chat that was still open, the same chat in which the plugin was being built and those failures were being discussed. They don't show that a rule failed in later work. No claim about prevention can be made from this data. The honest line is: "the ledger exists and works; ask me in two months."

## The app-call bug (found during this launch prep, fixed before release)

`SessionEnd` also fires for headless `claude -p` and Agent SDK sessions. The pre-release build treated each one as a chat. Several of the author's own apps call `claude -p` all the time, and each call became a harvest run.

| Number | Value | How it was computed |
|---|---:|---|
| App-call sessions harvested | 191 | sessions with `entrypoint == "sdk-cli"` |
| Runs on them | 191, between 02:09 and 03:51 | their proposals files |
| API-equivalent cost of those runs | $60.73 | sum of their `cost.usd` |
| Proposals made from app prompts | 57 (56 runs); 7 of them saved | same fields as above |
| Transcripts on disk that are app calls | 997 of 1,042 | `is_app_call()` over every transcript in `~/.claude/projects/` |

The released plugin checks this in three places. The hook doesn't queue such a session, the runner skips it with no model call, and the decision question is never injected into an app's prompt. The check reads the `entrypoint` field (`sdk-cli`, `sdk-ts`, `sdk-py`) or the `CLAUDE_CODE_ENTRYPOINT` variable in the hook's environment. When neither exists, a content test applies: at most 2 user turns, no tools, every user turn at least 1,500 characters with an output-format order, and every reply JSON. The plugin's own `claude -p` calls can't be harvested either: hooks are disabled, no transcript is kept, our child marker is set, and the entrypoint is left to `claude -p` to mark as `sdk-cli`.

## Numbers safe to quote in posts

- 3 real chats so far (one long chat harvested 22 times): 103 proposals, 60 of them born from a concrete failure.
- On the first check, 49 of 60 rules caught their own failure, 6 missed it and 5 also flagged the good case.
- The automatic rewrite fixed 4 of 6, so 53 of 60 passed in the end.
- 96 saved, 6 rejected.
- About $0.61 median per run (API-equivalent estimate), always 2 or 3 calls.
- The bug story: before the app-call check, 191 runs and about $61 (API-equivalent) went on the author's own apps' `claude -p` calls in under two hours.
- Recurrence tracking: no data worth quoting yet (hours old).
