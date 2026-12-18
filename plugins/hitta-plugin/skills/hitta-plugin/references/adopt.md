# Adopting a plugin: commands

Read this only after Thomas has said yes to a specific candidate. Every step
below runs from `C:\Users\ThomasSjovy\ClaudeCode` unless it says otherwise.
The authoritative description of the fork process is the sjovy marketplace
README (`gh api repos/sjovy/claude-marketplace/contents/README.md --jq .content | base64 -d`);
if it disagrees with this file, the README wins and this file gets fixed.

## Contents
1. Pick the route
2. Fork (fork route only)
3. Write the marketplace entry (fork and own-plugin routes)
4. Install for both accounts
5. Record it in the Home Repo

## 1. Pick the route

- **In an official marketplace** (`claude-plugins-official` or
  `anthropic-plugin-directory`): no fork. Go straight to step 4 with
  `<name>@<that marketplace>`.
- **Already in the sjovy marketplace but not enabled**: no fork. Step 4 with
  `<name>@sjovy`.
- **Our own plugin** (built here, for example with skill-creator): no fork.
  It lives in the marketplace repo under `plugins/<name>/`, with
  `.claude-plugin/plugin.json` (no `version` field, so updates track
  commits) and its skills under `skills/<skill>/`. Its entry in step 3 is
  `{"name": "<name>", "source": "./plugins/<name>", "description": "..."}`.
  Steps 3 to 5. Never as a loose skill in the Home Repo's
  `.claude/skills/`.
- **Anything else**: steps 2 to 5.

## 2. Fork

```bash
gh repo fork <owner>/<repo> --clone=false --default-branch-only --fork-name <owner>-<repo>
gh api -X PUT /repos/sjovy/<owner>-<repo>/actions/permissions -F enabled=false
```

The fork name is lowercase `<owner>-<repo>`. Disable Actions right away: the
fork inherits upstream workflows, which fail without upstream secrets and
mail Thomas a "Run failed" every morning upstream moves. Confirm with
`gh api /repos/sjovy/<owner>-<repo>/actions/permissions --jq .enabled` (false).

Never add commits of your own to the fork (for example to strip a pinned
`version`). The nightly `sync-forks.yml` only fast-forwards; one local commit
makes the fork "diverged" and it stops receiving updates.

## 3. Write the marketplace entry

Clone the marketplace into the scratchpad, never into the Home Repo:

```bash
gh repo clone sjovy/claude-marketplace <scratchpad>/claude-marketplace
```

Pick the entry shape from what the repo actually contains:

| Repo shape | Entry `source` | Notes |
| :- | :- | :- |
| Has `.claude-plugin/plugin.json` at root | `{"source": "github", "repo": "sjovy/<fork>", "ref": "<default branch>"}` | Entry `name` must equal `plugin.json`'s `name`. |
| Plugin lives in a subfolder that has its own `plugin.json` (monorepo) | `{"source": "git-subdir", "url": "sjovy/<fork>", "path": "<subfolder>", "ref": "<default branch>"}` | |
| No `plugin.json`, skills in root `skills/<name>/SKILL.md` | `github` source as above | The entry is the manifest; `skills/` is auto-discovered. |
| No `plugin.json`, one `SKILL.md` at repo root | `github` source as above | Loads as one skill; its frontmatter must set `name`. |
| No `plugin.json`, skills in another folder | `github` source plus `"skills": ["./<folder>/"]` (directories), or `git-subdir` with `path` | `skills` adds to the default scan; it does not replace it. |

Get the default branch with `gh api repos/sjovy/<fork> --jq .default_branch`.
If Thomas chose a SHA pin (asked in SKILL.md step 4 for anything that runs
code), use `"sha": "<40-char commit>"` instead of `ref`. A pinned plugin
never moves until the entry is edited, and that edit is the review.

Do not put `version` in the entry: Claude Code then tracks the commit SHA.
Write `description` in the style of the existing entries: what the plugin
does and when to use it, in plain sentences.

Edit `.claude-plugin/marketplace.json` with a small Python script
(`json.load`, append, `json.dump(..., indent=2, ensure_ascii=False)` plus a
trailing newline) so the rest of the file stays byte-stable. Then:

```bash
claude plugin validate <scratchpad>/claude-marketplace
git -C <scratchpad>/claude-marketplace add .claude-plugin/marketplace.json
git -C <scratchpad>/claude-marketplace commit -m "Add <name> (fork of <owner>/<repo>)"
git -C <scratchpad>/claude-marketplace push
```

For an own plugin, write `plugins/<name>/` in the same clone, run
`claude plugin validate <scratchpad>/claude-marketplace/plugins/<name>` as
well, stage `plugins/<name>` together with the manifest, and commit with
`Add <name> as an own plugin under plugins/`.

If the plugin has a `plugin.json`, also validate the fork itself
(`gh repo clone sjovy/<fork> <scratchpad>/<fork>` then
`claude plugin validate <scratchpad>/<fork>`). If Context7's Claude Code docs
(`/websites/code_claude`, topics marketplace-reference and plugin sources)
say something different from the table above, follow the docs.

## 4. Install for both accounts

Project scope, in the Home Repo, once per account. Never `--scope user` or
`--scope local` (user is the CLI default, so always pass `--scope project`),
and never from a project subfolder. The current session may
itself run under the Teams account, so the personal install must clear
`CLAUDE_CONFIG_DIR` explicitly rather than assume it is unset. In Bash:

```bash
cd /c/Users/ThomasSjovy/ClaudeCode
env -u CLAUDE_CONFIG_DIR claude plugin marketplace update <marketplace>
env -u CLAUDE_CONFIG_DIR claude plugin install <name>@<marketplace> --scope project
CLAUDE_CONFIG_DIR='C:\Users\ThomasSjovy\.claude-work' claude plugin marketplace update <marketplace>
CLAUDE_CONFIG_DIR='C:\Users\ThomasSjovy\.claude-work' claude plugin install <name>@<marketplace> --scope project
```

(`anthropic-plugin-directory` needs no `marketplace update`.) Verify each with
`claude plugin list` under the same `CLAUDE_CONFIG_DIR`. If one account
refuses the install (for example an org policy on the Teams account), stop
and tell Thomas; do not work around it.

A pinned `version` that went stale (impeccable keeps doing this) is fixed by
uninstalling and installing again in both accounts, never by a commit to the
fork, and not by `claude plugin update`, which reports "already at the
latest version". Under each account's `CLAUDE_CONFIG_DIR` as above:
`claude plugin uninstall <name>@<marketplace> --scope project`, then the
`marketplace update` and `install` lines again.

## 5. Record it in the Home Repo

1. `.claude/settings.json`: check that `enabledPlugins` has
   `"<name>@<marketplace>": true` (the install usually writes it; add it if
   not).
2. `STATUS.md`: add the plugin to the plugin list in the settings bullet.
3. Commit only those files in the Home Repo, message
   `Plugins: add <name>`. Push is a separate step, done when Thomas asks.
4. Tell Thomas to run `/reload-plugins` or restart Claude Code, in both
   accounts.
