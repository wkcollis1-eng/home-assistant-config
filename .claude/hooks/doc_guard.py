"""PreToolUse hook: deny the first edit in an area whose rules live in a doc the
session has not read since its last compaction - once.

WHY THIS EXISTS. On 2026-10-25 three blocks moved out of CLAUDE.md into docs
that are read on a trigger (CHANGELOG 2026-10-25, "CLAUDE.md re-cut"). Two of the
triggers are paths, so a hook can check them instead of a session remembering:
  H:/dashboards/ (not lovelace/, which ha_guard.py walls)  -> docs/dashboards.md
  .claude/hooks/ and .claude/settings[.local].json, under ~ or H:
                                                 -> docs/claude-code-enforcement.md
"Read" means a Read or Grep whose path is the doc, or a Bash/PowerShell command
that runs a read verb on it (names_doc), AFTER the last compact_boundary record
in the transcript: a read before a compaction is no longer in context.
For the hooks area a SEARCH does not count (Bill, 2026-12-11): a Grep, grep, rg
or Select-String of the enforcement doc shows matching lines, not the wiring
notes or the removal order around them, and a one-line Grep had been enough to
pass. A Read of any range, or cat/sed/head/tail, still counts. Known limits:
`sed -n '/x/p'`, `awk '/x/'` and `cat doc | grep x` are searches that pass.

DESIGNED FOR NO HELP COMING - the unattended moment is a long task editing a
dashboard view or a hook with nobody there to approve anything:
- Deny ONCE per (session, area, compaction). The next edit in that area runs,
  so no task is ever stuck behind this guard.
- Fail open. Any error -> no output, exit 0 -> the edit runs. The settings entry
  uses hook_launcher, so a missing script also exits 0 (with a HOOK MISSING line).
- R8: never silent. deny / allow-read / allow-repeat / error all go to LOG_FILE,
  so whether it earns its place is scored from the log, not guessed.
"""

import json
import os
import re
import sys
import time

STATE_DIR = os.environ.get("DOC_GUARD_STATE") or os.path.join(
    os.path.expanduser("~"), ".claude", "hooks", ".state"
)
LOG_FILE = "doc_guard.log"
STATE_MAX_AGE = 7 * 86400  # per-session state files older than this are pruned

EDITORS = {"Edit", "Write", "NotebookEdit"}
READERS = {"Read", "Grep"}  # the doc is in a path field
SEARCHERS = {"Grep"}  # a reader that shows matching lines, not a section
SHELLS = {"Bash", "PowerShell"}  # the doc follows a read verb in the command
# A shell command is free text. On the second live run (2026-10-25) a heredoc that
# only QUOTED "docs/dashboards.md", in a checkpoint note, counted as a read and let
# the fire test through [M]. So: heredoc bodies are cut, and the doc must follow a
# read verb in the same pipeline segment.
RANGE_VERBS = "cat|head|tail|sed|less|more|awk|cut|nl|get-content|gc|type"
SEARCH_VERBS = "e?grep|rg|select-string|sls"


def _verb_re(verbs):
    return re.compile(r"(?:^|[\s;&|(])(?:%s)\s[^;&|\n]*" % verbs)


READ_VERB = _verb_re(RANGE_VERBS + "|" + SEARCH_VERBS)
RANGE_VERB = _verb_re(RANGE_VERBS)  # where a search does not count
# Claude Code writes the transcript as compact JSON; inside a string the quotes
# are escaped, so a transcript that merely quotes this marker cannot match it.
BOUNDARY = b'"subtype":"compact_boundary"'
HA_ROOTS = ("h:/", "//10.0.0.210/config/")

# area -> (needle searched for in reader inputs, doc named in the message,
# whether a search counts as a read).
# "docs/<name>", not the bare name: a Bash command is free text, and on the first
# live run the bare "dashboards.md" in a python one-liner counted as a read [M].
# Searches stopped counting for hooks only, on 2026-12-11: the area Bill approved.
DOCS = {
    "dashboards": ("docs/dashboards.md", "H:/docs/dashboards.md", True),
    "hooks": (
        "docs/claude-code-enforcement.md",
        "H:/docs/claude-code-enforcement.md",
        False,
    ),
}
# (what counts as a read, a note after that sentence), keyed by the DOCS flag.
# The note first went INSIDE the sentence and read "...around them of that doc
# since..." - seen in the 2026-12-11 live check, before it was ever live (R13).
READ_KINDS = {
    True: ("Read, Grep or shell read (cat, sed, grep...)", ""),
    False: (
        "Read or shell read (cat, sed, head...)",
        " A Grep or grep of it does not count here: it shows matching lines, not"
        " the rules around them.",
    ),
}


def norm(p):
    """Lower case, forward slashes, and git-bash /c/... -> c:/..."""
    p = str(p).replace("\\", "/").lower()
    m = re.match(r"^/([a-z])/", p)
    if m:
        p = m.group(1) + ":/" + p[3:]
    return p


def _claude_area(rel):
    if rel.startswith("hooks/") or re.match(r"settings(\.local)?\.json$", rel):
        return "hooks"
    return None


