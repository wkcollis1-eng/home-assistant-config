"""Two-direction tests for context_hygiene.py: every case that should fire, and
every near miss that must stay silent."""

import json
import os
import subprocess
import sys
import tempfile
import time
import glob
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.environ.get("HYGIENE_HOOK") or os.path.join(
    HERE, "context_hygiene.py"
)  # mutation runs
TMP = tempfile.mkdtemp(prefix="hyg_")
STATE = os.path.join(TMP, "state")
CK = os.path.join(TMP, "ck")
SET = os.path.join(TMP, "settings.json")
with open(SET, "w", encoding="utf-8") as f:
    json.dump({"autoCompactWindow": 200000}, f)
fails = 0


def iso(ago_s):
    return (
        datetime.fromtimestamp(time.time() - ago_s, timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


def asst(ago, ctx, content=None, side=False):
    return {
        "type": "assistant",
        "timestamp": iso(ago),
        "isSidechain": side,
        "message": {
            "model": "claude-opus-5",
            "content": content or [{"type": "text", "text": "ok"}],
            "usage": {
                "input_tokens": 2,
                "cache_read_input_tokens": ctx - 1002,
                "cache_creation_input_tokens": 1000,
            },
        },
    }


def user(text, ago=0):
    return {"type": "user", "timestamp": iso(ago), "message": {"content": text}}


def result(tid, err=False, ago=0):
    return {
        "type": "user",
        "timestamp": iso(ago),
        "message": {
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tid,
                    "is_error": err,
                    "content": "done",
                }
            ]
        },
    }


def push_call(
    tid,
    cmd="cd /h && git add a && git commit -m x && git push",
    name="Bash",
    ago=0,
    ctx=480_000,
):
    return asst(
        ago,
        ctx,
        [{"type": "tool_use", "id": tid, "name": name, "input": {"command": cmd}}],
    )


