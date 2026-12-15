#!/usr/bin/env python3
"""Deterministic conventions checks for a workspace's CLAUDE.md / CONTEXT.md tree.

Everything here is mechanically decidable, so it is fast, repeatable, and safe to
gate a commit on. Judgment calls (is a description at the right altitude? does a
line change what the agent does?) stay with /conventions-audit.

    ./validate.py [workspace]        human-readable report, exit 1 on any error
    ./validate.py --json [ws]        machine-readable findings
    ./validate.py --warn-only [ws]   always exit 0
    ./validate.py --hook             Stop-hook mode: warn in-session, never block

Checks:
  links        every relative markdown link resolves to a real path      (GUIDE 4)
  maps         Folder Map and Project Map agree with the filesystem      (GUIDE 3, 15)
  stamp        every CLAUDE.md carries one ISO `# Last Updated` bullet    (GUIDE 6, 14)
  verified     no doc is stamped older than its directory's newest file  (GUIDE 6)
  mapped       every subdirectory CLAUDE.md is listed by its parent      (GUIDE 3)
"""
import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import unquote

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".next", ".venv", "venv",
    "dist", "build", ".pytest_cache", ".ruff_cache", ".turbo",
}
# Template placeholders are literal text in the Project Map rule prose, not real links.
PLACEHOLDER = re.compile(r"^(xxx/?|<[^>]*>)$")
LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
ISO = re.compile(r"^- (\d{4}-\d{2}-\d{2})\b", re.M)
TREE_ENTRY = re.compile(r"^[\s│]*[├└]──\s+(.+?)/\s*$", re.M)
PMAP_ENTRY = re.compile(r"^- \[([^\]]+)\]\(([^)]+)\)\s+—\s+\S", re.M)


def is_doc(name):
    return name in ("CLAUDE.md", "CONTEXT.md")


