# conventions/

# Purpose

- The single canonical copy of the `CLAUDE.md`/hooks/skill conventions used by every workspace, installed user-level so all of them run the same version. Edit it here only; never copy it into a workspace. Master copy: https://github.com/hquinde/Conventions (this folder is its clone).

# Repository

- [README.md](README.md) — what the repo is, the background reading it draws on (OKF blog, ICM paper), quick start (clone and `install.sh`), how a workspace opts in, and how to change the conventions.
- [LICENSE](LICENSE) — MIT license.

# Guide

- [GUIDE.md](GUIDE.md) — the conventions themselves and the reasoning behind them (OKF/ICM-inspired), plus how a new workspace starts and how this bundle is installed.

# Checker

- [validate.py](validate.py) — the mechanical conventions checks (dangling links, Folder/Project Map agreement, `# Last Updated` present and still verified, subdirectories mapped). `--json` for machine output, `--hook` for the `Stop` hook that reports them at the end of a turn.

# Install

- [install.sh](install.sh) — idempotent user-level installer: registers the hooks (including `validate.py --hook` on `Stop`) in `~/.claude/settings.json`, symlinks the audit skill into `~/.claude/skills/`, and writes the pointer block in `~/.claude/CLAUDE.md`. `--copy` copies the skill instead of linking; `--uninstall` reverses everything.

# Templates

- [templates/CLAUDE.md.template](templates/CLAUDE.md.template) — root `CLAUDE.md` skeleton (Purpose, Folder Map, Project Map, Rules, Conventions).
- [templates/dot-claude-CLAUDE.md.template](templates/dot-claude-CLAUDE.md.template) — `.claude/CLAUDE.md` skeleton for a workspace's own skills, hooks, and settings.
- [templates/subdir-CLAUDE.md.template](templates/subdir-CLAUDE.md.template) — generic per-directory `CLAUDE.md` skeleton (typed sections + linked bullets).
- [templates/CONTEXT.md.template](templates/CONTEXT.md.template) — per-directory `CONTEXT.md` skeleton for standing process rules: a one-line "One job: ..." statement, then Inputs, Process, Check, Outputs. A `**[Checkpoint]**` step goes inline in Process only when a run needs one.

# Hooks

Each exits silently unless the project's root `CLAUDE.md` has `# Project Map` or `# Last Updated`.

- [hooks/claude-md-reminder.sh](hooks/claude-md-reminder.sh) — `PostToolUse`/`Write` hook that reminds the agent to document a newly created file in the nearest `CLAUDE.md`.
- [hooks/stamp-claude-md-date.sh](hooks/stamp-claude-md-date.sh) — `PostToolUse`/`Edit|Write` hook that rewrites the `# Last Updated` date of an edited `CLAUDE.md`.
- [hooks/bloat-reminder.sh](hooks/bloat-reminder.sh) — `PostToolUse`/`Edit|Write` hook that puts rule 17's test in front of the agent after a write to a `CLAUDE.md`, `CONTEXT.md` or `SKILL.md` and names the lines that trip its mechanical tells (a `Never` section, a stage that only says none, snapshot wording, stale counts and dates, bans, history, a multi-bullet `# Last Updated`).

# Skills

- [skills/conventions-audit/SKILL.md](skills/conventions-audit/SKILL.md) — audits a workspace's `CLAUDE.md` tree against these conventions (Project Map completeness and format line, linked bullets in both directions, typed sections, `# Last Updated` against file modification time, stale references, user-level hook wiring and leftover copies, snapshot-free descriptions and self-contained Purposes, `CLAUDE.md`/`CONTEXT.md` split, required Folder Map, rule 17's lines that change nothing).

# Changelog

- [CHANGELOG.md](CHANGELOG.md) — dated log of what's been added/changed in this bundle. Update it whenever this bundle's contents change, since it's expected to keep growing.

# Last Updated

- 2026-12-22 — update this date whenever this file is edited.