def area(path, home):
    """The guarded area a path is in, or None."""
    p = norm(path)
    for root in HA_ROOTS:
        if p.startswith(root):
            rel = p[len(root) :]
            if rel.startswith("dashboards/") and not rel.startswith(
                "dashboards/lovelace/"
            ):
                return "dashboards"
            if rel.startswith(".claude/"):
                return _claude_area(rel[len(".claude/") :])
            return None
    h = norm(home).rstrip("/") + "/.claude/"
    if p.startswith(h):
        return _claude_area(p[len(h) :])
    return None


def names_doc(block, needle, searches=True):
    """True when a transcript content block is a tool call that reads `needle`.
    searches=False: a Grep, grep, rg or Select-String of it does not count."""
    if not (isinstance(block, dict) and block.get("type") == "tool_use"):
        return False
    ti = block.get("input") or {}
    name = block.get("name")
    if name in READERS and (searches or name not in SEARCHERS):
        hay = " ".join(str(ti.get(k) or "") for k in ("file_path", "path"))
        return needle in hay.replace("\\", "/").lower()
    if name in SHELLS:
        cmd = str(ti.get("command") or "").split("<<", 1)[0]
        cmd = cmd.replace("\\", "/").lower()
        verb = READ_VERB if searches else RANGE_VERB
        return any(needle in m.group(0) for m in verb.finditer(cmd))
    return False


def doc_read(transcript, needle, searches=True):
    """(was_read, boundary_id, searched). was_read: names_doc is true for some
    tool call after the last compact_boundary. boundary_id keys the deny-once
    state. searched: with searches=False, a search of the doc was seen, so the
    log can say how often the hooks-area rule (2026-12-11) is what denied."""
    with open(transcript, "rb") as fh:
        lines = fh.read().split(b"\n")
    start, bid, searched = 0, "start", False
    for i in range(len(lines) - 1, -1, -1):
        if BOUNDARY in lines[i]:
            try:
                r = json.loads(lines[i])
            except ValueError:
                continue
            if r.get("type") == "system" and r.get("subtype") == "compact_boundary":
                start, bid = i + 1, str(r.get("uuid") or i)
                break
    # raw JSON escapes \ as \\, so the cheap prefilter looks for the name alone
    key = needle.rsplit("/", 1)[-1].encode()
    for line in lines[start:]:
        if key not in line.lower():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        content = (r.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if names_doc(b, needle, searches):
                return True, bid, searched
            if not searches and names_doc(b, needle):
                searched = True
    return False, bid, searched


def _state_path(state_dir, sid):
    return os.path.join(state_dir, "doc_guard_%s.json" % re.sub(r"[^\w.-]", "_", sid))


def _log(state_dir, sid, decision, label, path):
    line = "%s\t%s\t%s\t%s\t%s\n" % (
        time.strftime("%Y-%m-%dT%H:%M:%S"),
        sid[:8],
        decision,
        label,
        path,
    )
    with open(os.path.join(state_dir, LOG_FILE), "a", encoding="utf-8") as fh:
        fh.write(line)


def _prune(state_dir, now):
    for name in os.listdir(state_dir):
        if name.startswith("doc_guard_") and name.endswith(".json"):
            p = os.path.join(state_dir, name)
            if now - os.path.getmtime(p) > STATE_MAX_AGE:
                os.remove(p)


def decide(inp, state_dir=STATE_DIR, home=None):
    """Return the hook output dict for a deny, or None to let the edit run."""
    if inp.get("tool_name") not in EDITORS:
        return None
    ti = inp.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path")
    if not path:
        return None
    label = area(path, home or os.path.expanduser("~"))
    if not label:
        return None
    needle, doc, searches = DOCS[label]

    sid = str(inp.get("session_id") or "unknown")
    os.makedirs(state_dir, exist_ok=True)
    try:
        was_read, bid, searched = doc_read(inp.get("transcript_path"), needle, searches)
        how = "deny-search-only" if searched else "deny"
    except (OSError, TypeError):  # no transcript: cannot tell, so ask once
        was_read, bid, how = False, "no-transcript", "deny-no-transcript"
    if was_read:
        _log(state_dir, sid, "allow-read", label, path)
        return None

    sp = _state_path(state_dir, sid)
    try:
        with open(sp, encoding="utf-8") as fh:
            seen = json.load(fh)
    except (OSError, ValueError):
        seen = []
    key = label + "@" + bid
    if key in seen:
        _log(state_dir, sid, "allow-repeat", label, path)
        return None

    seen.append(key)
    tmp = sp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(seen, fh)
    os.replace(tmp, sp)
    _prune(state_dir, time.time())
    _log(state_dir, sid, how, label, path)
    kinds, note = READ_KINDS[searches]
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "DOC GUARD: %s is in the %s area, whose rules are in %s, and "
                "there has been no %s of that doc since this session's last "
                "compaction.%s Grep -n it for the section you need and Read that "
                "part, then edit. If it is already in context, repeat the edit "
                "once and it will run." % (path, label, doc, kinds, note)
            ),
        }
    }


def main(stdin=None, state_dir=None):
    state_dir = state_dir or STATE_DIR
    sid = "unknown"
    try:
        inp = json.load(stdin or sys.stdin)
        sid = str(inp.get("session_id") or "unknown")
        out = decide(inp, state_dir)
        if out:
            print(json.dumps(out))
    except Exception as exc:  # fail open, but never silently (R8)
        try:
            os.makedirs(state_dir, exist_ok=True)
            _log(state_dir, sid, "error", type(exc).__name__, str(exc)[:200])
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
