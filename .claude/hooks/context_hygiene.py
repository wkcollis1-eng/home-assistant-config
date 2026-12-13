#!/usr/bin/env python
"""Suggest a new conversation at the two moments it saves the most. Only Bill can start one.

WHY THIS EXISTS. Measured 2026-09-16 over 7,685 API calls (Aug 21 - Sep 16):
median context 330K tokens, 83% of calls over 150K. Re-reading the
conversation was ~72% of token cost; thinking was ~7%. Sessions ran 200-920
calls across days. The lever is session length, /clear is a user command, and
remembering to suggest it is exactly the kind of compliance that belongs to
the harness rather than the model.

  userpromptsubmit  Idle >= IDLE_MIN since the last response AND context >=
                    MIN_CONTEXT: block the prompt ONCE. The prompt cache has
                    expired (1 h on a subscription), so sending it re-caches
                    the whole context. Send it again to continue anyway.
  stop              The turn ran a successful `git commit` or `git push` AND
                    context >= NUDGE_MIN: print a one-line new-conversation
                    suggestion. Never blocks - a commit or push is where
                    Bill's tasks end.

CHANGED 2026-10-26. Both messages said "/clear". Bill's SOP is a new
conversation: /clear skips the session-start audit (its matcher is
startup|resume), so the Stop gate has no baseline and blocks on every WARN.
The task-end nudge fired on a push at >= 150K only - in 6 of 62 sessions over
14 d [M, scratchpad nudge_scan.py] - so it now fires on a commit too, from its
own NUDGE_MIN (MIN_CONTEXT is unchanged: statusline.py imports it).

FAILS OPEN. Any error -> exit 0, no output. This is a cost nudge, not a safety
gate; it must never be the reason a prompt cannot be sent.

LIVE TEST. Create .state/arm_test next to this file: the next prompt is
treated as idle, blocks once, and the file is deleted. Send again -> allowed.

R20 CHECKPOINT (added 2026-09-23). Compaction replaces the conversation with a
summary the model writes; only CLAUDE.md, memory, a few files and SessionStart
hook output come back from disk. Measured 09-16..09-23: 13 of 29 Reads after a
compaction re-read a file read before it [M]. R20 puts what must survive - the
verdicts verbatim, tagged figures, open questions - in CKPT_DIR/<session>.md.

  posttooluse   Context >= the due line AND the checkpoint is not newer than
                the moment the context crossed it: add one line asking for it.
                Repeats after every tool call until written. Skipped inside
                subagents (agent_id is set only there).
  sessionstart  Matcher `compact` only. Re-inject the checkpoint verbatim, the
                session-start audit verdict (read from the transcript - no
                second copy), and a WARN (R8) when the checkpoint was missing
                or stale at the compaction. Appends one line to LOG.

R20 GATES (added 2026-10-04). The 0.80 x window nudge alone left 24 of 99
compactions stale or missing (compactions.log, 09-23..10-04 [M]): it fired a
median 2 calls before the compaction, and in-time writes took a median 2 [M,
n=102]. One definition of "overdue", checkpoint_due(), feeds four layers:

  1 posttooluse  the nudge above, from the due line (trigger - DUE_BEFORE).
  2 pretooluse   From the gate line (trigger - GATE_BEFORE): deny every tool but
                 Write/Edit/Read of the checkpoint until it is written.
  3 stop         Block the end of a turn once (stop_hook_active) while overdue.
  4 precompact   Matcher `auto` only: block the compaction while overdue, until
                 the context reaches the ceiling (trigger + CEILING_AFTER). A
                 manual /compact is never blocked. Every deny/block -> GATE_LOG.

Added 2026-11-01, a nudge and no gate: commit_behind(). "Fresh" above means written
in time, not still true. e39555dd's checkpoint was fresh at 14:05, it pushed at 14:07
and 14:08, compacted at 14:10, and the checkpoint still said commit: a fresh-session
trial told to resume from it would have redone the work (n=3 trials, 1 miss [M]). 6
of 57 compactions followed a commit the checkpoint predates, 2 of 43 the week before
(p=0.46, no shown change) [M]. It stays out of checkpoint_due(), which would arm the
gate, Stop and PreCompact layers on every commit.

Added 2026-12-13 (Bill asked to enforce checkpoint quality): COMPLETENESS. Only 13 of
43 re-injected checkpoints had all eight sections in the week from 12-06 ("disproven"
missing in 27) [M, scorecard.py recovery]. "Written in time" now also means: a '## '
heading for each of SECTIONS, and at most CKPT_MAX chars (gaps_of). checkpoint_due()
treats an incomplete one as not written, so layers 1-4 enforce it. A Write/Edit of the
checkpoint that leaves it incomplete gets a PostToolUse note even below the due line,
and the compaction handler WARNs (R8) when one was re-injected incomplete.
Re-reads after compaction are deliberately NOT gated. Over 11-29..12-13 [M,
C:/sandbox/token_replay/reread_classes_1213.py] the reads after a compaction of files
read before it were: the checkpoint itself 23 (31K chars, 19 then edited - the Edit tool
needs the Read), re-read then edited 96 (292K), re-read for content 148 (889K, 758K of it
already ranged). A deny costs one more call that re-reads ~100K of cached context, more
than the median re-read it saves; the content-only reads are work the summary dropped.
Fewer compactions (/clear at a task boundary) and complete checkpoints are the lever.

Escape if the checkpoint cannot be written: the turn can still end (layer 3
blocks once), and Bill's /compact is never blocked.

SUPERSEDED 2026-10-04 (R13) - the reasoning below was wrong in its premise:
  "NO PreCompact AND NO PostCompact HOOK, on purpose. A missing script makes
  python exit 2, and exit 2 on PreCompact blocks the compaction - at the context
  limit the request then fails (hooks.md, PreCompact)."
hooks.md, PreCompact, read 2026-10-04: a blocked PROACTIVE auto-compaction is
skipped and the conversation continues; only a block while recovering from a
context-limit error fails the request. The missing-script hazard is real, and
for PreToolUse too (exit 2 there denies the tool). So settings.json runs layers
2 and 4 through a `python -c` launcher that exits 0 when this file is absent.
Still true: the checkpoint's age when the SessionStart handler runs is its age
at the compaction, and the summary PostCompact would save is already in the
transcript (isCompactSummary record) - so there is still no PostCompact hook.
"""

