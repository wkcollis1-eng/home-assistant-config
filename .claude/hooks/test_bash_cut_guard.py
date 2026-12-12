"""Two-direction tests for bash_cut_guard.py (R2/R7): each fault must FIRE, each clean
case must stay SILENT. Usage: python test_bash_cut_guard.py <path to bash_cut_guard.py>
Prints FAILS: N."""

import json
import os
import subprocess
import sys
import tempfile

HOOK = sys.argv[1]
tmp = tempfile.mkdtemp()
state = os.path.join(tmp, "state")


def settings(v):
    p = os.path.join(tmp, "s_%s.json" % v)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({} if v is None else {"bashOutputMaxChars": v}, f)
    return p


def run(payload, sfile, raw=None):
    env = dict(os.environ, BASH_CUT_GUARD_SETTINGS=sfile, BASH_CUT_GUARD_STATE=state)
    r = subprocess.run(
        [sys.executable, HOOK],
        input=raw if raw is not None else json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=20,
    )
    return r.returncode, r.stdout.strip()


def pl(tool="Bash", body="", first="Exit code 1", interrupt=False):
    return {
        "session_id": "test",
        "hook_event_name": "PostToolUseFailure",
        "tool_name": tool,
        "tool_input": {"command": "python x.py"},
        "is_interrupt": interrupt,
        "error": (first + "\n" if first else "") + body,
    }


s8, s4, s1k, s200, snone, sbad = (
    settings(8000),
    settings(4000),
    settings(1000),
    settings(200000),
    settings(None),
    os.path.join(tmp, "missing.json"),
)
cases = [  # (name, payload, settings, expect_fire)
    ("bash fail, body == cap 8000", pl(body="x" * 8000), s8, True),
    ("bash fail, body > cap", pl(body="x" * 9000), s8, True),
    ("powershell fail, body == cap", pl("PowerShell", "x" * 8000), s8, True),
    (
        "bash fail, middle-truncation marker",
        pl(body="a ... [12,345 characters truncated] ... b"),
        s8,
        True,
    ),
    ("setting 4000, body 4000", pl(body="y" * 4000), s4, True),
    ("setting 1000 clamps to 4000 floor: body 4000", pl(body="y" * 4000), s1k, True),
    (
        "CLEAN setting 1000 clamps to 4000 floor: body 3999",
        pl(body="y" * 3999),
        s1k,
        False,
    ),
    ("setting 200000 clamps to 128000: body 128000", pl(body="x" * 128000), s200, True),
    ("CLEAN bash fail, body cap-1", pl(body="x" * 7999), s8, False),
    ("CLEAN short failure", pl(body="Error: boom"), s8, False),
    ("CLEAN Read tool failure, long", pl("Read", "x" * 9000), s8, False),
    ("CLEAN interrupt", pl(body="x" * 9000, interrupt=True), s8, False),
    ("CLEAN key absent -> default 30000", pl(body="x" * 9000), snone, False),
    ("CLEAN settings missing -> default 30000", pl(body="x" * 9000), sbad, False),
    (
        "CLEAN setting 200000 clamps to 128000: body 127999",
        pl(body="x" * 127999),
        s200,
        False,
    ),
    (
        "CLEAN no exit-code line, short",
        pl(body="could not start shell", first=""),
        s8,
        False,
    ),
]
fails = 0
for name, payload, sf, want in cases:
    rc, out = run(payload, sf)
    fired = bool(out)
    ok = rc == 0 and fired == want
    if fired:
        try:
            ok = (
                ok
                and "OUTPUT CUT"
                in json.loads(out)["hookSpecificOutput"]["additionalContext"]
            )
        except (ValueError, KeyError):
            ok = False
    fails += not ok
    print("%-4s %-60s rc=%d fired=%s" % ("ok" if ok else "FAIL", name, rc, fired))
rc, out = run(None, s8, raw="not json{")
ok = rc == 0 and not out
fails += not ok
print(
    "%-4s %-60s rc=%d fired=%s"
    % ("ok" if ok else "FAIL", "CLEAN malformed stdin fails open", rc, bool(out))
)
for name, body, want, not_want in (
    ("cap fire says 'no marker'", "x" * 8000, "no marker", "middle-truncated"),
    (
        "marker fire says 'middle-truncated'",
        "a [9 characters truncated] b",
        "middle-truncated",
        "no marker",
    ),
):
    rc, out = run(pl(body=body), s8)
    try:
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError):
        ctx = ""
    ok = want in ctx and not_want not in ctx
    fails += not ok
    print("%-4s %-60s" % ("ok" if ok else "FAIL", "message: " + name))
n_fire = sum(1 for _, _, _, w in cases if w) + 2
try:
    with open(os.path.join(state, "bash_cut_guard.log"), encoding="utf-8") as f:
        lines = f.read().splitlines()
except OSError:  # no log at all = no fire was logged
    lines = []
ok = len(lines) == n_fire and all(ln.split("\t")[2] == "fire" for ln in lines)
fails += not ok
print(
    "%-4s %-60s %d lines, %d fires expected"
    % ("ok" if ok else "FAIL", "log: one line per fire (R8)", len(lines), n_fire)
)
print("FAILS: %d" % fails)
