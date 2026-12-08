"""Search the plugin catalogs already on this machine, for both of Thomas's accounts.

Sources:
- the Anthropic plugin directory cache (installs as <name>@anthropic-plugin-directory)
- every marketplace Claude Code has cloned (claude-plugins-official, sjovy, level21, ...)

Plugins enabled in the Home Repo's .claude/settings.json are marked ENABLED.

Usage:
  python -I search_catalogs.py <term> [<term> ...] [--limit N]
  python -I search_catalogs.py --installed    # what is already there, and where
"""
import io
import json
import os
import sys
from pathlib import Path

HOME = Path.home()
CONFIG_DIRS = [HOME / ".claude", HOME / ".claude-work"]
HOME_REPO = HOME / "ClaudeCode"
HOME_REPO_SETTINGS = HOME_REPO / ".claude" / "settings.json"


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def enabled_plugins():
    settings = load_json(HOME_REPO_SETTINGS) or {}
    return {k for k, v in (settings.get("enabledPlugins") or {}).items() if v}


def catalog():
    """Yield one dict per plugin: id, source, review, repo, text."""
    seen = set()
    for cfg in CONFIG_DIRS:
        cache = load_json(cfg / "plugins" / "plugin-directory-cache-v2.json")
        if cache:
            names = cache.get("entryNames") or {}
            for item in cache.get("listings") or []:
                name = names.get(item.get("id")) or item.get("name", "?")
                pid = f"{name}@anthropic-plugin-directory"
                if pid in seen:
                    continue
                seen.add(pid)
                review = (item.get("checks") or {}).get("review") or {}
                by = (review.get("by") or {}).get("type")
                repo = ((item.get("source") or {}).get("repository") or {}).get("url", "")
                publisher = (item.get("publisher") or {}).get("name", "")
                yield {
                    "id": pid,
                    "title": item.get("name", ""),
                    "review": by if review.get("state") == "done" and by else "none",
                    "repo": repo,
                    "publisher": publisher,
                    "updated": (item.get("updated_time") or "")[:10],
                    "summary": item.get("summary", ""),
                }
        for manifest in sorted((cfg / "plugins" / "marketplaces").glob("*/.claude-plugin/marketplace.json")):
            data = load_json(manifest)
            if not data:
                continue
            market = data.get("name") or manifest.parent.parent.name
            for p in data.get("plugins") or []:
                pid = f"{p.get('name')}@{market}"
                if pid in seen:
                    continue
                seen.add(pid)
                src = p.get("source")
                if isinstance(src, dict):
                    repo = src.get("repo") or src.get("url") or ""
                    if src.get("path"):
                        repo += f" ({src['path']})"
                else:
                    repo = f"{market} repo: {src}"
                author = (p.get("author") or {}).get("name", "") if isinstance(p.get("author"), dict) else ""
                yield {
                    "id": pid,
                    "title": p.get("name", ""),
                    "review": "n/a",
                    "repo": repo,
                    "publisher": author,
                    "updated": "",
                    "summary": p.get("description", ""),
                }


def show(entry, enabled):
    flag = " ENABLED" if entry["id"] in enabled else ""
    meta = ", ".join(x for x in (
        f"review={entry['review']}",
        entry["publisher"] and f"by {entry['publisher']}",
        entry["updated"] and f"updated {entry['updated']}",
    ) if x)
    summary = " ".join(entry["summary"].split())
    if len(summary) > 240:
        summary = summary[:237] + "..."
    print(f"{entry['id']}{flag}  [{meta}]")
    if entry["repo"]:
        print(f"    {entry['repo']}")
    print(f"    {summary}")


def skill_names(skills_dir):
    """Skill folder names in a skills dir; claude.ai-synced skills are tagged."""
    names = {p.parent.name for p in skills_dir.glob("*/SKILL.md")}
    names |= {f"{p.parent.name} (claude.ai synced)" for p in skills_dir.glob("synced/*/*/SKILL.md")}
    return sorted(names)


def same_path(a, b):
    return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(os.path.normpath(str(b)))


def misplaced():
    """Yield lines for loose Home Repo skills and anything outside the Home Repo's project scope."""
    for name in skill_names(HOME_REPO / ".claude" / "skills"):
        yield f"{name}  loose skill in the Home Repo's .claude/skills/ (should be a plugin in sjovy)"
    for cfg in CONFIG_DIRS:
        settings = load_json(cfg / "settings.json") or {}
        for pid, on in (settings.get("enabledPlugins") or {}).items():
            if on:
                yield f"{pid}  plugin enabled at user scope ({cfg.name})"
        installed = load_json(cfg / "plugins" / "installed_plugins.json") or {}
        for pid, records in (installed.get("plugins") or {}).items():
            for r in records:
                if r.get("scope") != "project" or not same_path(r.get("projectPath", ""), HOME_REPO):
                    where = r.get("projectPath") or ""
                    yield f"{pid}  plugin installed, scope {r.get('scope')} {where} ({cfg.name})".rstrip()
        for name in skill_names(cfg / "skills"):
            yield f"{name}  user skill ({cfg.name})"
    for depth in range(1, 5):
        for dot in sorted(HOME_REPO.glob("/".join(["*"] * depth) + "/.claude")):
            project = dot.parent.relative_to(HOME_REPO).as_posix()
            for name in skill_names(dot / "skills"):
                yield f"{name}  project skill in {project}"
            for f in ("settings.json", "settings.local.json"):
                for pid, on in ((load_json(dot / f) or {}).get("enabledPlugins") or {}).items():
                    if on:
                        yield f"{pid}  plugin enabled in {project}/.claude/{f}"


def main(argv):
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    limit = 15
    if "--limit" in argv:
        i = argv.index("--limit")
        limit = int(argv[i + 1])
        del argv[i:i + 2]
    enabled = enabled_plugins()
    entries = list(catalog())

    if argv == ["--installed"]:
        print("== Plugins enabled in the Home Repo\n")
        by_id = {e["id"]: e for e in entries}
        for pid in sorted(enabled):
            show(by_id.get(pid, {"id": pid, "review": "?", "repo": "", "publisher": "",
                                 "updated": "", "summary": "(not in any local catalog)"}), enabled)
        print("\n== Misplaced (should be empty, apart from claude.ai synced skills)\n")
        for line in misplaced():
            print(line)
        return 0
    if not argv:
        print(__doc__)
        return 1

    terms = [t.lower() for t in argv]
    scored = []
    for e in entries:
        hay = f"{e['id']} {e['title']} {e['summary']}".lower()
        hits = sum(1 for t in terms if t in hay)
        if hits:
            name_hits = sum(1 for t in terms if t in e["id"].lower())
            rank = {"anthropic": 2, "partner": 1}.get(e["review"], 0)
            scored.append((hits, name_hits, rank, e))
    scored.sort(key=lambda s: (-s[0], -s[1], -s[2], s[3]["id"]))
    print(f"{len(scored)} matches in {len(entries)} catalog entries; showing {min(limit, len(scored))}.\n")
    for _, _, _, e in scored[:limit]:
        show(e, enabled)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
