# Naming research: proven-lessons

Checked on 2026-11-11 with the GitHub REST API through `gh` (read-only: `search/repositories`, `search/code`, `repos/...`), the npm registry (`npm view`), PyPI (`pypi.org/pypi/<name>/json`), the official plugin directory manifest (`anthropics/claude-plugins-official/.claude-plugin/marketplace.json`, 317 plugins) and `claude plugin validate` (Claude Code 2.1.322). Star counts are from that day.

## 1. The repos

62 repos: the most-starred repos created since about May 2025 (a few from Feb-Apr 2025 are kept because they define the Claude Code namespace), from the searches `claude code`, `topic:claude-code`, `claude skills`, `claude memory`, `agent memory`, `mcp server`, `coding agent`, `stars:>15000`, plus the niche searches `claude lessons`, `claude reflect`, `self-improving claude`, `claude learn mistakes`, `claude corrections`, `claude code hooks`, `claude code plugin`. Pattern legend: **coined** = one invented or borrowed word; **descriptive** = plain words joined by hyphens; **claude- / cc- prefix**; **brand+generic** = a person or company name plus a generic word.

### GitHub-trending dev/AI tools (general)

| # | Repo | Stars | Created | Name length | Pattern |
|---|---|---:|---|---:|---|
| 1 | `openclaw/openclaw` | 394,303 | 2025-11-24 | 8 | coined |
| 2 | `mattpocock/skills` | 320,967 | 2026-02-03 | 6 | brand+generic |
| 3 | `obra/superpowers` | 315,774 | 2025-10-09 | 11 | coined |
| 4 | `NousResearch/hermes-agent` | 262,465 | 2025-07-22 | 12 | coined+generic |
| 5 | `anthropics/skills` | 192,362 | 2025-09-22 | 6 | brand+generic |
| 6 | `DietrichGebert/ponytail` | 188,419 | 2026-06-12 | 8 | coined |
| 7 | `github/spec-kit` | 149,208 | 2025-08-21 | 8 | descriptive |
| 8 | `Graphify-Labs/graphify` | 145,664 | 2026-04-03 | 8 | coined (-ify) |
| 9 | `garrytan/gstack` | 141,107 | 2026-03-11 | 6 | brand+generic |
| 10 | `stablyai/orca` | 121,486 | 2026-03-17 | 4 | coined |
| 11 | `addyosmani/agent-skills` | 115,193 | 2026-02-15 | 12 | descriptive |
| 12 | `Leonxlnx/taste-skill` | 113,018 | 2026-02-19 | 11 | descriptive |
| 13 | `pbakaus/impeccable` | 107,624 | 2025-11-16 | 10 | coined |
| 14 | `karpathy/autoresearch` | 99,755 | 2026-03-06 | 12 | descriptive compound |
| 15 | `tt-a1i/archify` | 95,390 | 2026-04-15 | 7 | coined (-ify) |
| 16 | `Egonex-AI/Understand-Anything` | 91,896 | 2026-03-15 | 19 | descriptive verb phrase |
| 17 | `rtk-ai/rtk` | 86,127 | 2026-01-22 | 3 | acronym |
| 18 | `heygen-com/hyperframes` | 82,333 | 2026-03-10 | 11 | coined |
| 19 | `headroomlabs-ai/headroom` | 79,321 | 2026-01-07 | 8 | coined |
| 20 | `blader/humanizer` | 67,581 | 2026-01-18 | 9 | coined (-er) |
| 21 | `mvanhorn/last30days-skill` | 67,243 | 2026-01-23 | 16 | descriptive |
| 22 | `Nutlope/hallmark` | 52,638 | 2026-04-27 | 8 | coined |

### Claude Code plugins, skills, hooks, tools

