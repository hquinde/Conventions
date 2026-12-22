---
name: conventions-audit
description: Audit a workspace's CLAUDE.md tree against the conventions defined in ~/Workspaces/conventions/GUIDE.md. Use whenever asked to "check conventions", "verify CLAUDE.md consistency", "audit the docs", or after creating a new workspace's CLAUDE.md tree to confirm it follows the conventions.
---

# Conventions Audit

Checks a workspace's `CLAUDE.md` tree against the conventions documented in `~/Workspaces/conventions/GUIDE.md` (templates are in `~/Workspaces/conventions/templates/`). Read the guide first if this is the first time auditing a given workspace — it explains the *why* behind each check below.

## 0. Run the checker first

Run `~/Workspaces/conventions/validate.py <workspace>` and carry its findings into the report as-is. It settles dangling links, Folder/Project Map agreement, `# Last Updated` presence and format, stamps that a directory has outrun, and subdirectories missing from a Project Map. Don't re-derive any of those by reading — the steps below cover only what it cannot decide.

## 1. Discover the tree

Find every `CLAUDE.md` in the project (excluding `.git`, `node_modules`). Read the root one first. When the project is the Conventions bundle itself, skip the root-structure checks (the `# Project Map` in step 2, the `# Conventions` pointer in step 6, and the `# Folder Map` in step 9; see GUIDE rule 16) and audit it as a repo index.

## 2. Project Map completeness

For every directory that has its own `CLAUDE.md`, confirm its parent's `CLAUDE.md` lists it — in the exact format `- [xxx/](xxx/) — <one-line description>` (no bold, link to the folder itself not its `CLAUDE.md` file, no "see" before the link, and a trailing one-line, high-level description). The prose format line above the root's list must state that same format; flag one that contradicts the entries below it (for example, showing the entry in bold). A folder name with a space or URL-unsafe character is written with its real name as the link text and a percent-encoded path (`[Fall 2026/](Fall%202026/)`); that is not format drift, but link text that differs from the real folder name is. Flag: missing entries, wrong relative path, format drift, a missing/empty description, or a description that names specific files inside the subdirectory (that belongs in the subdirectory's own `CLAUDE.md`, not the parent's).

## 3. Every file is documented, every name is a link

`validate.py` settles whether a link resolves. Flag what it cannot: a bullet that names a file or directory in bare `**bold**` instead of a markdown link (`[name](path)`).

Check the other direction, which no link checker can: list the files and folders actually in each directory and flag any that no `CLAUDE.md` for that directory mentions. Skip `.DS_Store`, `.gitignore`, build caches (`__pycache__`, `*.pyc`) and `.git`. A gitignored file is still flagged unless it is documented as machine state or run state (for example a lock file, a log, or a browser-profile folder); undocumented files are how stray artifacts end up committed.

## 4. Sections are typed, not flat

Each `CLAUDE.md` should group its bullets under named `#` sections (e.g. `# Scripts`, `# State`, `# Source Files`) rather than one undifferentiated list under the title. A `# Purpose` section should be first. Flag: flat bullet lists with no section headers, and a single catch-all section (usually `# Files`) that mixes unlike kinds of entries (source data, research notes, third-party documents, a live backlog, a log).

## 5. Last Updated means checked, not edited

`validate.py` reports a missing or malformed stamp and a directory whose content is newer than it. What it cannot see is a stamp that was refreshed without anyone reading the bullets. When a doc's stamp is current, spot-check two or three of its bullets against the files they describe; if they drifted, the stamp was a write-stamp, so say so rather than re-dating it (rule 6).

## 6. Hooks and skill wired once, user-level