def walk_docs(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in sorted(filenames):
            if is_doc(fn):
                yield os.path.join(dirpath, fn)


def section(text, name):
    """Body of a `# name` section, up to the next top-level heading."""
    m = re.search(rf"^# {re.escape(name)}\s*$", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^# ", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def newest_content_mtime(dirpath):
    """Newest mtime among the directory's own non-doc, non-hidden files."""
    newest = None
    try:
        entries = os.listdir(dirpath)
    except OSError:
        return None
    for fn in entries:
        if fn.startswith(".") or is_doc(fn) or fn in SKIP_DIRS:
            continue
        fp = os.path.join(dirpath, fn)
        if os.path.isfile(fp):
            try:
                d = datetime.date.fromtimestamp(os.path.getmtime(fp))
            except OSError:
                continue
            if newest is None or d > newest:
                newest = d
    return newest


def check(root):
    findings = []

    def add(severity, check_name, path, line, message):
        findings.append({
            "severity": severity, "check": check_name,
            "file": os.path.relpath(path, root), "line": line, "message": message,
        })

    docs = list(walk_docs(root))

    for doc in docs:
        try:
            text = open(doc, encoding="utf-8").read()
        except OSError as e:
            add("error", "links", doc, 1, f"unreadable: {e}")
            continue
        base = os.path.dirname(doc)

        # --- links -------------------------------------------------------
        for m in LINK.finditer(text):
            target = m.group(2).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if PLACEHOLDER.match(target):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            resolved = os.path.normpath(os.path.join(base, unquote(path)))
            if not os.path.exists(resolved):
                add("error", "links", doc, line_of(text, m.start()),
                    f"dangling link [{m.group(1)}]({target})")

        if os.path.basename(doc) != "CLAUDE.md":
            continue

        # --- stamp -------------------------------------------------------
        body = section(text, "Last Updated")
        stamp = None
        if body is None:
            add("error", "stamp", doc, len(text.splitlines()),
                "no `# Last Updated` section")
        else:
            dates = ISO.findall(body)
            if not dates:
                add("error", "stamp", doc, len(text.splitlines()),
                    "`# Last Updated` has no `- YYYY-MM-DD` bullet")
            elif len(dates) > 1:
                add("error", "stamp", doc, len(text.splitlines()),
                    f"`# Last Updated` has {len(dates)} dated bullets; it is one bullet, not a changelog")
            else:
                try:
                    stamp = datetime.date.fromisoformat(dates[0])
                except ValueError:
                    add("error", "stamp", doc, len(text.splitlines()),
                        f"`{dates[0]}` is not a valid ISO date")

        # --- verified ----------------------------------------------------
        # The stamp claims the doc was checked against its directory. If the
        # directory has newer content, that claim no longer holds.
        if stamp is not None:
            newest = newest_content_mtime(base)
            if newest and newest > stamp:
                add("error", "verified", doc, len(text.splitlines()),
                    f"stamped {stamp} but directory has content from {newest} "
                    f"({(newest - stamp).days}d unverified)")

        # --- maps --------------------------------------------------------
        pmap = section(text, "Project Map")
        fmap = section(text, "Folder Map")
        if pmap is None:
            continue
        # The Folder Map is a root-file requirement (GUIDE 15). A root is marked
        # by the `# Conventions` pointer every root carries (GUIDE 16); a nested
        # index with its own Project Map does not need a Folder Map.
        is_root = section(text, "Conventions") is not None

        listed = set()
        for m in PMAP_ENTRY.finditer(pmap):
            target = m.group(2).strip()
            if PLACEHOLDER.match(target):
                continue
            listed.add(unquote(target).rstrip("/"))

        if fmap is None:
            if is_root:
                add("error", "maps", doc, 1,
                    "has a `# Project Map` but no `# Folder Map`")
        else:
            tree = {t.strip() for t in TREE_ENTRY.findall(fmap)}
            tree = {t for t in tree if not PLACEHOLDER.match(t + "/")}
            # The Folder Map is one level deep (GUIDE 15) while a Project Map
            # entry may be nested, so compare on the first path segment.
            for name in sorted(listed):
                if name.split("/", 1)[0] not in tree:
                    add("error", "maps", doc, 1,
                        f"`{name}/` is in the Project Map but not the Folder Map")

        # Every child directory that has its own CLAUDE.md must be listed.
        try:
            children = sorted(
                d for d in os.listdir(base)
                if d not in SKIP_DIRS
                and os.path.isdir(os.path.join(base, d))
                and os.path.exists(os.path.join(base, d, "CLAUDE.md"))
            )
        except OSError:
            children = []
        top_listed = {n.split("/", 1)[0] for n in listed}
        for d in children:
            if d not in listed and d not in top_listed:
                add("error", "mapped", doc, 1,
                    f"`{d}/` has its own CLAUDE.md but is not in the Project Map")
        for name in sorted(listed):
            if not os.path.isdir(os.path.join(base, name)):
                add("error", "mapped", doc, 1,
                    f"`{name}/` is in the Project Map but is not a directory")
        del top_listed

    return findings, len(docs)


def run_hook():
    """Stop hook. Reports dangling references and unverified stamps for the
    project just worked in. It warns rather than blocks: a block needs a
    retry protocol to avoid trapping the turn, and the findings here are
    cheap to re-check on the next run.
    """
    root = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
    try:
        with open(os.path.join(root, "CLAUDE.md"), encoding="utf-8", errors="ignore") as f:
            if not any(re.match(r"# (Project Map|Last Updated)", line) for line in f):
                return 0
    except OSError:
        return 0

    findings, _ = check(root)
    if not findings:
        return 0
    shown = findings[:20]
    lines = "\n".join(f"- {f['file']}:{f['line']} — {f['message']}" for f in shown)
    more = f"\n…and {len(findings) - len(shown)} more." if len(findings) > len(shown) else ""
    print(json.dumps({"systemMessage":
        f"Conventions check ({len(findings)} finding(s)). Fix what this turn caused:\n"
        + lines + more}))
    return 0


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("workspace", nargs="?", default=os.getcwd())
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--warn-only", action="store_true")
    ap.add_argument("--hook", action="store_true",
                    help="Stop-hook mode: silent unless the project follows the "
                         "conventions, reports as a systemMessage, never blocks.")
    args = ap.parse_args()

    if args.hook:
        return run_hook()

    root = os.path.abspath(args.workspace)
    findings, ndocs = check(root)

    if args.json:
        json.dump({"workspace": root, "docs": ndocs, "findings": findings},
                  sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        by_check = {}
        for f in findings:
            by_check.setdefault(f["check"], []).append(f)
        for name in ("links", "stamp", "verified", "maps", "mapped"):
            group = by_check.get(name, [])
            if not group:
                continue
            print(f"\n{name}  ({len(group)})")
            for f in group:
                print(f"  {f['file']}:{f['line']} — {f['message']}")
        print(f"\n{ndocs} docs checked, {len(findings)} findings")

    return 1 if findings and not args.warn_only else 0


if __name__ == "__main__":
    sys.exit(main())