| # | Repo | Stars | Created | Name length | Pattern |
|---|---|---:|---|---:|---|
| 1 | `affaan-m/ECC` | 300,830 | 2026-01-18 | 3 | acronym |
| 2 | `multica-ai/andrej-karpathy-skills` | 231,884 | 2026-01-27 | 22 | brand+generic |
| 3 | `farion1231/cc-switch` | 153,361 | 2025-08-04 | 9 | cc- prefix |
| 4 | `JuliusBrussee/caveman` | 118,903 | 2026-04-04 | 7 | coined |
| 5 | `shareAI-lab/learn-claude-code` | 80,220 | 2025-06-29 | 17 | verb + claude-code |
| 6 | `shanraisshan/claude-code-best-practice` | 68,949 | 2025-10-31 | 25 | claude- prefix |
| 7 | `gsd-build/get-shit-done` | 64,160 | 2025-12-14 | 13 | verb phrase |
| 8 | `hesreallyhim/awesome-claude-code` | 57,721 | 2025-04-19 | 19 | awesome- list |
| 9 | `anthropics/claude-plugins-official` | 46,783 | 2025-11-20 | 23 | claude- prefix |
| 10 | `wshobson/agents` | 42,403 | 2025-07-24 | 6 | generic word |
| 11 | `Yeachan-Heo/oh-my-claudecode` | 40,749 | 2026-01-09 | 16 | pun (oh-my-zsh) |
| 12 | `musistudio/claude-code-router` | 38,089 | 2025-02-25 | 18 | claude- prefix |
| 13 | `mksglu/context-mode` | 33,820 | 2026-02-23 | 12 | descriptive |
| 14 | `davila7/claude-code-templates` | 33,281 | 2025-07-04 | 21 | claude- prefix |
| 15 | `jarrodwatts/claude-hud` | 29,159 | 2026-01-02 | 10 | claude- prefix |
| 16 | `OthmanAdi/planning-with-files` | 27,991 | 2026-01-03 | 19 | descriptive |
| 17 | `EveryInc/compound-engineering-plugin` | 26,019 | 2025-10-09 | 27 | descriptive |
| 18 | `SuperClaude-Org/SuperClaude_Framework` | 23,932 | 2025-06-22 | 21 | pun/compound |
| 19 | `ccusage/ccusage` | 19,402 | 2025-05-29 | 7 | cc- prefix |
| 20 | `diet103/claude-code-infrastructure-showcase` | 10,053 | 2025-10-30 | 35 | claude- prefix |
| 21 | `disler/claude-code-hooks-mastery` | 3,973 | 2025-07-05 | 25 | claude- prefix |

### Memory, lessons, self-improvement (closest niche)

| # | Repo | Stars | Created | Name length | Pattern |
|---|---|---:|---|---:|---|
| 1 | `thedotmack/claude-mem` | 115,844 | 2025-08-31 | 10 | claude- prefix |
| 2 | `vectorize-io/hindsight` | 60,308 | 2025-10-30 | 9 | coined (metaphor) |
| 3 | `DeusData/codebase-memory-mcp` | 48,458 | 2026-02-24 | 19 | descriptive |
| 4 | `rohitg00/agentmemory` | 30,273 | 2026-02-25 | 11 | descriptive compound |
| 5 | `gastownhall/beads` | 28,664 | 2025-10-12 | 5 | coined |
| 6 | `trailhq/Trail-Code` | 11,187 | 2026-07-03 | 10 | brand+generic |
| 7 | `Gentleman-Programming/engram` | 7,898 | 2026-02-16 | 6 | coined (metaphor) |
| 8 | `alchaincyf/darwin-skill` | 6,876 | 2026-04-13 | 12 | metaphor+generic |
| 9 | `rebelytics/one-skill-to-rule-them-all` | 3,843 | 2026-02-15 | 26 | pun (LOTR) |
| 10 | `rohitg00/pro-workflow` | 2,949 | 2026-02-01 | 12 | descriptive |
| 11 | `BayramAnnakov/claude-reflect` | 1,937 | 2026-01-03 | 14 | claude- prefix + verb |
| 12 | `coleam00/claude-memory-compiler` | 1,321 | 2026-04-06 | 22 | claude- prefix |
| 13 | `Kulaxyz/self-learning-skills` | 971 | 2026-06-28 | 20 | descriptive |
| 14 | `ReflexioAI/claude-smart` | 793 | 2026-04-21 | 12 | claude- prefix |
| 15 | `rlancemartin/claude-diary` | 385 | 2025-11-12 | 12 | claude- prefix |
| 16 | `haddock-development/claude-reflect-system` | 384 | 2026-01-05 | 21 | claude- prefix + verb |
| 17 | `ramakay/claude-self-reflect` | 230 | 2025-07-25 | 19 | claude- prefix + verb |
| 18 | `globalmpc/nomore` | 104 | 2026-10-24 | 6 | coined (pun) |
| 19 | `ankitkr3/compounded` | 5 | 2026-05-11 | 10 | coined (verb) |


## 2. What the names show

