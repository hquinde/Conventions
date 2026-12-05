#!/usr/bin/env bash
# PostToolUse hook (matcher: Edit|Write). On a write to a CLAUDE.md,
# CONTEXT.md or SKILL.md, puts GUIDE rule 17's test in front of the agent
# and names the lines that trip its mechanical tells.
# Registered user-level; silent unless the project follows the conventions
# (root CLAUDE.md has "# Project Map" or "# Last Updated").
set -euo pipefail

ROOT="${CLAUDE_PROJECT_DIR:-$(pwd)}"
grep -qE '^# (Project Map|Last Updated)' "$ROOT/CLAUDE.md" 2>/dev/null || exit 0

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty')"

[ -z "$FILE_PATH" ] && exit 0
[[ "$FILE_PATH" == "$ROOT"/* ]] || exit 0
[ -f "$FILE_PATH" ] || exit 0

case "$(basename "$FILE_PATH")" in
  CLAUDE.md|CONTEXT.md|SKILL.md) ;;
  *) exit 0 ;;
esac

FINDINGS="$(python3 - "$FILE_PATH" "$ROOT" <<'PYEOF'
import os
import re
import sys

path, root = sys.argv[1], sys.argv[2]
rel = os.path.relpath(path, root)
T = chr(96)  # a literal backtick here would break the enclosing shell substitution

with open(path, encoding="utf-8", errors="ignore") as f:
    lines = f.read().splitlines()

NONE = re.compile(r"^\s*(?:-\s*)?(none|n/?a|no checkpoints?|no audit|no outputs?)\.?\s*$", re.I)
SNAPSHOT = re.compile(r"\b(currently|in progress|for now|so far|as of|starting with|right now|at the moment)\b", re.I)
COUNTS = re.compile(r"\b\d+\s+(problems?|files?|reels?|posts?|items?|questions?|entries|steps?)\b", re.I)
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
DUE = re.compile(r"\b(due|deadline|by friday|this week|last week|next week)\b", re.I)
BAN = re.compile(r"^\s*-\s+(never|don'?t|do not|avoid)\b", re.I)
HIST = re.compile(r"\b(decided on|the owner'?s call|we chose|used to|previously|originally|this replaced|the bug that)\b", re.I)

section = ""
in_fence = False
found = []


def add(i, msg):
    if len(found) < 12:
        found.append(f"{rel}:{i} — {msg}")


for i, line in enumerate(lines, 1):
    if line.lstrip().startswith(T * 3):
        in_fence = not in_fence
        continue
    if in_fence:
        continue

    m = re.match(r"^#+\s+(.*\S)\s*$", line)
    if m:
        section = m.group(1)
        if re.match(r"^never\b", section, re.I):
            add(i, f"a {T}Never{T} section (rule 17): delete it, or write the one guardrail that earns its line as the action to take")
        continue

    stripped = line.strip()
    if not stripped:
        continue

    if NONE.match(stripped):
        add(i, f"the {T}{section}{T} stage only says none (rules 11 and 17): leave the stage out instead")
        continue

    is_bullet = stripped.startswith("- ")

    if section.lower().startswith("last updated"):
        continue  # rule 14 is checked once, below

    if not is_bullet and not stripped.startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")):
        continue

    if SNAPSHOT.search(stripped):
        add(i, "snapshot wording (rules 10 and 12): describe the role, not what is in the file right now")
    if COUNTS.search(stripped):
        add(i, "a count that goes stale (rule 12): say what it is, not how many")
    if (DATE.search(stripped) or DUE.search(stripped)):
        add(i, "a date or deadline in a description (rule 12): keep it only if it is a standing fact the agent needs")
    if BAN.match(stripped):
        add(i, "a ban (rule 17): keep it only if security, privacy, or something in view pushes that way — otherwise write the action to take")
    if HIST.search(stripped):
        add(i, "history (rule 17): if deleting it would not change the next run, it goes")

# Rule 14: # Last Updated is exactly one bullet.
in_lu = False
lu_bullets = []
for i, line in enumerate(lines, 1):
    if re.match(r"^#+\s+Last Updated\s*$", line, re.I):
        in_lu = True
        continue
    if in_lu:
        if line.startswith("#"):
            break
        if line.strip().startswith("- "):
            lu_bullets.append(i)
if len(lu_bullets) > 1:
    found.append(f"{rel}:{lu_bullets[1]} — {T}# Last Updated{T} has more than one bullet (rule 14): keep one dated bullet; history belongs in git")

print("\n".join(found))
PYEOF
)"

TEST_LINE="You just wrote $FILE_PATH. Rule 17: every line has to change what the agent does — reread what you added and ask of each line, if it were deleted would the next run go differently? If not, take it out."

if [ -n "$FINDINGS" ]; then
  MSG="$TEST_LINE

Lines that trip the mechanical tells (judge each; the greps are not the rule):
$FINDINGS"
else
  MSG="$TEST_LINE"
fi

jq -n --arg msg "$MSG" '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $msg}}'
