---
name: hitta-plugin
description: "Find, vet and adopt a new Claude Code plugin or skill for Thomas, through his own fork marketplace (sjovy). Use only when Thomas wants a capability he does not have yet, or asks to adopt a specific external plugin or skill repo: \"hitta ett plugin för…\", \"finns det en skill som…\", \"leta efter en skill\", \"finns det något plugin för…\", \"lägg till det här pluginet\", \"find a plugin/skill for…\", \"is there a skill that…\", \"adopt/add this plugin\", a skills.sh link or a GitHub plugin repo he wants to use. Not for how-to questions, not for using, configuring or troubleshooting plugins already installed, and not for writing a skill of our own (skill-creator does that)."
---

# Hitta plugin

Thomas takes new capabilities only as plugins: from an official Anthropic
marketplace, or from a fork he controls, listed in his marketplace
`sjovy/claude-marketplace`. He never
takes loose skills, so `npx skills add` is never run, and no SKILL.md is
copied into a skills folder by hand. Forks sync nightly and the marketplace
auto-updates, so whatever an adopted author pushes later reaches his machine
unreviewed. Trust is decided once, at adoption. That is why the vetting below
matters more than the search.

Every skill true across projects is a plugin in the sjovy marketplace:
external ones as forks, Thomas's own under `plugins/<name>` in the
marketplace repo. All of them are installed in the Home Repo
(`C:\Users\ThomasSjovy\ClaudeCode`) at project scope, for both accounts, and
nowhere else. Never at user or local scope, never in a project subfolder.
Nothing is installed twice. The Home Repo holds no loose skills in
`.claude/skills/`. A project subfolder's `.claude/skills/` may hold skills
developed for that project, as long as no other project or enabled plugin
has a skill of the same name.

## 1. Know what is already there

Start here, because the best outcome is often "you already have this".

- Everything already installed, and where:
  `python -I "${CLAUDE_SKILL_DIR}/scripts/search_catalogs.py" --installed`
  It lists the Home Repo's enabled plugins with descriptions, the project
  skills (allowed, for information), then anything misplaced: loose skills
  in the Home Repo's `.claude/skills/` (each should become a plugin), plugins
  installed anywhere but project scope in the Home Repo, plugins enabled at
  user scope or in a project's settings, user skills that are not
  claude.ai-synced, and project skills whose name duplicates an enabled
  plugin's skill or another project's skill.
- The sjovy marketplace as it is on GitHub, including plugins listed there
  but not enabled:
  `gh api repos/sjovy/claude-marketplace/contents/.claude-plugin/marketplace.json --jq .content | base64 -d`

If anything already covers the need, wherever it lives, say so and stop. A
candidate that duplicates or overlaps something installed (same trigger
territory, hooks on the same events, a duplicate MCP server) is dropped.
Thomas's constitution says no skill may interfere with an enabled plugin.
When a candidate is clearly better than what is installed, present it as a
swap, never as an addition. If the inventory lists anything as Misplaced,
point it out to Thomas rather than moving or deleting it yourself.

## 2. Search

Look in this order, and prefer the earlier sources. An official-marketplace
plugin installs without a fork and is already reviewed.

1. **Local catalogs**: the Anthropic plugin directory (with review
   state) and every marketplace Claude Code has cloned:
   `python -I "${CLAUDE_SKILL_DIR}/scripts/search_catalogs.py" <term> [<term> ...]`
   Try two or three phrasings ("changelog", "release notes").
2. **skills.sh**: the leaderboard at https://skills.sh/ ranks by installs.
   Search with `npx --yes skills find <query>` (search only). A hit there is a
   loose skill; if Thomas wants it, it is adopted by forking its repo and
   writing a marketplace entry, as with any other source.
3. **GitHub**: `gh search repos "<terms> claude code plugin" --sort stars --limit 15`
   and `gh search repos --topic claude-code-plugin <terms> --sort stars`.

When Thomas names a specific repo, skip the search and vet that repo.

## 3. Vet before recommending