**Length.** Median name length: 8 characters for the general trending tools, 18 for Claude Code tooling, 12 for the memory/lessons niche.

**Coined single words win at the very top, but the owner wins first.** 12 of the 22 general trending repos are one coined or borrowed word (`superpowers`, `ponytail`, `caveman`, `hallmark`, `impeccable`, `headroom`, `orca`). But the biggest numbers belong to repos with a famous owner or brand (`mattpocock/skills`, `anthropics/skills`, `garrytan/gstack`, `andrej-karpathy-skills`). With a generic name like `skills`, the audience did the work. A solo developer without an audience can't rely on that, so the name has to be found by search or remembered from one post.

**The `claude-` prefix is common in the niche but not where the stars are.** 7 of the 19 memory/lessons repos start with `claude-`. Apart from `claude-mem` (115k, the first big one, Aug 2025), all of them are under 2k stars (`claude-reflect` 1.9k, `claude-memory-compiler` 1.3k, `claude-smart` 793, `claude-diary` 385, `claude-reflect-system` 384, `claude-self-reflect` 230). Three of them collide with each other (`claude-reflect`, `claude-reflect-system`, `claude-self-reflect`). The top of the niche uses one metaphor word instead: `hindsight` 60k, `beads` 28.7k, `engram` 7.9k, `darwin-skill` 6.9k.

**Verbs and puns.** Verb names work when the verb is the promise (`get-shit-done`, `Understand-Anything`, `humanizer`). Puns work when they're instantly readable (`oh-my-claudecode`, `one-skill-to-rule-them-all`, `caveman`). A pun that needs explaining doesn't.

**The `claude-` prefix can't be a plugin name.** `claude plugin validate` on a copy renamed to `claude-skill-harvest` fails with: *Plugin name "claude-skill-harvest" is reserved ... cannot start with "claude-", "anthropic-", "anthropics-", or "cc-plugin-"*. The same rule applies to the marketplace name. A repo can still be called `claude-x`, but then the repo, the marketplace and the plugin have different names, and the install line gets harder to remember.

**What ranks in GitHub search (default "best match" sort):**
- `claude code memory`: `powercontext`, `my-claude-code-setup`, `claude-code-memory-setup`, `ECC`, `claude-memory-compiler`, `claude-reflect`, `agentmemory`. Name matches rank first, then descriptions.
- `claude code lessons`: `Claude-Code-Quest` (a course), `claude-memory-compiler` (from its description). The word "lessons" is mostly owned by tutorials. No tool owns it.
- `claude code skills`: `andrej-karpathy-skills`, `claude-code-templates`, `claude-plugins-official`, `claude-skills`, `awesome-claude-code`. This search is crowded and dominated by big collections.
- `claude code learn from mistakes` and `claude code self improving`: small repos (`claude-reflect-system`, `self-learning-skills`, `letta-code`). This gap is winnable, and the description plus topics can target it.

**Closest competitors found** (beyond the three already in the README):

| Repo | Stars | Created | What it does (from its README) | Overlap |
|---|---:|---|---|---|
| `BayramAnnakov/claude-reflect` | 1,937 | 2026-01-03 | captures corrections, confidence + decay, `/reflect` review, syncs CLAUDE.md/AGENTS.md | capture + review |
| `coleam00/claude-memory-compiler` | 1,321 | 2026-04-06 | hooks compile sessions into knowledge articles | session mining |
| `rlancemartin/claude-diary` | 385 | 2025-11-12 | diary entries, `/reflect` updates CLAUDE.md | session mining |
| `rebelytics/one-skill-to-rule-them-all` (task-observer) | 3,843 | 2026-02-15 | meta-skill that logs corrections into skill updates "each with its evidence and reason"; nothing changes until you approve | closest on skill proposals + approval |
| `alchaincyf/darwin-skill` | 6,876 | 2026-04-13 | optimises existing skills on a 9-dimension rubric with independent judges and test prompts, keep or revert | closest on *testing* (but of skill quality, not of a rule against its own failure) |
| `ankitkr3/compounded` | 5 | 2026-05-11 | approved lessons climb a trust ladder; one correction sends a rule a step back | closest on per-rule recurrence |
| `globalmpc/nomore` | 104 | 2026-10-24 | no-LLM CLI: instructions you repeat become CLAUDE.md rules; flags rules you keep repeating anyway | recurrence signal from repetition |
| `Kulaxyz/self-learning-skills` | 971 | 2026-06-28 | harvests a "golden path" into a skill | harvest |
| `ReflexioAI/claude-smart` | 793 | 2026-04-21 | corrections into preferences and skills | capture |