import json
import os
import re
import sys
import time
from datetime import datetime

IDLE_MIN = 60
MIN_CONTEXT = 150_000
# The task-end nudge line, not MIN_CONTEXT. Basis [D]: carrying on costs ~0.1 x
# C_irrelevant per call (cache reads); a fresh start [D] ~2 x (40K floor + re-read R)
# once, so break-even N* = 20(F+R)/C. At 80K, C ~ 40K and N* ~ 20-25 calls, about
# one median task (calls/session median 41 [M, 14 d]). Not measured on a task.
NUDGE_MIN = 80_000
TAIL_BYTES = 4 << 20
STATE_DIR = os.environ.get("CONTEXT_HYGIENE_STATE") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), ".state"
)
STATE = os.path.join(STATE_DIR, "context_hygiene.json")
ARM = os.path.join(STATE_DIR, "arm_test")
# (?![\w.-]): not `git commit-graph`, `git commit-tree`, `pushd`, `commit.diff`.
# \s before the verb: not `> /c/x/commit`. Until 2026-11-01 these read \b and (?![\w-]),
# and the commit nudge's first real firing said a commit had succeeded on `git diff -U0 >
# .../commit.diff`. Over 2,168 real commands [M, 10-26 to 11-02]: 75 matches became 68,
# 0 real commits lost, 2 false ones left (an echo label, a heredoc in a test).
TASK_END = re.compile(r"\bgit\b[^\n|;&]*\s(?:commit|push)(?![\w.-])")
SHELLS = ("Bash", "PowerShell")
# Auto-compaction fires at the window minus TRIGGER_GAP. Smallest preTokens of an
# auto compaction [M]: 166,234 at a 200K window (n=101, 09-23..10-04) and 367,328
# at 400K (n=4, 09-16..09-23) - a fixed gap of 32.7-33.8K, not a ratio.
TRIGGER_GAP = 34_000
# Due line, trigger - 40K. The last 40K before an auto compaction held 9 calls at
# p10, 16 median [M, n=101]; in-time writes took at most 6 calls after a nudge [M,
# n=102]. Replaces NUDGE_AT = 0.80 (160K), which left a median of 2 calls.
DUE_BEFORE = 40_000
# Gate line, trigger - 20K. 2 of 3,145 calls at 100-169K grew the context by more
# than 20K [M, 09-23..10-04]: those jump the gate, and the PreCompact block holds.
GATE_BEFORE = 20_000
# The PreCompact block gives way here, so a checkpoint that never gets written
# cannot hold the context open without bound. A design bound, not a measurement:
# far below the 939K this model has run at [M], so the block is never the one at
# the real context limit, where it would fail the request (hooks.md, PreCompact).
CEILING_AFTER = 90_000
CKPT_TOOLS = ("Write", "Edit", "MultiEdit", "Read")
WRITE_TOOLS = CKPT_TOOLS[:3]  # the ones that leave the checkpoint changed
SMALL_TAIL = 256 << 10  # per-tool-call read; falls back to TAIL_BYTES
# additionalContext over 10,000 chars is replaced by a file path and a 2,000-char
# preview [S: code.claude.com/docs/en/hooks.md, "Add context for Claude"]. The
# rest of the budget is the WARN and audit lines around the checkpoint.
CKPT_MAX = 8000
# R20's eight sections, matched the way the scorer matches them (scorecard.py
# sections(): a "## " heading that contains the substring, any case).
# test_hygiene.py asserts this tuple equals scorecard.SECTIONS (R10).
SECTIONS = (
    "goal",
    "verdict",
    "figures",
    "decision",
    "disproven",
    "open question",
    "next",
    "files touched",
)
_CLAUDE = os.path.join(os.path.expanduser("~"), ".claude")
CKPT_DIR = os.environ.get("CONTEXT_HYGIENE_CHECKPOINTS") or os.path.join(
    _CLAUDE, "checkpoints"
)
LOG = os.path.join(CKPT_DIR, "compactions.log")
GATE_LOG = os.path.join(CKPT_DIR, "gate.log")  # now, session, event, ctx, window
SETTINGS = os.environ.get("CONTEXT_HYGIENE_SETTINGS") or os.path.join(
    _CLAUDE, "settings.json"
)