def run(mode, recs, sid="s1", raw=None, extra=None, env_extra=None, argv=None):
    p = os.path.join(TMP, "t.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in recs) + "\n")
    stdin = (
        raw
        if raw is not None
        else json.dumps(
            dict(
                {"session_id": sid, "transcript_path": p, "stop_hook_active": False},
                **(extra or {}),
            )
        )
    )
    env = dict(
        os.environ,
        CONTEXT_HYGIENE_STATE=STATE,
        CONTEXT_HYGIENE_CHECKPOINTS=CK,
        CONTEXT_HYGIENE_SETTINGS=SET,
    )
    env.pop("CLAUDE_CODE_AUTO_COMPACT_WINDOW", None)
    env.update(env_extra or {})
    cp = subprocess.run(
        argv or [sys.executable, HOOK, mode],
        input=stdin.encode(),
        capture_output=True,
        env=env,
        timeout=30,
    )
    assert cp.returncode == 0, cp
    return json.loads(cp.stdout) if cp.stdout.strip() else None


def text(got):
    h = (got or {}).get("hookSpecificOutput") or {}
    return (
        h.get("additionalContext")
        or h.get("permissionDecisionReason")
        or (got or {}).get("reason")
        or (got or {}).get("systemMessage")
        or ""
    )


def check(name, got, want, has=(), lacks=()):
    """want: None/block/deny/message/context; has/lacks: substrings of the context or reason."""
    global fails
    kind = (
        None
        if got is None
        else (
            "block"
            if got.get("decision") == "block"
            else "deny"
            if (got.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"
            else "message"
            if "systemMessage" in got
            else "context"
            if "hookSpecificOutput" in got
            else "other"
        )
    )
    t = text(got)
    ok = kind == want and all(s in t for s in has) and not any(s in t for s in lacks)
    fails += not ok
    print(
        f"  {'PASS' if ok else 'FAIL'}  {name}: want {want}, got {kind}"
        + ("" if ok else f"  {got}")
    )


# 2026-12-13: a checkpoint counts as written only with all eight '## ' sections, so
# the default fixture is a complete one (was "GOAL: x\nVERDICT: ...", no headings).
FULL = (
    "## Goal\nx\n## Verdicts verbatim\nVERDICT: PASS (parse-clean) - validate_ha.py --strict\n"
    "## Tagged figures\nnone\n## Decisions + why\nnone\n## Disproven theories\nnone\n"
    "## Open questions to Bill\nnone\n## Next step\nx\n## Files touched\nnone\n"
)


def ckpt(
    sid,
    ago=None,
    body=FULL,
):
    """Write the session's checkpoint with mtime `ago` seconds back; ago=None removes it."""
    os.makedirs(CK, exist_ok=True)
    p = os.path.join(CK, sid + ".md")
    if ago is None:
        if os.path.exists(p):
            os.remove(p)
        return p
    with open(p, "w", encoding="utf-8") as f:
        f.write(body)
    t = time.time() - ago
    os.utime(p, (t, t))
    return p


H = 3600
print("userpromptsubmit")
stale = [user("hi", 2 * H + 60), asst(2 * H, 480_000)]
check("idle 2h, 480K -> block", run("userpromptsubmit", stale), "block")
check("same idle spell, resend -> allow", run("userpromptsubmit", stale), None)
check(
    "other session, same shape -> block",
    run("userpromptsubmit", stale, sid="s2"),
    "block",
)
check(
    "idle 2h, 149K -> allow",
    run("userpromptsubmit", [asst(2 * H, 149_000)], sid="s3"),
    None,
)
check(
    "idle 2h, exactly 150K -> block",
    run("userpromptsubmit", [asst(2 * H, 150_000)], sid="s3b"),
    "block",
    has=("new conversation",),
    lacks=("/clear",),
)
check(
    "idle 59 min, 480K -> allow",
    run("userpromptsubmit", [asst(59 * 60, 480_000)], sid="s4"),
    None,
)
check(
    "idle 61 min, 480K -> block",
    run("userpromptsubmit", [asst(61 * 60, 480_000)], sid="s4b"),
    "block",
)
check(
    "compaction after last response -> allow",
    run(
        "userpromptsubmit",
        stale
        + [{"type": "system", "subtype": "compact_boundary", "timestamp": iso(60)}],
        sid="s5",
    ),
    None,
)
check(
    "fresh session (no responses) -> allow",
    run("userpromptsubmit", [user("hi")], sid="s6"),
    None,
)
check(
    "only a sidechain response is stale+big -> allow",
    run(
        "userpromptsubmit",
        [asst(10, 60_000), asst(2 * H, 480_000, side=True)],
        sid="s7",
    ),
    None,
)
# new idle spell: paused 5 h ago, work resumed (response 4 h ago is newer than the pause), idle again
with open(os.path.join(STATE, "context_hygiene.json"), encoding="utf-8") as f:
    st = json.load(f)
st["s8"] = st["s8b"] = time.time() - 5 * H
with open(os.path.join(STATE, "context_hygiene.json"), "w", encoding="utf-8") as f:
    json.dump(st, f)
check(
    "paused 5h ago, responses since, idle again -> block again",
    run("userpromptsubmit", [asst(6 * H, 480_000), asst(4 * H, 490_000)], sid="s8"),
    "block",
)
check(
    "paused 5h ago, NO response since -> allow",
    run("userpromptsubmit", [asst(6 * H, 480_000)], sid="s8b"),
    None,
)
os.makedirs(STATE, exist_ok=True)
open(os.path.join(STATE, "arm_test"), "w").close()
check(
    "armed, idle 5 min, 480K -> block",
    run("userpromptsubmit", [asst(300, 480_000)], sid="s9"),
    "block",
)
check(
    "arm file consumed",
    None if not os.path.exists(os.path.join(STATE, "arm_test")) else {"x": 1},
    None,
)
check(
    "armed test resend -> allow",
    run("userpromptsubmit", [asst(300, 480_000)], sid="s9"),
    None,
)
check("malformed stdin -> silent", run("userpromptsubmit", [], raw="{not json"), None)
check(
    "missing transcript -> silent",
    run(
        "userpromptsubmit",
        [],
        raw=json.dumps({"session_id": "x", "transcript_path": "Z:/nope.jsonl"}),
    ),
    None,
)
check("unknown mode -> silent", run("bogus", stale), None)

print("stop")
# Future mtime: s1's checkpoint is fresh for every fixture below, so these test
# the push nudge alone. The R20 Stop block (layer 3) has its own section.
ckpt("s1", -3600)
turn = [
    asst(600, 470_000),
    user("commit and push"),
    push_call("t1"),
    result("t1"),
    asst(0, 482_000),
]
check(
    "pushed OK this turn, 482K -> message",
    run("stop", turn),
    "message",
    has=("new conversation",),
    lacks=("/clear",),
)
check(
    "committed, no push, 482K -> message",
    run(
        "stop",
        [
            user("go"),
            push_call("c1", "git commit -m x"),
            result("c1"),
            asst(0, 482_000),
        ],
    ),
    "message",
)
check(
    "commit failed (is_error) -> silent",
    run(
        "stop",
        [
            user("go"),
            push_call("c2", "git commit -m x"),
            result("c2", err=True),
            asst(0, 482_000),
        ],
    ),
    None,
)
check(
    "'git commit-graph write' not a commit -> silent",
    run(
        "stop",
        [
            user("go"),
            push_call("c3", "git commit-graph write"),
            result("c3"),
            asst(0, 482_000),
        ],
    ),
    None,
)
check(
    "committed, exactly 80K -> message",
    run(
        "stop",
        [user("go"), push_call("c4", "git commit -m x"), result("c4"), asst(0, 80_000)],
    ),
    "message",
)
check(
    "committed, 79,999 -> silent",
    run(
        "stop",
        [user("go"), push_call("c5", "git commit -m x"), result("c5"), asst(0, 79_999)],
    ),
    None,
)
check(
    "PowerShell git -C push -> message",
    run(
        "stop",
        [
            user("go"),
            push_call("t2", "git -C H:/ push origin main", "PowerShell"),
            result("t2"),
            asst(0, 482_000),
        ],
    ),
    "message",
)
check(
    "push failed (is_error) -> silent",
    run(
        "stop", [user("go"), push_call("t3"), result("t3", err=True), asst(0, 482_000)]
    ),
    None,
)
check(
    "push result not written yet -> silent",
    run("stop", [user("go"), push_call("t4")]),
    None,
)
check(
    "no push this turn -> silent",
    run(
        "stop",
        [user("go"), push_call("t5", "git status"), result("t5"), asst(0, 482_000)],
    ),
    None,
)
check(
    "push in an EARLIER turn -> silent",
    run(
        "stop",
        [
            user("a"),
            push_call("t6"),
            result("t6"),
            asst(60, 470_000),
            user("b"),
            asst(0, 482_000),
        ],
    ),
    None,
)
check(
    "pushed, 79K -> silent",
    run(
        "stop",
        [user("go"), push_call("t7", ctx=79_000), result("t7"), asst(0, 79_000)],
    ),
    None,
)
check(
    "pushed, 100K -> message (was silent below 150K until 2026-10-26)",
    run(
        "stop",
        [user("go"), push_call("t7b", ctx=100_000), result("t7b"), asst(0, 100_000)],
    ),
    "message",
)
check(
    "stop_hook_active -> silent",
    run("stop", [], raw=json.dumps({"transcript_path": "x", "stop_hook_active": True})),
    None,
)
check(
    "'git pushd' not a push -> silent",
    run(
        "stop",
        [user("go"), push_call("t8", "echo git-pushd"), result("t8"), asst(0, 482_000)],
    ),
    None,
)


def bnd(ago, trigger="auto", pre=185_000):
    return {
        "type": "system",
        "subtype": "compact_boundary",
        "timestamp": iso(ago),
        "compactMetadata": {"trigger": trigger, "preTokens": pre},
    }


def audit(ago, verdict="0 FAIL, 0 WARN, 2 INFO", first=None):
    body = (
        "HA CONFIG AUDIT (ran automatically per CLAUDE.md SESSION PROTOCOL).\n\nINFO  x  y\n"
        + verdict
    )
    return {
        "type": "attachment",
        "timestamp": iso(ago),
        "attachment": {
            "type": "hook_additional_context",
            "hookEvent": "SessionStart",
            "content": ([first] if first else []) + [body],
        },
    }


PT = "posttooluse"
up = [
    asst(900, 150_000),
    asst(600, 165_000),
    asst(0, 170_000),
]  # crosses the 126K due line (200K - 34K - 40K) 900 s ago
print("posttooluse (window 200K from settings, due line at 126K)")
ckpt("p1")
check(
    "170K, no checkpoint -> nudge",
    run(PT, up, sid="p1"),
    "context",
    has=("does not exist", "p1.md"),
)
ckpt("p2", 300)
check("checkpoint written after the crossing -> silent", run(PT, up, sid="p2"), None)
ckpt("p3", 1200)
check(
    "checkpoint written before the crossing -> nudge",
    run(PT, up, sid="p3"),
    "context",
    has=("before the context crossed",),
)
check(
    "125,999 -> silent", run(PT, [asst(600, 120_000), asst(0, 125_999)], sid="p4"), None
)
check(
    "exactly 126,000 -> nudge",
    run(PT, [asst(600, 120_000), asst(0, 126_000)], sid="p5"),
    "context",
)
check(
    "inside a subagent (agent_id) -> silent",
    run(PT, up, sid="p1", extra={"agent_id": "a1"}),
    None,
)
check(
    "settings unreadable, no env -> silent",
    run(
        PT,
        up,
        sid="p1",
        env_extra={"CONTEXT_HYGIENE_SETTINGS": os.path.join(TMP, "none.json")},
    ),
    None,
)
check(
    "env 250k beats settings (line 200K) -> silent",
    run(PT, up, sid="p1", env_extra={"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "250k"}),
    None,
)
check(
    "env 150k beats settings (line 120K) -> nudge",
    run(PT, up, sid="p1", env_extra={"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "150k"}),
    "context",
)
check(
    "compaction after the last response -> silent",
    run(PT, up[:2] + [asst(60, 170_000), bnd(10)], sid="p1"),
    None,
)
two = [
    asst(3000, 190_000),
    bnd(2500),
    asst(2400, 60_000),
    asst(300, 165_000),
    asst(0, 170_000),
]
ckpt("p10", 600)
check(
    "written after the OLD crossing, before the new one -> nudge",
    run(PT, two, sid="p10"),
    "context",
)
ckpt("p10", 100)
check("written after the new crossing -> silent", run(PT, two, sid="p10"), None)
dip = [asst(1200, 170_000), asst(900, 120_000), asst(300, 165_000), asst(0, 170_000)]
ckpt("p12", 600)
check(
    "dip below the line restarts the run -> nudge", run(PT, dip, sid="p12"), "context"
)
big = up + [
    {
        "type": "user",
        "timestamp": iso(0),
        "message": {
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "x",
                    "content": "z" * (300 << 10),
                }
            ]
        },
    }
]
check(
    "last response hidden behind a 300 KB result -> nudge",
    run(PT, big, sid="p1"),
    "context",
)
# File order is not time order: on 2026-09-23 a /compact re-appended 117
# earlier records (same uuids) after newer ones. Copies below are the same dicts.
a0 = asst(3000, 60_000)
dup = [a0] + up + [a0]
ckpt("p13")
check(
    "old records re-appended at the tail, 170K, no checkpoint -> nudge",
    run(PT, dup, sid="p13"),
    "context",
    has=("context 170K",),
)
ckpt("p13", 300)
check(
    "  ...written after the crossing -> silent",
    run(PT, dup, sid="p13"),
    None,
)
ob = bnd(4000)
oldb = [asst(4500, 190_000), ob, asst(3000, 60_000), asst(600, 165_000)]
oldb += [asst(0, 170_000), ob]
ckpt("p14")
check(
    "an old compaction record re-appended at the tail -> still nudges",
    run(PT, oldb, sid="p14"),
    "context",
)
ob5 = bnd(5000)
newer = [ob5, asst(900, 165_000), asst(300, 170_000), bnd(100), ob5]
check(
    "an old compaction record re-appended after a newer one -> newer counts, silent",
    run(PT, newer, sid="p14"),
    None,
)
check("malformed stdin -> silent", run(PT, [], raw="{not json"), None)


# R20 gates, 2026-10-04. Window 200K -> trigger 166K, due 126K, gate 146K, ceiling 256K.
def gate_rows(event=None):
    try:
        with open(os.path.join(CK, "gate.log"), encoding="utf-8") as f:
            rows = [ln.split("\t") for ln in f.read().splitlines()]
    except OSError:
        return []
    return [r for r in rows if event is None or r[2] == event]


def tool(name, path=None, cmd="ls"):
    return {
        "tool_name": name,
        "tool_input": {"file_path": path} if path is not None else {"command": cmd},
    }


PRE = "pretooluse"
hot = [
    asst(900, 130_000),
    asst(600, 150_000),
    asst(0, 170_000),
]  # due crossed 900 s ago
print("pretooluse (layer 2: gate line 146K)")
g1 = ckpt("g1")
check(
    "170K, no checkpoint, Bash -> deny",
    run(PRE, hot, sid="g1", extra=tool("Bash")),
    "deny",
    has=("Bash held", "does not exist", "g1.md"),
)
check(
    "  ...Write of the checkpoint -> allow",
    run(PRE, hot, sid="g1", extra=tool("Write", g1)),
    None,
)
check(
    "  ...same path, forward slashes, upper case -> allow",
    run(PRE, hot, sid="g1", extra=tool("Write", g1.replace("\\", "/").upper())),
    None,
)
check(
    "  ...Edit of the checkpoint -> allow",
    run(PRE, hot, sid="g1", extra=tool("Edit", g1)),
    None,
)
check(
    "  ...Read of the checkpoint -> allow",
    run(PRE, hot, sid="g1", extra=tool("Read", g1)),
    None,
)
check(
    "  ...Write of another file -> deny",
    run(PRE, hot, sid="g1", extra=tool("Write", os.path.join(CK, "other.md"))),
    "deny",
)
check(
    "  ...Read of another session's checkpoint -> deny",
    run(PRE, hot, sid="g1", extra=tool("Read", os.path.join(CK, "g2.md"))),
    "deny",
)
check(
    "  ...Bash that writes the checkpoint -> deny",
    run(PRE, hot, sid="g1", extra=tool("Bash", cmd="echo x > " + g1)),
    "deny",
)
check(
    "  ...Write with no tool_input -> deny",
    run(PRE, hot, sid="g1", extra={"tool_name": "Write"}),
    "deny",
)
ckpt("g1", 300)
check(
    "written after the due-line crossing -> allow",
    run(PRE, hot, sid="g1", extra=tool("Bash")),
    None,
)
ckpt("g1", 1200)
check(
    "written before the crossing -> deny",
    run(PRE, hot, sid="g1", extra=tool("Bash")),
    "deny",
    has=("before the context crossed",),
)
check(
    "145,999 (past due, short of the gate) -> allow",
    run(PRE, [asst(600, 130_000), asst(0, 145_999)], sid="g1", extra=tool("Bash")),
    None,
)
check(
    "exactly 146,000 -> deny",
    run(PRE, [asst(600, 130_000), asst(0, 146_000)], sid="g1", extra=tool("Bash")),
    "deny",
)
check(
    "inside a subagent (agent_id) -> allow",
    run(PRE, hot, sid="g1", extra=dict(tool("Bash"), agent_id="a1")),
    None,
)
check(
    "settings unreadable, no env -> allow",
    run(
        PRE,
        hot,
        sid="g1",
        extra=tool("Bash"),
        env_extra={"CONTEXT_HYGIENE_SETTINGS": os.path.join(TMP, "none.json")},
    ),
    None,
)
check(
    "compaction after the last response -> allow",
    run(PRE, hot[:2] + [asst(60, 170_000), bnd(10)], sid="g1", extra=tool("Bash")),
    None,
)
check("malformed stdin -> allow", run(PRE, [], raw="{not json"), None)
nd = gate_rows("pretooluse-deny")
check(
    "every deny logged to gate.log, 5 columns",
    None
    if len(nd) == 7 and all(len(r) == 5 for r in gate_rows())
    else {"denies": len(nd)},
    None,
)

print("posttooluse after a commit (2026-11-01: a nudge, never a gate)")
GIT = "git -C /h commit -m x"
ckpt("c1", 300)  # written after the 126K crossing, so checkpoint_due() is quiet
check(
    "fresh checkpoint, commit -> behind nudge",
    run(PT, up, sid="c1", extra=tool("Bash", cmd=GIT)),
    "context",
    has=("R20 CHECKPOINT BEHIND", "c1.md", "170K", "166K"),
)
for label, extra in (
    ("push", tool("Bash", cmd="git push origin master")),
    ("PowerShell commit", tool("PowerShell", cmd=GIT)),
    ("push then a semicolon", tool("Bash", cmd="git push; echo done")),
):
    check(
        label + " -> behind nudge",
        run(PT, up, sid="c1", extra=extra),
        "context",
        has=("R20 CHECKPOINT BEHIND",),
    )
for label, extra in (
    ("other git command", tool("Bash", cmd="git status")),
    ("git commit-graph", tool("Bash", cmd="git commit-graph write")),
    ("git diff into commit.diff", tool("Bash", cmd="git diff -U0 > /c/x/commit.diff")),
    ("git diff into a path ending commit", tool("Bash", cmd="git diff > /c/x/commit")),
    ("git diff into push.txt", tool("Bash", cmd="git diff > push.txt")),
    ("commit text in another tool", tool("Write", cmd=GIT)),
    (
        "checkpoint heredoc quoting a commit",
        tool("Bash", cmd="cat > ~/.claude/checkpoints/c1.md <<EOF\ngit commit\nEOF"),
    ),
    (
        "checkpoint write with a Windows path",
        tool("Bash", cmd=r"copy x C:\Users\b\.claude\checkpoints\c1.md & git commit"),
    ),
    ("subagent commit", dict(tool("Bash", cmd=GIT), agent_id="a1")),
):
    check(label + " -> silent", run(PT, up, sid="c1", extra=extra), None)
check(
    "commit, settings unreadable -> silent",
    run(
        PT,
        up,
        sid="c1",
        extra=tool("Bash", cmd=GIT),
        env_extra={"CONTEXT_HYGIENE_SETTINGS": os.path.join(TMP, "none.json")},
    ),
    None,
)
ckpt("c2", 100)
check(
    "commit at 125,999 -> silent",
    run(
        PT,
        [asst(900, 120_000), asst(0, 125_999)],
        sid="c2",
        extra=tool("Bash", cmd=GIT),
    ),
    None,
)
check(
    "commit at exactly 126,000 -> behind nudge",
    run(
        PT,
        [asst(900, 120_000), asst(300, 126_000), asst(0, 126_000)],
        sid="c2",
        extra=tool("Bash", cmd=GIT),
    ),
    "context",
    has=("R20 CHECKPOINT BEHIND",),
)
ckpt("c3", 1200)
check(
    "checkpoint already overdue, commit -> the due nudge alone",
    run(PT, up, sid="c3", extra=tool("Bash", cmd=GIT)),
    "context",
    has=("R20 CHECKPOINT DUE",),
    lacks=("BEHIND",),
)
check(
    "a commit does not arm the gate",
    run(PRE, up, sid="c1", extra=tool("Bash", cmd=GIT)),
    None,
)
check(
    "a commit does not arm PreCompact",
    run("precompact", up, sid="c1", extra={"trigger": "auto"}),
    None,
)
cn = gate_rows("commit-nudge")
check(
    "every behind nudge logged, 5 columns",
    None if len(cn) == 5 and all(len(r) == 5 for r in cn) else {"rows": len(cn)},
    None,
)

print("stop (layer 3: block the end of a turn once while overdue)")
ckpt("k1")
check(
    "170K, no checkpoint -> block",
    run("stop", hot, sid="k1"),
    "block",
    has=("before this turn ends", "k1.md"),
)
check(
    "  ...stop_hook_active -> silent",
    run("stop", hot, sid="k1", extra={"stop_hook_active": True}),
    None,
)
check(
    "125,999, no checkpoint -> silent",
    run("stop", [asst(600, 120_000), asst(0, 125_999)], sid="k1"),
    None,
)
ckpt("k1", 300)
check("written after the crossing -> silent", run("stop", hot, sid="k1"), None)
ckpt("k1", 1200)
check("written before the crossing -> block", run("stop", hot, sid="k1"), "block")
ckpt("k1")
check(
    "pushed this turn but overdue -> block, not the push message",
    run(
        "stop",
        [user("go"), push_call("k9", ctx=165_000), result("k9"), asst(0, 170_000)],
        sid="k1",
    ),
    "block",
)

PC = "precompact"
AUTO = {"trigger": "auto", "custom_instructions": None}
print("precompact (layer 4: auto only, gives way at the 256K ceiling)")
ckpt("x1")
check(
    "auto, 170K, no checkpoint -> block",
    run(PC, hot, sid="x1", extra=AUTO),
    "block",
    has=("x1.md", "gives way at 256K"),
)
check(
    "manual /compact, no checkpoint -> silent",
    run(PC, hot, sid="x1", extra={"trigger": "manual", "custom_instructions": None}),
    None,
)
check("no trigger field -> silent", run(PC, hot, sid="x1"), None)
ckpt("x1", 300)
check(
    "auto, written after the crossing -> silent",
    run(PC, hot, sid="x1", extra=AUTO),
    None,
)
ckpt("x1", 1200)
check(
    "auto, written before the crossing -> block",
    run(PC, hot, sid="x1", extra=AUTO),
    "block",
)
check(
    "auto, 255,999 -> block",
    run(PC, hot[:2] + [asst(0, 255_999)], sid="x1", extra=AUTO),
    "block",
)
gw0 = len(gate_rows("precompact-gave-way"))
check(
    "auto, exactly 256,000 (ceiling) -> gives way",
    run(PC, hot[:2] + [asst(0, 256_000)], sid="x1", extra=AUTO),
    None,
)
check(
    "  ...and logs precompact-gave-way",
    None
    if len(gate_rows("precompact-gave-way")) == gw0 + 1
    else {"rows": gate_rows()[-3:]},
    None,
)
check(
    "auto, settings unreadable -> silent",
    run(
        PC,
        hot,
        sid="x1",
        extra=AUTO,
        env_extra={"CONTEXT_HYGIENE_SETTINGS": os.path.join(TMP, "none.json")},
    ),
    None,
)
check("auto, malformed stdin -> silent", run(PC, [], raw="{not json"), None)

SS = "sessionstart"
C = {"source": "compact"}
pre = [
    audit(5000),
    asst(4000, 60_000),
    asst(1200, 120_000),
    asst(600, 165_000),
    asst(120, 185_000),
]
done = pre + [bnd(60, "auto", 185_000)]
print("sessionstart (matcher compact)")
body = FULL
ckpt("c1", 300)
check(
    "fresh checkpoint -> re-injected verbatim, no WARN",
    run(SS, done, sid="c1", extra=C),
    "context",
    has=(body, "verbatim after a compaction. Written", "0 FAIL, 0 WARN, 2 INFO"),
    lacks=("WARN (R8", "compaction at", "?"),
)
ckpt("c2", 900)
check(
    "written before the crossing -> STALE WARN + text",
    run(SS, done, sid="c2", extra=C),
    "context",
    has=("STALE", "crossed the 126K due line", body),
)
ckpt("c3")
check(
    "no checkpoint -> missing WARN",
    run(SS, done, sid="c3", extra=C),
    "context",
    has=("no R20 checkpoint existed",),
)

print("completeness (2026-12-13): eight '## ' sections, <= CKPT_MAX")
NO_DISP = FULL.replace("## Disproven theories\nnone\n", "")
ckpt("q1", 300, NO_DISP)
check(
    "SS: fresh but no Disproven heading -> incomplete WARN, still re-injected",
    run(SS, done, sid="q1", extra=C),
    "context",
    has=("incomplete at this compaction", "disproven", "verbatim after a compaction"),
)
ckpt("q1", 300, FULL)
check(
    "SS: fresh and complete -> no incomplete WARN",
    run(SS, done, sid="q1", extra=C),
    "context",
    lacks=("incomplete",),
)
q2 = ckpt("q2", 300, NO_DISP)
check(
    "PRE 170K: in time but missing Disproven -> deny, names it",
    run(PRE, hot, sid="q2", extra=tool("Bash")),
    "deny",
    has=("is incomplete", "disproven", "write 'none'"),
)
check(
    "  ...Edit of that checkpoint still allowed",
    run(PRE, hot, sid="q2", extra=tool("Edit", q2)),
    None,
)
ckpt("q2", 300, FULL.replace("## Disproven theories", "disproven theories:"))
check(
    "PRE: 'disproven' as body text, not a '## ' heading -> deny",
    run(PRE, hot, sid="q2", extra=tool("Bash")),
    "deny",
    has=("disproven",),
)
ckpt("q2", 300, FULL.replace("\n", "\r\n").replace("## Disproven", "## DISPROVEN"))
check(
    "PRE: CRLF + upper-case heading, complete -> allow",
    run(PRE, hot, sid="q2", extra=tool("Bash")),
    None,
)
ckpt("q2", 300, FULL + "x" * 8000)
check(
    "PRE: complete but over 8000 chars -> deny, names the cap",
    run(PRE, hot, sid="q2", extra=tool("Bash")),
    "deny",
    has=("over the 8000 cap",),
)
ckpt("q2", 1200, NO_DISP)
check(
    "PRE: stale AND incomplete -> deny names both",
    run(PRE, hot, sid="q2", extra=tool("Bash")),
    "deny",
    has=("before the context crossed", "disproven"),
)
cool = [asst(600, 40_000), asst(0, 50_000)]
q3 = ckpt("q3", 10, NO_DISP)
check(
    "POST 50K: Write of own checkpoint, incomplete -> INCOMPLETE note",
    run("posttooluse", cool, sid="q3", extra=tool("Write", q3)),
    "context",
    has=("CHECKPOINT INCOMPLETE", "disproven"),
)
check(
    "  ...same, Edit -> note",
    run("posttooluse", cool, sid="q3", extra=tool("Edit", q3)),
    "context",
    has=("CHECKPOINT INCOMPLETE",),
)
check(
    "  ...same, from a subagent -> silent",
    run("posttooluse", cool, sid="q3", extra=dict(tool("Write", q3), agent_id="a1")),
    None,
)
check(
    "  ...Read of it -> silent",
    run("posttooluse", cool, sid="q3", extra=tool("Read", q3)),
    None,
)
check(
    "  ...Write of another .md -> silent",
    run(
        "posttooluse", cool, sid="q3", extra=tool("Write", os.path.join(CK, "other.md"))
    ),
    None,
)
ckpt("q3", 10, FULL)
check(
    "POST 50K: Write of own checkpoint, complete -> silent",
    run("posttooluse", cool, sid="q3", extra=tool("Write", q3)),
    None,
)
sys.path.insert(0, os.path.expanduser("~/.claude/tools"))
sys.path.insert(0, HERE)
import importlib.util  # noqa: E402

_sp = importlib.util.spec_from_file_location("hyg_under_test", HOOK)
_hm = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(_hm)
import scorecard  # noqa: E402  (the scorer: one definition of the sections, R10)

check(
    "SECTIONS == scorecard.SECTIONS",
    None
    if getattr(_hm, "SECTIONS", None) == scorecard.SECTIONS
    else {"systemMessage": repr(getattr(_hm, "SECTIONS", None))},
    None,
)
nobnd = [
    audit(5000),
    asst(4500, 190_000),
    bnd(4000),
    asst(3000, 60_000),
    asst(600, 165_000),
    asst(60, 185_000),
]
ckpt("c4", 300)
check(
    "boundary not written yet, fresh -> no WARN",
    run(SS, nobnd, sid="c4", extra=C),
    "context",
    has=(body, "verbatim after a compaction. Written"),
    lacks=("WARN (R8", "compaction at", "?"),
)
ckpt("c4", 900)
check(
    "boundary not written yet, stale -> STALE",
    run(SS, nobnd, sid="c4", extra=C),
    "context",
    has=("STALE",),
)
early = [
    audit(5000),
    asst(3000, 60_000),
    asst(600, 100_000),
    bnd(30, "manual", 100_000),
]
ckpt("c5", 2000)
check(
    "manual compact below the line, written this stretch -> no WARN",
    run(SS, early, sid="c5", extra=C),
    "context",
    has=(body,),
    lacks=("WARN (R8",),
)
ckpt("c5", 4000)
check(
    "manual compact, written before this stretch -> STALE",
    run(SS, early, sid="c5", extra=C),
    "context",
    has=("STALE", "began at"),
)
# 2026-09-23 as observed: no earlier compaction, the session's first records
# re-appended at /compact, this compaction's boundary not yet on disk.
redup = pre + pre[:2]
ckpt("c6", 900)
check(
    "re-appended copies, written before the crossing -> STALE",
    run(SS, redup, sid="c6", extra=C),
    "context",
    has=("STALE", "crossed the 126K due line"),
)
ckpt("c6", 300)
check(
    "re-appended copies, written after the crossing -> no WARN",
    run(SS, redup, sid="c6", extra=C),
    "context",
    has=(body, "0 FAIL, 0 WARN, 2 INFO"),
    lacks=("WARN (R8",),
)
check(
    "source startup -> silent",
    run(SS, done, sid="c1", extra={"source": "startup"}),
    None,
)
check(
    "no audit in transcript -> audit WARN",
    run(SS, done[1:], sid="c1", extra=C),
    "context",
    has=("no session-start audit verdict",),
)
quote = [
    asst(
        600,
        165_000,
        [
            {
                "type": "text",
                "text": "hook_additional_context HA CONFIG AUDIT 1 FAIL, 9 WARN, compact_boundary",
            }
        ],
    )
]
check(
    "a response quoting the markers is not an audit or a boundary",
    run(SS, quote + [bnd(60)], sid="c1", extra=C),
    "context",
    has=("no session-start audit verdict",),
    lacks=("9 WARN",),
)
qb = [
    audit(5000),
    asst(1200, 150_000),
    asst(600, 165_000),
    asst(300, 170_000, [{"type": "text", "text": "the compact_boundary record says"}]),
    asst(120, 185_000),
    bnd(60),
]
ckpt("c9", 200)
check(
    "a response quoting compact_boundary does not move the stretch start",
    run(SS, qb, sid="c9", extra=C),
    "context",
    lacks=("WARN (R8",),
)
reinj = done + [audit(30, verdict="x", first="R20 CHECKPOINT ... 7 FAIL, 7 WARN,")]
reinj[-1]["attachment"]["content"] = [
    "R20 CHECKPOINT ... quoting HA CONFIG AUDIT from an old run\n7 FAIL, 7 WARN,"
]
check(
    "an earlier re-injection is not mistaken for the audit",
    run(SS, reinj, sid="c1", extra=C),
    "context",
    has=("0 FAIL, 0 WARN, 2 INFO",),
    lacks=("7 FAIL",),
)
ckpt("c8", 300, "Y" * 9800)  # over 10,000 with the wrapper unless truncated
got = run(SS, done, sid="c8", extra=C)
check(
    "9,800-char checkpoint -> trim WARN, context under 10,000",
    got,
    "context",
    has=("is 9800 chars", "Trim it"),
)
check(
    "  ...and the injected context really is under 10,000",
    None if len(text(got)) < 10_000 else {"len": len(text(got))},
    None,
)
check(
    "malformed stdin -> handler-failed WARN",
    run(SS, [], raw="{not json"),
    "context",
    has=("handler failed",),
)
gw = pre[:4] + [asst(120, 260_000)]
ckpt("c10", 900)
check(
    "stale at a 260K compaction -> PreCompact gave-way WARN",
    run(SS, gw, sid="c10", extra=C),
    "context",
    has=("STALE", "gate gave way", "256K ceiling"),
)
check(
    "stale at a 185K compaction -> no gave-way WARN",
    run(SS, done, sid="c2", extra=C),
    "context",
    has=("STALE",),
    lacks=("gave way",),
)
with open(os.path.join(CK, "compactions.log"), encoding="utf-8") as f:
    rows = [ln.split("\t") for ln in f.read().splitlines()]
st8 = [r[5] for r in rows]
check(
    "log: one line per compaction, 7 columns, statuses in order",
    None
    # 2026-12-13: +2 rows, the two completeness runs (q1) after c1-c3
    if st8[:5] == ["fresh", "stale", "missing", "fresh", "fresh"]
    and len(st8) == 18
    and all(len(r) == 7 for r in rows)
    else {"log": st8, "widths": sorted({len(r) for r in rows})},
    None,
)

print("launcher (settings.json runs pretooluse and precompact through it)")
# The exact -c program in settings.json, with p = the deployed path. A missing
# script must exit 0: exit 2 on PreToolUse denies every tool, and on PreCompact
# blocks every auto-compaction (hooks.md, exit code 2 behavior).
LAUNCH = (
    "import os,runpy,sys;p=%r;sys.argv[0]=p;sys.path.insert(0,os.path.dirname(p));"
    "os.path.exists(p) and runpy.run_path(p,run_name='__main__')"
)
gone = os.path.join(TMP, "gone.py")
bare = subprocess.run([sys.executable, gone, PRE], input=b"{}", capture_output=True)
check(
    "contrast: plain `python missing.py` exits 2 (the hazard)",
    None if bare.returncode == 2 else {"rc": bare.returncode},
    None,
)
ckpt("g1")
check(
    "missing script, pretooluse -> exit 0, silent",
    run(
        PRE,
        hot,
        sid="g1",
        extra=tool("Bash"),
        argv=[sys.executable, "-c", LAUNCH % gone, PRE],
    ),
    None,
)
check(
    "missing script, precompact -> exit 0, silent",
    run(PC, hot, sid="g1", extra=AUTO, argv=[sys.executable, "-c", LAUNCH % gone, PC]),
    None,
)
check(
    "script present, pretooluse overdue -> deny",
    run(
        PRE,
        hot,
        sid="g1",
        extra=tool("Bash"),
        argv=[sys.executable, "-c", LAUNCH % HOOK, PRE],
    ),
    "deny",
)
check(
    "script present, precompact overdue -> block",
    run(PC, hot, sid="g1", extra=AUTO, argv=[sys.executable, "-c", LAUNCH % HOOK, PC]),
    "block",
)

print("real transcripts (read-only parse)")
sys.path.insert(0, HERE)
import context_hygiene as ch  # noqa: E402
from ha_audit_gate import verdict_line  # noqa: E402

files = sorted(
    glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True),
    key=os.path.getsize,
)
for p in (files[-1], max(files, key=os.path.getmtime)):
    t0 = time.time()
    recs = ch.tail_records(p)
    ctx = ch.last_context(recs)
    pushed = ch.task_end_this_turn(recs)
    print(
        f"  {os.path.getsize(p) / 1e6:5.1f} MB  {os.path.basename(p)[:8]}  ctx={ctx and ctx[0] // 1000}K  idle={ctx and int((time.time() - ctx[1]) // 60)} min  task_end_this_turn={pushed}  parse {1000 * (time.time() - t0):.0f} ms"
    )
    t0 = time.time()
    b, rsp, au = ch.scan(p)
    print(
        f"      scan: boundaries={len(b)} responses={len(rsp)} audit={verdict_line(au[-1][1]) if au else None!r}  {1000 * (time.time() - t0):.0f} ms"
    )
    t0 = time.time()
    out = run(PT, [], raw=json.dumps({"session_id": "timing", "transcript_path": p}))
    print(
        f"      posttooluse end to end: {'nudge' if out else 'silent'}  {1000 * (time.time() - t0):.0f} ms"
    )
    t0 = time.time()
    out = run(
        PRE,
        [],
        raw=json.dumps(dict(tool("Bash"), session_id="timing", transcript_path=p)),
    )
    print(
        f"      pretooluse end to end: {'deny' if out else 'allow'}  {1000 * (time.time() - t0):.0f} ms"
    )
print("FAILS:", fails)
sys.exit(1 if fails else 0)