None of these names uses "proven", "proof" or "lessons".

## 3. Candidates and scores

Scores are 1 (bad) to 5 (good). "Search" covers both the repo and the plugin. "Honest" asks whether the name says what's different: each rule is tested on its own failure.

| Candidate | Memorable | Search | Honest | Available | Total | Notes |
|---|:-:|:-:|:-:|:-:|:-:|---|
| **`proven-lessons`** (repo = marketplace = plugin) | 3 | 3 | **5** | **5** | **16** | Two common words, a natural phrase ("proven lessons"). "Lessons" matches the searches `claude code lessons` and `lessons learned`. "Claude", "memory" and "skills" go in the description and topics. One name everywhere: `/plugin install proven-lessons@proven-lessons`. |
| `claude-proven-lessons` (repo) + `proven-lessons` (plugin) | 2 | 4 | 5 | 5 | 15 (−1 for mismatch) | "claude" in the repo name helps search a little. But the repo, marketplace and plugin names differ, the name is 21 characters long, and it lands in the crowded `claude-*` pile. |
| `once-bitten` | **5** | 1 | 3 | 4 | 13 | The best story ("once bitten, twice shy"), but no search keyword at all, and it says nothing about the proof step. One 0-star repo `Once-Bitten-Never-Again` and 1 `SKILL.md` mention exist. |
| `claude-skill-harvest` (repo) + `skill-harvest` (plugin) | 3 | 4 | 2 | **1** | 10 | "Harvest" is what every competitor does, and the name hides the proof step. The plugin name `claude-skill-harvest` fails validation. `skill-harvest` is taken in practice: 7 repos named exactly that, 15 `SKILL.md` files declaring `name: skill-harvest`, and a `skill-harvest` skill inside the `HehewCrew/claude-skills` collection that the README already cites. |
| `lessonproof` | 3 | 2 | 2 | 4 | 11 | A double meaning (proof = tested, -proof = resistant), but it reads like "waterproof", i.e. *immune to lessons*: the opposite of the point. 3 repos named `LessonProof` exist (0 stars, unrelated). |

**Availability checks, per name** (GitHub exact-name repos / plugin.json + marketplace.json code search / `name:` in SKILL.md / npm / PyPI / official directory):
- `proven-lessons`: 0 / 0 / 0 / free / free / absent. The only GitHub code hits for "proven-lessons" are the English phrase in prose ("Promote proven lessons" in a skill doc).
- `claude-proven-lessons`: 0 / — / — / free / free / absent. Invalid as a plugin name.
- `once-bitten`: 0 exact (1 near: `Once-Bitten-Never-Again`, 0 stars) / 0 / 1 / free / free / absent.
- `skill-harvest`: 7 exact / 1 in plugin.json / 15 / free / free / absent.
- `lessonproof`: 3 / 0 / 0 / free / free / absent.

## 4. The pick: `proven-lessons`

1. **It's the only candidate that says what's different.** Everybody in this niche "captures", "reflects", "harvests" or "remembers". The new part here is that each rule is *proven* on its own failure before you see it. The name carries that.
2. **It has no collision anywhere:** GitHub repos, plugin and marketplace manifests, skill names, npm, PyPI, the official directory.
3. **One name everywhere.** Repo, marketplace, plugin and command namespace all match (`/proven-lessons:harvest`). With the `claude-` prefix, the repo name and the plugin name would have to differ, which makes the install line harder to remember.
4. **Search is handled by the metadata, not by the name.** The niche data shows the `claude-` prefix doesn't decide stars. "Lessons" is a real search word that no tool owns. The GitHub description should start with "Claude Code plugin", and the topics carry `claude-code`, `claude-code-plugin`, `memory`, `skills`, `lessons-learned`.
5. **The names it beats lose on the hard criteria.** `skill-harvest` is effectively taken and invalid with the prefix. `once-bitten` is the most memorable but can't be found by search. `lessonproof` can be read as the opposite of what it means.

Runner-up: `once-bitten`. Use it as a line in the posts ("once bitten, and now it has to prove it learned"), not as the name.

Honest caveat: in this data, stars follow the owner's audience and the launch (a demo GIF, an HN front page) much more than the name. The name's job is not to hurt, to be findable, and to say the one different thing.
