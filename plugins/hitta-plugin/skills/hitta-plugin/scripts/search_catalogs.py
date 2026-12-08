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


def home_repo_installs():
    """Yield (plugin id, install path) for project-scope installs in the Home Repo, both accounts."""
    for cfg in CONFIG_DIRS:
        installed = load_json(cfg / "plugins" / "installed_plugins.json") or {}
        for pid, records in (installed.get("plugins") or {}).items():
            for r in records:
                if r.get("scope") == "project" and same_path(r.get("projectPath", ""), HOME_REPO):
                    yield pid, Path(r.get("installPath", ""))


def plugin_skills(enabled):
    """Map skill name -> enabled plugin id, from the installed copies."""
    owner = {}
    for pid, path in home_repo_installs():
        if pid in enabled:
            for md in list(path.glob("skills/*/SKILL.md")) + list(path.glob("SKILL.md")):
                name = md.parent.name
                for line in md.read_text(encoding="utf-8", errors="replace").splitlines()[1:20]:
                    if line.startswith("name:"):
                        name = line[5:].strip().strip("\"'")
                        break
                owner.setdefault(name, pid)
    return owner


def project_dirs():
    """Yield (.claude dir, project path) for every project subfolder of the Home Repo."""
    for depth in range(1, 5):
        for dot in sorted(HOME_REPO.glob("/".join(["*"] * depth) + "/.claude")):
            yield dot, dot.parent.relative_to(HOME_REPO).as_posix()


def project_skills():
    """Yield (skill name, project) for every project's .claude/skills/."""
    for dot, project in project_dirs():
        for name in skill_names(dot / "skills"):
            yield name, project


def misplaced(enabled, projects):
    """Yield one line per violation of the placement rules."""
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
            if not name.endswith("(claude.ai synced)"):
                yield f"{name}  user skill ({cfg.name}), not claude.ai synced"
    for dot, project in project_dirs():
        for f in ("settings.json", "settings.local.json"):
            for pid, on in ((load_json(dot / f) or {}).get("enabledPlugins") or {}).items():
                if on:
                    yield f"{pid}  plugin enabled in {project}/.claude/{f}"
    by_plugin = plugin_skills(enabled)
    for name, project in projects:
        if name in by_plugin:
            yield f"{name}  project skill in {project} duplicates a skill of {by_plugin[name]}"
    where = {}
    for name, project in projects:
        where.setdefault(name, []).append(project)
    for name, places in sorted(where.items()):
        if len(places) > 1:
            yield f"{name}  project skill duplicated in {', '.join(places)}"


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
        projects = list(project_skills())
        print("\n== Project skills (allowed, each for its own project)\n")
        for name, project in projects:
            print(f"{name}  {project}")
        print("\n== Misplaced (should be empty)\n")
        for line in misplaced(enabled, projects):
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
