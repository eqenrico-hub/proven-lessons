# Real numbers (the author's own machine)

The data is the author's own local data folder from the pre-release version (the same pipeline; the folder was called `skill_harvest`). It was read on 2026-11-11 at 02:46 (snapshot) with a script that only counts JSON fields. No rule text, failure text, quotes, file names or project names were copied. The folder kept changing while it was read because a run was in progress, so later reads give slightly higher counts.

**One caveat comes before any number:** all of this comes from **one evening**. The first run started 2026-11-10 22:39 and the last one in the snapshot ended 2026-11-11 02:46. The queue was filled with 77 existing chats and processed one after another. So these numbers measure what the harvest and the proof step do. They don't say whether saved rules prevent failures over weeks. That part of the system (the ledger) is 3.3 hours old.

## Runs

| Number | Value | How it was computed |
|---|---:|---|
| Harvest runs | 94 | one `proposals/<session>/<time>.json` file per run |
| Chats harvested | 77 | distinct `session_id` in those files |
| Runs with the proof step | 87 | files that have a `proof_run` field. The first 7 runs came from a build before the proof step existed |
| Runs that produced at least one proposal | 22 (15 with the proof step) | `proposals` list not empty |
| Runs that produced nothing new | 72 | `status == "empty"`. The chat was too short, or everything it taught was already in an existing skill or rule |
| "Already covered" notes | 287 | total length of the `covered` lists: a candidate lesson the harvest matched to an existing skill or rule instead of proposing it again |

## Proposals and verdicts

| Number | Value | How it was computed |
|---|---:|---|
| Proposals made | 94 | all items in all `proposals` lists (52 extend an existing skill, 35 memory rules, 7 new skills) |
| ...from runs with the proof step | 57 | |
| Born from a failure | **51 of 57** | proof-step proposals with a `case` (the failure it came from). The other 6 are preferences or methods that worked: nothing to test (`n/a`). For the 37 earlier proposals this isn't recorded |
| ...that also had a good case to test against | 24 of 51 | `proof.negative_tested == true`. For the other 27 there was no "this was fine" case in the same chat, so the overfire check couldn't run |
| First verdict: ✓ catches its failure | 42 of 51 (82%) | `proof.first_pass.status` when the rule was rewritten, else `proof.status` |
| First verdict: ✗ misses its failure | 5 of 51 | same |
| First verdict: ⚠ also flags the good case | 4 of 51 | same |
| Automatic rewrites | 6 | `proof.rewritten == true`. 3 of the 9 failing rules got no rewrite because the checker gave none |
| ...rewrite then passed | **4 of 6** | 3 overfiring rules and 1 missing rule became ✓ |
| ...rewrite still failed | 2 of 6 | `proof.rewrite_also_failed`. These keep their original text and the failing label |
| Final verdict: ✓ / ✗ / ⚠ | 46 / 4 / 1 of 51 (90% ✓) | `proof.status` |
| Proposals containing code, a regex or a test | 15 | `code_check == true`. Never run by the harvest |
| Images attached to the checker | 4 | total `images` in the calls. Most failures in these chats were text |

## What the author decided

| Number | Value | How it was computed |
|---|---:|---|
| Proposals offered in a question he answered | 66 (14 runs) | runs with `status == "decided"` |
| Saved | 66 | total length of the `saved` lists |
| Rejected | 0 | total length of the `rejected` lists |
| Still waiting for an answer | 28 (8 runs) | `status == "ready"` |
| Saved, by verdict | 24 ✓, 3 ✗, 1 ⚠, 2 n/a, 36 from before the proof step | each saved id joined with its proposal |
| Ledger entries | 65 | `ledger.json` `entries`. One saved item was merged into an existing entry ("strengthen") |

He saved every proposal in the questions he answered, including 4 that the checker had failed. So these numbers don't show the question filtering anything yet. They show what the checker labelled.

## Recurrences: too early to say

| Number | Value | How it was computed |
|---|---:|---|
| Ledger age at the snapshot | 3.3 hours | first to last `ledger.runs[].at` |
| Recurrences logged | 7, on 4 saved rules | total length of `entries[].recurrences` |
| ...from distinct chats | 1 | distinct `recurrences[].session`. That chat was still active and being written during the snapshot |
| Rules strengthened after a recurrence | 1 | `entries[].strengthened` |

All 7 recurrences come from one chat that was still open. That chat discussed the same failures the rules were written for, so these recurrences don't show that a rule failed in later work. No claim about prevention can be made from this data. The honest line is: "the ledger exists and works; ask me in two months."

## Cost per run

`usd` is the `total_cost_usd` that `claude -p` reports for each call. It's the CLI's own API-equivalent estimate. On a subscription, the calls count against usage limits instead of money.

| Number | Value | How it was computed |
|---|---:|---|
| Runs with a cost record | 87 | `cost.calls` not empty |
| Total, all runs | $29.40 | sum of `cost.usd` |
| Median per run, all runs | $0.28 | median of `cost.usd` |
| Median per run with proposals | $0.56 (range $0.35 to $1.50) | runs with at least one proposal: harvest + verify (+ re-verify) |
| Median per run with nothing new | $0.28 | one harvest call that found nothing to propose |
| Calls per run | 72 runs with 1 call, 10 with 2, 5 with 3 | `len(cost.calls)` |
| Harvest call | median 35.5k input tokens (29.5k to 84.1k), median $0.28. With proposals: 46.5k in, 5.9k out, $0.49 | `cost.calls[].what == "harvest"` |
| Verify call | median 5.9k input, 2.0k output, $0.07 (15 calls) | `what == "verify"` |
| Re-verify call | median 3.9k input, 0.8k output, $0.04 (5 calls) | `what == "reverify"` |

## Numbers safe to quote in posts

- 77 chats harvested, 94 proposals, 51 of them born from a concrete failure.
- On the first check, 42 of 51 rules caught their own failure, 5 missed it and 4 also flagged the good case.
- The automatic rewrite fixed 4 of 6, so 46 of 51 passed in the end.
- Most runs (72 of 87) proposed nothing new: 287 times, the lesson was already covered.
- $0.28 median per run, $0.56 when it does propose something (API-equivalent estimate).
- Recurrence tracking: no data worth quoting yet (3 hours old).