Confirm `~/.claude/settings.json` registers the bundle's scripts — `hooks/claude-md-reminder.sh` on `PostToolUse`/`Write`, `hooks/stamp-claude-md-date.sh` and `hooks/bloat-reminder.sh` on `PostToolUse`/`Edit|Write`, `validate.py --hook` on `Stop` — and that `~/.claude/skills/conventions-audit` resolves. In the workspace being audited, flag (rule 16): a `conventions/` folder, copies of those scripts under `.claude/hooks/`, a `.claude/skills/conventions-audit/` copy, or project `settings.json` entries that register them (they would fire twice). Also flag any of those copies that are deleted on disk but still tracked, or whose deletion is uncommitted (`git status`): a checkout or `git checkout .` restores them and the hooks fire twice. Flag entries in the project's `.claude/settings.local.json` that point at hook or script paths that no longer exist. A project's own hooks are fine, but each must be documented with a working link in `.claude/CLAUDE.md`. Flag a root `CLAUDE.md` with no `# Conventions` section, or one whose `# Conventions` section does not name `~/Workspaces/conventions/GUIDE.md`. The guide is a pointer, not an `@` import (GUIDE rule 16), so also flag a root `CLAUDE.md` that still carries an `@~/Workspaces/conventions/GUIDE.md` import line. If the root `CLAUDE.md` has neither `# Project Map` nor `# Last Updated`, note that the hooks skip this workspace.

## 7. Descriptions are snapshot-free and accurate

For each bullet, flag descriptions that carry due dates, problem/file counts, "in progress"/"currently" status, or build history (GUIDE rules 10 and 12). Spot-check a few descriptions against the file they describe (headings, section titles) and flag any that drifted. Flag a `# Last Updated` with more than one bullet (rule 14). Flag a bullet that restates a skill's rules instead of linking to the skill (rule 13). Flag a `# Purpose` that justifies the directory against another by name or step number ("Exists because `../x/CONTEXT.md` step 3…", "distinct from `y/`…"): it must be self-contained (rule 9).

## 8. Index / process split

For every `CLAUDE.md` that carries a `# Context` section, confirm the linked `CONTEXT.md` exists and has the stages from `~/Workspaces/conventions/templates/CONTEXT.md.template` (a one-line "One job: ..." statement, Inputs, Process, Check, Outputs), and that every file it links resolves. Flag a missing or vague `## Check` ("review" alone, with no concrete person/script/model act named): it must say exactly one pass/fail act (rule 11). Flag a `**[Checkpoint]**` step written where nothing needs a human to look, or a settled/autonomous folder carrying one out of habit. Flag a `CLAUDE.md` that holds standing process rules inline and has no `CONTEXT.md` (rule 11). Flag a `CLAUDE.md` that links its `CONTEXT.md` anywhere other than a `# Context` section (for example only inside `# Purpose`), and a `CONTEXT.md` whose stages exist only as loosely named sections instead of `## Inputs`, `## Process`, `## Check`, `## Outputs`.

## 9. Folder Map agrees with Project Map

`validate.py` settles a missing Folder Map and entries the two maps disagree on. Confirm what it cannot: the Folder Map shows folders only (no filenames), and `(you are here)` appears only on the root line of the root file (rule 15).

## 10. Every line changes what the agent does

Read each `CONTEXT.md`, each project skill's `SKILL.md`, and the prose in each `CLAUDE.md` against GUIDE rule 17. Flag: bans on things no step leads to ("never post from this skill", a `## Never` section), sections or steps that only say none, history (decision dates, "the owner's call", the story of a bug), explanations a step works without, and a rule stated twice. For each, say what the line would become: deleted, or rewritten as the action to take. Leave security and privacy rules, real checkpoints, and a "don't" that answers something in view pushing the wrong way. Flag a root `CLAUDE.md` whose `# Conventions` section does not carry rule 17's test as its own line: that line is what keeps the rule in context between audits.

## 11. Report

Start with the highest-impact findings (broken links, contradictions between files, privacy risks such as unignored personal files), then list the rest grouped by file, each as `path:line — issue`. Don't silently fix anything unless asked — this skill is a checker, not an auto-fixer.
