"""bash_cut_guard.py - PostToolUseFailure hook: say so when a FAILING Bash/PowerShell
command's output was cut at the bashOutputMaxChars cap.

Why (2026-12-11, test C, [M] n=1, Claude Code 2.1.345): with bashOutputMaxChars set,
a SUCCESSFUL command's output past the cap is saved to a file with a 2 KB preview,
but a FAILING command's output is cut to its first <cap> characters with no marker and
no file. The tail - a traceback's last line, gate.py's verdict block, a compile error -
vanishes and the output looks complete. R8: absent output must never look like
complete output. The hook cannot recover the tail (its `error` field is the text
Claude already received [S: code.claude.com/docs/en/hooks.md, PostToolUseFailure
input]); it makes the cut visible and names the fix.

Cap: read from ~/.claude/settings.json `bashOutputMaxChars` every run (R10 - never a
second copy), default 30000, clamp 4000-128000 [S: 2.1.345 claude-code-settings.schema
.json]. BASH_CUT_GUARD_SETTINGS overrides the path (tests only).
Fires when the output part (after the `Exit code N` line) is >= cap, or carries
Claude Code's `[N characters truncated]` marker.
Fails open: any error -> exit 0, silent, logged. Every fire and error is logged in
~/.claude/hooks/.state/bash_cut_guard.log (BASH_CUT_GUARD_STATE overrides), so the
trial is scored, not assumed (R8).
"""

import datetime
import json
import os
import re
import sys

DEFAULT, LO, HI = 30000, 4000, 128000
SETTINGS = os.environ.get("BASH_CUT_GUARD_SETTINGS") or os.path.join(
    os.path.expanduser("~"), ".claude", "settings.json"
)
# same state dir and override idiom as bash_guard.py (BASH_GUARD_STATE)
STATE_DIR = os.environ.get("BASH_CUT_GUARD_STATE") or os.path.join(
    os.path.expanduser("~"), ".claude", "hooks", ".state"
)
LOG_FILE = "bash_cut_guard.log"
MARKER = re.compile(r"\[\d[\d,]* characters truncated\]")


def log(*fields):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(os.path.join(STATE_DIR, LOG_FILE), "a", encoding="utf-8") as f:
            f.write(
                "\t".join(
                    [datetime.datetime.now().isoformat(timespec="seconds")]
                    + [re.sub(r"\s+", " ", str(x)) for x in fields]
                )
                + "\n"
            )
    except OSError:
        pass


def cap():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            v = json.load(f).get("bashOutputMaxChars")
    except (OSError, ValueError):
        return DEFAULT
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
        return DEFAULT
    return max(LO, min(HI, v))


def main():
    try:
        p = json.load(sys.stdin)
    except ValueError:
        return 0
    if p.get("tool_name") not in ("Bash", "PowerShell") or p.get("is_interrupt"):
        return 0
    err = p.get("error")
    if not isinstance(err, str):
        return 0
    first, _, rest = err.partition("\n")
    body = rest if re.match(r"Exit code -?\d+$", first.strip()) else err
    c = cap()
    marked = bool(MARKER.search(err))
    if len(body) < c and not marked:
        return 0
    log(
        str(p.get("session_id", ""))[:8],
        "fire",
        p.get("tool_name"),
        len(body),
        c,
        "marker" if marked else "cap",
        str((p.get("tool_input") or {}).get("command", ""))[:100],
    )
    # 2026-12-11 (R13): the first version said "dropped with no marker" on a marker
    # fire too; the live PowerShell test showed it. The cut is named per path now.
    if len(body) >= c:
        what = (
            "printed more than the bashOutputMaxChars cap (%d chars). Only the first "
            "%d chars reached you; everything after was dropped with no marker, so "
            "the tail (traceback, verdict block, compile error) is NOT shown above."
            % (c, c)
        )
    else:
        what = (
            "had its output middle-truncated (the `[N characters truncated]` marker "
            "above), so the part it stands for is NOT shown."
        )
    msg = (
        "OUTPUT CUT (bash_cut_guard): this FAILING command %s Before diagnosing, "
        "re-run it with output redirected to a file and read the file's tail "
        "(e.g. `cmd > out.txt 2>&1; tail -40 out.txt`)." % what
    )
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUseFailure",
                    "additionalContext": msg,
                }
            }
        )
    )
    return 0


if __name__ == "__main__":
    try:
        rc = main()
    except Exception as e:  # fail open, but never silently (R8): log it
        log("", "error", type(e).__name__, str(e)[:200])
        rc = 0
    sys.exit(rc)
