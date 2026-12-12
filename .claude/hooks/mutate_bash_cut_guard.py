"""Mutants of bash_cut_guard.py: each must make test_bash_cut_guard.py report FAILS > 0 (R7).
Usage: python mutate_bash_cut_guard.py <hook> <test>"""

import os
import subprocess
import sys
import tempfile

hook, test = sys.argv[1], sys.argv[2]
src = open(hook, encoding="utf-8").read()
MUTANTS = [
    (
        "> instead of >=",
        "if len(body) < c and not marked:",
        "if len(body) <= c and not marked:",
    ),
    ("cap hard-coded 30000 (R10 copy)", "    c = cap()\n", "    c = 30000\n"),
    (
        "no tool filter",
        'if p.get("tool_name") not in ("Bash", "PowerShell") or p.get("is_interrupt"):',
        'if p.get("is_interrupt"):',
    ),
    ("interrupt not skipped", ' or p.get("is_interrupt"):', ":"),
    ("no floor clamp", "return max(LO, min(HI, v))", "return min(HI, v)"),
    ("no ceiling clamp", "return max(LO, min(HI, v))", "return max(LO, v)"),
    ("marker ignored", "marked = bool(MARKER.search(err))", "marked = False"),
    ("one message for both paths", "    if len(body) >= c:\n", "    if True:\n"),
    ("exit-code line counted in body", "body = rest if", "body = err if"),
    (
        "fire not logged",
        '    log(\n        str(p.get("session_id", ""))[:8],\n        "fire",',
        '    (\n        str(p.get("session_id", ""))[:8],\n        "fire",',
    ),
]
d = tempfile.mkdtemp()
bad = 0
for name, old, new in MUTANTS:
    assert src.count(old) == 1, name
    m = os.path.join(d, "bash_cut_guard.py")
    open(m, "w", encoding="utf-8").write(src.replace(old, new))
    out = subprocess.run(
        [sys.executable, test, m], capture_output=True, text=True
    ).stdout
    last = out.strip().splitlines()[-1] if out.strip() else "(no output)"
    killed = last.startswith("FAILS:") and last != "FAILS: 0"
    bad += not killed
    print("%-8s %-36s %s" % ("killed" if killed else "SURVIVED", name, last))
print("SURVIVORS: %d of %d" % (bad, len(MUTANTS)))