Never recommend from search results alone. Read the repo. With more than two
candidates, hand each to a subagent with this checklist and keep only its
verdict.

- **Popularity and review.** skills.sh installs (1K+ is good, under 100 is a
  warning), GitHub stars (under 100 calls for skepticism), and the plugin
  directory's review state (anthropic > partner > none).
- **Owner and activity.** Who the owner is (a known org, or an individual
  with a track record), last push, open issues, archived or not, license:
  `gh api repos/<o>/<r> --jq '{stars:.stargazers_count,pushed:.pushed_at,archived:.archived,license:.license.spdx_id,branch:.default_branch}'`
- **Content.** Read the actual SKILL.md files, commands and agents. Is it
  specific know-how, or generic advice Claude already follows? Is each
  description scoped, or will it trigger on nearly everything? A greedy
  description hijacks unrelated sessions. Count the skills and commands too.
  Each one costs room in the skill listing, which the Home Repo caps with
  `skillListingBudgetFraction`.
- **Executable surface.** List everything that runs code: `hooks/` or
  `hooks.json`, `.mcp.json`, `.lsp.json`, `scripts/`, `bin/`, package install
  scripts, shell injections in skill markdown (an exclamation mark followed
  by a backticked command, or a code fence opened with three backticks and
  an exclamation mark; they run when the skill loads), and `allowed-tools`
  in frontmatter. Read every hook and script
  in full: what runs, on which event, what it sends over the network, what it
  writes outside the project. Apply the strictest scrutiny here. Pure markdown
  needs only a light check.
- **Version behaviour.** Read `.claude-plugin/plugin.json` (and the upstream
  `marketplace.json` entry if there is one). If it pins `version`, compare it
  with history:
  `gh api "repos/<o>/<r>/commits?path=.claude-plugin/plugin.json&per_page=5" --jq '.[].commit.committer.date'`
  against `gh api "repos/<o>/<r>/commits?per_page=30" --jq '.[].commit.committer.date'`
  and `gh release list -R <o>/<r> --limit 5`. A pinned version that the
  author does not bump keeps Claude Code on a stale cached copy no matter how
  many commits arrive. This keeps happening to Thomas, with impeccable for
  example. Rank them: no `version` field (tracks commits) is best; a version
  that is bumped with each release is fine; a pinned version that goes stale
  is a real drawback. Always state which one it is.

## 4. Present and ask

Give a shortlist of at most three, and recommend one. For each candidate:

```
**<name>** — <repo link>
<What it does, one line.>
Signals: <installs / stars / review state / last push / license>
Runs code: <none | hooks on X, MCP server Y, scripts Z>
Version: <no version field | bumped reliably | pinned at x.y, stale since <date>>
Overlap: <none | with <enabled plugin>>
Route: <install from <official marketplace> | already in sjovy | fork to sjovy/<owner>-<repo>>
```

Then ask one plain-text question and wait: "Shall I adopt <name>?" (The
AskUserQuestion form is denied in his setup.) Adopting creates a fork, pushes
to the marketplace repo and commits in the Home Repo, so nothing happens
before he says yes. If the candidate runs code (hooks, MCP, scripts), the
next single question, before forking, is whether to pin it to a commit SHA.

If nothing good turns up, say so plainly and offer to build a skill of our
own with skill-creator, shipped as an own plugin under `plugins/<name>` in
the sjovy marketplace repo.

## 5. Adopt

Follow `${CLAUDE_SKILL_DIR}/references/adopt.md`. It covers the three
routes: an official marketplace, a plugin already in sjovy, and a new fork
with a marketplace entry. It also covers repos that are not shaped as a
plugin, installing for both accounts, and recording the plugin in the Home
Repo. Before calling it done, let an independent agent check the work: the
marketplace entry, Actions disabled on the fork, both installs at project
scope in `claude plugin list`, and nothing new in the `--installed`
inventory's "Misplaced" section.

Finish by telling Thomas to run `/reload-plugins` or restart Claude Code in
both accounts.