def tail_records(path, nbytes=TAIL_BYTES):
    """Transcript records from the last nbytes, oldest first."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - nbytes))
        lines = f.read().split(b"\n")
    if size > nbytes:
        lines = lines[1:]  # first line is partial
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def epoch(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def is_boundary(r):
    return r.get("type") == "system" and r.get("subtype") == "compact_boundary"


def ctx_of(r):
    """Context tokens of a main-thread response record, else None."""
    m = r.get("message") or {}
    u = m.get("usage")
    if (
        r.get("type") == "assistant"
        and u
        and not r.get("isSidechain")
        and m.get("model") != "<synthetic>"
    ):
        return (
            u.get("input_tokens", 0)
            + u.get("cache_read_input_tokens", 0)
            + u.get("cache_creation_input_tokens", 0)
        )
    return None


def last_context(recs):
    """(tokens, epoch) of the newest main-thread response, or None.

    None also when a compaction follows it: the old size no longer applies.
    """
    resp = segment_responses(recs)
    return (resp[-1][1], resp[-1][0]) if resp else None


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    week = time.time() - 7 * 86400
    state = {k: v for k, v in state.items() if v > week}
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f)


def on_prompt(inp):
    ctx = last_context(tail_records(inp["transcript_path"]))
    if not ctx:
        return None
    tokens, last = ctx
    armed = os.path.exists(ARM)
    idle = time.time() - last
    if tokens < MIN_CONTEXT or (idle < IDLE_MIN * 60 and not armed):
        return None
    state = load_state()
    sid = inp.get("session_id", "")
    if state.get(sid, 0) > last:
        return None  # already paused once for this idle spell: the resend goes
    state[sid] = time.time()
    save_state(state)
    if armed:
        os.remove(ARM)
    h, m = divmod(int(idle // 60), 60)
    return {
        "decision": "block",
        "reason": (
            "Paused once (context_hygiene): idle %s%d min, carrying %dK tokens. "
            "The prompt cache has expired, so this prompt would re-cache all %dK. "
            "New task? Send it in a new conversation - the work is in the "
            "commits, CHANGELOG and memory. Same task? Send it again to continue here."
            % ("%d h " % h if h else "", m, tokens // 1000, tokens // 1000)
        ),
    }


def task_end_this_turn(recs):
    """True if a git commit or push succeeded after the newest real user prompt."""
    start = 0
    for i in range(len(recs) - 1, -1, -1):
        r = recs[i]
        c = (r.get("message") or {}).get("content")
        if (
            r.get("type") == "user"
            and not r.get("isMeta")
            and (
                isinstance(c, str)
                or any(b.get("type") == "text" for b in c or [] if isinstance(b, dict))
            )
        ):
            start = i
            break
    pushes, ok = set(), False
    for r in recs[start:]:
        for b in (r.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if (
                b.get("type") == "tool_use"
                and b.get("name") in SHELLS
                and TASK_END.search(str((b.get("input") or {}).get("command", "")))
            ):
                pushes.add(b["id"])
            elif (
                b.get("type") == "tool_result"
                and b.get("tool_use_id") in pushes
                and not b.get("is_error")
            ):
                ok = True
    return ok


def on_stop(inp):
    if inp.get("stop_hook_active"):
        return None
    d = checkpoint_due(inp)
    if d:
        gate_log(inp, "stop-block", d)
        return {
            "decision": "block",
            "reason": "R20 CHECKPOINT DUE before this turn ends (context_hygiene): %s"
            % due_text(d),
        }
    recs = tail_records(inp["transcript_path"])
    ctx = last_context(recs)
    if not ctx or ctx[0] < NUDGE_MIN or not task_end_this_turn(recs):
        return None
    return {
        "systemMessage": (
            "Committed or pushed, and this session carries %dK tokens. If the next "
            "request is a new task, start a new conversation - the work is in the "
            "commits. (context_hygiene)" % (ctx[0] // 1000)
        )
    }


def parse_tokens(v):
    """200000, "200000", "200k", "1m" -> int."""
    s = str(v).strip().lower()
    mult = {"k": 1000, "m": 1000000}.get(s[-1:], 1)
    return int(float(s[:-1] if mult > 1 else s) * mult)


def window():
    """The auto-compact window in tokens, or None when it cannot be read.

    The env var first, then settings.json, which `/autocompact` writes (Bill's
    `/autocompact 200K` landed there on 2026-09-23). Read, never copied, so a
    later /autocompact moves the nudge with it (R10).
    """
    try:
        v = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
        if not v:
            with open(SETTINGS, encoding="utf-8") as f:
                v = json.load(f).get("autoCompactWindow")
        return parse_tokens(v) if v else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def checkpoint_path(sid):
    return os.path.join(CKPT_DIR, re.sub(r"[^\w.-]", "_", sid or "unknown") + ".md")


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def hhmm(t):
    return datetime.fromtimestamp(t).strftime("%H:%M")


def stamp(t):
    return datetime.fromtimestamp(t).isoformat(timespec="seconds") if t else "-"


def segment_responses(recs):
    """[(epoch, tokens)] of main-thread responses after the newest compaction in recs.

    By timestamp, never by file order: at a /compact on 2026-09-23 Claude Code
    re-appended 117 earlier records (same uuids) after newer ones [M, n=1]. So
    the newest compaction is the latest-stamped one, and exact copies merge.
    """
    floor = max((epoch(r["timestamp"]) for r in recs if is_boundary(r)), default=0.0)
    out = set()
    for r in recs:
        n = ctx_of(r)
        if n is not None:
            t = epoch(r["timestamp"])
            if t > floor:
                out.add((t, n))
    return sorted(out)


def run_start(resp, thr):
    """Epoch of the first response in the newest unbroken run at >= thr, else None."""
    t = None
    for when, n in reversed(resp):
        if n < thr:
            break
        t = when
    return t


def lines(win):
    """(due, gate, ceiling) in tokens for an auto-compact window."""
    trigger = win - TRIGGER_GAP
    return trigger - DUE_BEFORE, trigger - GATE_BEFORE, trigger + CEILING_AFTER


def context_now(path):
    return last_context(tail_records(path, SMALL_TAIL)) or last_context(
        tail_records(path)
    )


def gaps_of(body):
    """[] for a complete checkpoint body, else what is wrong: missing sections, size."""
    heads = [h.lower() for h in re.findall(r"^## (.*)$", body, flags=re.M)]
    out = []
    miss = [s for s in SECTIONS if not any(s in h for h in heads)]
    if miss:
        out.append("no '## ' heading for: " + ", ".join(miss))
    if len(body) > CKPT_MAX:
        out.append("%d chars, over the %d cap" % (len(body), CKPT_MAX))
    return out


def ckpt_gaps(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return gaps_of(f.read())
    except OSError:
        return []  # existence is judged by the callers


GAP_HINT = "(a heading with nothing under it says so: write 'none')"


def checkpoint_due(inp):
    """The one definition of an overdue R20 checkpoint, for all four layers.

    None, or a dict, when the main thread's context is at or past the due line
    and the checkpoint was not written since the context crossed it.
    """
    if inp.get("agent_id"):
        return None  # a subagent: its context is not the one that compacts
    win = window()
    if not win:
        return None
    due, gate, ceiling = lines(win)
    path = inp["transcript_path"]
    ctx = context_now(path)
    if not ctx or ctx[0] < due:
        return None
    since = run_start(segment_responses(tail_records(path)), due)
    ck = checkpoint_path(inp.get("session_id"))
    written = mtime(ck)
    # 2026-12-13: written in time is not enough; an incomplete or oversize
    # checkpoint is overdue too, so all four layers enforce completeness.
    gaps = ckpt_gaps(ck) if written is not None else []
    in_time = written is not None and since is not None and written >= since
    if in_time and not gaps:
        return None
    if written is None:
        state = "does not exist yet"
    elif in_time:
        state = "is incomplete: %s %s" % ("; ".join(gaps), GAP_HINT)
    else:
        state = "was last written %s, before the context crossed that line at %s" % (
            hhmm(written),
            hhmm(since) if since else "?",
        )
        if gaps:
            state += ", and is incomplete: %s %s" % ("; ".join(gaps), GAP_HINT)
    return dict(
        ctx=ctx[0], win=win, due=due, gate=gate, ceiling=ceiling, ck=ck, state=state
    )


def due_text(d):
    return (
        "context %dK has passed the %dK due line (auto-compaction fires near %dK), "
        "and %s %s. Write it now, under %d chars, one '## ' heading each: goal / "
        "verdicts verbatim / tagged figures / decisions + why / disproven theories / "
        "open questions to Bill / next step / files touched."
        % (
            d["ctx"] // 1000,
            d["due"] // 1000,
            (d["win"] - TRIGGER_GAP) // 1000,
            d["ck"],
            d["state"],
            CKPT_MAX,
        )
    )


def gate_log(inp, event, d):
    log_line(
        stamp(time.time()),
        inp.get("session_id", ""),
        event,
        d["ctx"],
        d["win"],
        to=GATE_LOG,
    )


def commit_behind(inp):
    """None, or a dict, when this tool call was a commit or push past the due line.

    Once per commit, no state. The last git step of a sequence always gets it, and
    in-time R20 writes took at most 6 calls [M, n=102], so a repeat buys little. Below
    the due line the next crossing makes the checkpoint overdue anyway. PostToolUse
    runs only after a tool succeeds [S: hooks.md, read 2026-11-01], so a failed commit
    never reaches this. Replay of the week to 11-02 [M, 7 sessions]: 11 episodes, 4 of
    them ending in a compaction with the checkpoint still behind.
    """
    cmd = str((inp.get("tool_input") or {}).get("command", ""))
    if (
        inp.get("agent_id")
        or inp.get("tool_name") not in SHELLS
        or not TASK_END.search(cmd)
        # a checkpoint written from the shell may quote a commit line
        or ".claude/checkpoints" in cmd.replace("\\", "/")
    ):
        return None
    win = window()
    if not win:
        return None
    ctx = context_now(inp["transcript_path"])
    if not ctx or ctx[0] < lines(win)[0]:
        return None
    return dict(ctx=ctx[0], win=win, ck=checkpoint_path(inp.get("session_id")))


def incomplete_write(inp):
    """Gaps of the checkpoint this tool call just wrote, or None. Fires below the
    due line too, so the fix lands while the content is still in context."""
    if inp.get("agent_id") or inp.get("tool_name") not in WRITE_TOOLS:
        return None
    ck = checkpoint_path(inp.get("session_id"))
    if not same_file((inp.get("tool_input") or {}).get("file_path"), ck):
        return None
    gaps = ckpt_gaps(ck)
    return (ck, gaps) if gaps else None


def on_tool(inp):
    d = checkpoint_due(inp)
    if not d:
        w = incomplete_write(inp)
        if w:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": (
                        "R20 CHECKPOINT INCOMPLETE (context_hygiene): %s %s %s. Past "
                        "the due line an incomplete checkpoint counts as not written."
                        % (w[0], "; ".join(w[1]), GAP_HINT)
                    ),
                }
            }
        b = commit_behind(inp)
        if not b:
            return None
        gate_log(inp, "commit-nudge", b)
        return {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": (
                    "R20 CHECKPOINT BEHIND (context_hygiene): a commit or push just "
                    "succeeded at context %dK (auto-compaction fires near %dK), and %s "
                    "predates it. Update its next step, verdicts and files touched now, "
                    "unless another commit or push is your very next step: a checkpoint "
                    "that lists finished work sends the next context back to redo it."
                    % (b["ctx"] // 1000, (b["win"] - TRIGGER_GAP) // 1000, b["ck"])
                ),
            }
        }
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": (
                "R20 CHECKPOINT DUE (context_hygiene): %s This repeats after each tool "
                "call until the file is written, and from %dK every other tool is denied."
                % (due_text(d), d["gate"] // 1000)
            ),
        }
    }


def same_file(a, b):
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(
            os.path.abspath(b)
        )
    except (TypeError, ValueError):
        return False


def on_pretool(inp):
    """Layer 2. Never denies the checkpoint's own Write/Edit/Read."""
    d = checkpoint_due(inp)
    if not d or d["ctx"] < d["gate"]:
        return None
    tool = inp.get("tool_name", "")
    if tool in CKPT_TOOLS and same_file(
        (inp.get("tool_input") or {}).get("file_path"), d["ck"]
    ):
        return None
    gate_log(inp, "pretooluse-deny", d)
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "R20 GATE (context_hygiene): %s held. Past the %dK gate line only "
                "Write/Edit/Read of the checkpoint run until it is written: %s Then retry."
                % (tool, d["gate"] // 1000, due_text(d))
            ),
        }
    }


def on_precompact(inp):
    """Layer 4. Auto only; gives way at the ceiling, logged either way."""
    if inp.get("trigger") != "auto":
        return None  # a manual /compact is Bill's call, never blocked
    d = checkpoint_due(inp)
    if not d:
        return None
    if d["ctx"] >= d["ceiling"]:
        gate_log(inp, "precompact-gave-way", d)
        return None
    gate_log(inp, "precompact-block", d)
    return {
        "decision": "block",
        "reason": (
            "R20 checkpoint overdue (context_hygiene): auto-compaction held at %dK "
            "until %s is written; it gives way at %dK."
            % (d["ctx"] // 1000, d["ck"], d["ceiling"] // 1000)
        ),
    }


def scan(path):
    """Whole transcript -> (boundaries, responses, audits), sorted by time.

    boundaries [epoch], responses [(epoch, tokens)], audits [(epoch, text)] of
    the SessionStart audit context. Lines are pre-filtered by substring; records
    are then classified by their own fields, because a response that merely
    quotes those strings is still a response. Sorted and de-duplicated because
    file order is not time order (see segment_responses).
    """
    bnd, resp, aud = [], [], []
    with open(path, "rb") as f:
        for line in f:
            if (
                b"compact_boundary" not in line
                and b'"usage"' not in line
                and b"hook_additional_context" not in line
            ):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            a = r.get("attachment") or {}
            if is_boundary(r):
                bnd.append(epoch(r["timestamp"]))
            elif (
                r.get("type") == "attachment"
                and a.get("type") == "hook_additional_context"
            ):
                c = a.get("content")
                for s in c if isinstance(c, list) else [c]:
                    if isinstance(s, str) and s.startswith("HA CONFIG AUDIT"):
                        aud.append((epoch(r["timestamp"]), s))
            else:
                n = ctx_of(r)
                if n is not None:
                    resp.append((epoch(r["timestamp"]), n))
    return sorted(set(bnd)), sorted(set(resp)), sorted(set(aud))


def log_line(*fields, to=LOG):
    try:
        os.makedirs(CKPT_DIR, exist_ok=True)
        with open(to, "a", encoding="utf-8") as f:
            f.write("\t".join(str(x) for x in fields) + "\n")
    except OSError:
        pass


def on_compact(inp):
    """LOG columns: now, session, window, ref, written, status, chars.

    The compaction's trigger and size are in its compact_boundary record, which
    scoring joins by session and time; they are not copied here (R10). The first
    line, 2026-09-23T10:22:48, predates that and has trigger "?" and preTokens
    None after the session column: that record was not on disk yet.
    """
    if inp.get("source") != "compact":
        return None
    now = time.time()
    sid = inp.get("session_id", "")
    bnd, resp, aud = scan(inp["transcript_path"])
    # Is this compaction's boundary on disk yet? On a /compact on 2026-09-23 it
    # was not: it is flushed in one batch with this hook's own output [M, n=1].
    # So the else branch is the usual one; the first stays for any compaction
    # that differs. The newest boundary is this one only if no response followed.
    if bnd and not any(t > bnd[-1] for t, _ in resp):
        this, start = bnd[-1], (bnd[-2] if len(bnd) > 1 else 0.0)
    else:
        this, start = now, (bnd[-1] if bnd else 0.0)
    seg = [(t, n) for t, n in resp if start < t <= this]
    win = window()
    since = run_start(seg, lines(win)[0]) if win else None
    ref = since or (seg[0][0] if seg else start)
    ck = checkpoint_path(sid)
    written = mtime(ck)
    status = "missing" if written is None else "fresh" if written >= ref else "stale"
    body = ""
    if written is not None:
        with open(ck, encoding="utf-8", errors="replace") as f:
            body = f.read()
    parts = []
    if status == "missing":
        parts.append(
            "WARN (R8, context_hygiene): no R20 checkpoint existed at this compaction "
            "(%s). Everything before it survives only in the summary. Say so in your "
            "next message, and re-verify any verdict, figure or open question from "
            "before the compaction before relying on it." % ck
        )
    elif status == "stale":
        parts.append(
            "WARN (R8, context_hygiene): the R20 checkpoint was STALE at this "
            "compaction - written %s, before %s %s. Work after that survives only in "
            "the summary. Say so in your next message, and re-verify verdicts from "
            "that span before relying on them."
            % (
                hhmm(written),
                "the context crossed the %dK due line at" % (lines(win)[0] // 1000)
                if since
                else "this stretch of the session began at",
                hhmm(ref),
            )
        )
    if status != "fresh" and win and seg and seg[-1][1] >= lines(win)[2]:
        parts.append(
            "WARN (R8, context_hygiene): the PreCompact gate gave way - the context "
            "reached %dK, its %dK ceiling, with the checkpoint still overdue."
            % (seg[-1][1] // 1000, lines(win)[2] // 1000)
        )
    if not win:
        parts.append(
            "WARN (R8, context_hygiene): autoCompactWindow could not be read "
            "from %s, so staleness was judged from the start of the stretch "
            "and the pre-compaction nudge and gates cannot fire." % SETTINGS
        )
    miss = [g for g in gaps_of(body) if g.startswith("no ")] if body else []
    if miss:
        parts.append(
            "WARN (R8, context_hygiene): the checkpoint was incomplete at this "
            "compaction - %s. Whatever those sections held survives only in the "
            "summary; fill them before relying on it." % miss[0]
        )
    if len(body) > CKPT_MAX:
        parts.append(
            "WARN (R8, context_hygiene): the checkpoint is %d chars; only the "
            "first %d follow, because hook context over 10,000 chars is replaced "
            "by a preview. Trim it." % (len(body), CKPT_MAX)
        )
    if body:
        parts.append(
            "R20 CHECKPOINT %s, re-injected verbatim after a compaction. Written %s. "
            "Its verdicts are quoted, not paraphrased - prefer them to the summary's "
            "wording. Update it at the next milestone.\n---\n%s\n---"
            % (ck, hhmm(written), body[:CKPT_MAX])
        )
    if aud:
        try:
            from ha_audit_gate import verdict_line  # one definition (R10)

            v = verdict_line(aud[-1][1])
        except Exception as e:
            v = "(could not parse it: %s)" % e
        parts.append(
            "Session-start audit verdict, %s - a baseline for 'WARN count must "
            "not increase', not a current result: %s" % (stamp(aud[-1][0]), v)
        )
    else:
        parts.append(
            "WARN (R8, context_hygiene): no session-start audit verdict in this "
            "transcript - run ha_audit.py before claiming a WARN count did not "
            "increase."
        )
    log_line(
        stamp(now),
        sid,
        win,
        stamp(ref),
        stamp(written),
        status,
        len(body),
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "\n\n".join(parts),
        }
    }


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        inp = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        out = {
            "userpromptsubmit": on_prompt,
            "stop": on_stop,
            "posttooluse": on_tool,
            "pretooluse": on_pretool,
            "precompact": on_precompact,
            "sessionstart": on_compact,
        }[mode](inp)
        if out:
            print(json.dumps(out))
    except Exception as e:
        if mode == "sessionstart":  # R8: a re-injection that did not happen must say so
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "SessionStart",
                            "additionalContext": (
                                "WARN (R8, context_hygiene): the compaction handler failed (%s: %s), "
                                "so no checkpoint was re-injected. Read it yourself from %s."
                                % (type(e).__name__, e, CKPT_DIR)
                            ),
                        }
                    }
                )
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
