"""Each mutation disables one guard in git-ship.py; the suite must FAIL on every one."""

import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "git-ship.py"), encoding="utf-8").read()
M = {
    "behind check off": ("    if behind:\n", "    if False:\n"),
    "prestaged check off": (
        '    if staged:\n        raise Fail(f"already staged',
        '    if False:\n        raise Fail(f"already staged',
    ),
    "identity check off": ("    if (name, email) != (gname, gemail):", "    if False:"),
    "claude-name check off": (
        '    if "claude" in (name + email).lower()',
        '    if False and "claude" in (name + email).lower()',
    ),
    "trailer check off": (
        '        if "Co-Authored-By: Claude" not in msg:',
        "        if False:",
    ),
    "gitleaks gate skipped": (
        '            gate_no_hooks(repo, c["files"])\n',
        "            pass\n",
    ),
    "stage_from ignored": (
        '        if f in c["stage_from"]:\n            ls =',
        "        if False:\n            ls =",
    ),
    "staged-set check off": ('    if staged != set(c["files"]):', "    if False:"),
    "unstage on failure off": (
        '        unstage(repo, c["files"])\n        if before',
        "        if before",
    ),
    "push on 2nd-commit failure": (
        "            shas.append(commit_one(repo, c, n, identity))",
        "            try:\n                shas.append(commit_one(repo, c, n, identity))\n"
        "            except Fail:\n                break",
    ),
    "live staged guard off": (
        '        if o.git("diff", "--cached", "--name-only"):\n            return f"WARN {other} has staged',
        '        if False:\n            return f"WARN {other} has staged',
    ),
    "timeout ignored": (
        "cmd, cwd=NEUTRAL_CWD, capture_output=True, timeout=timeout\n",
        "cmd, cwd=NEUTRAL_CWD, capture_output=True, timeout=timeout * 100\n",
    ),
}
missed = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, f"{name}: anchor count {SRC.count(a)}"
    d = tempfile.mkdtemp(prefix="gsmut_")
    open(os.path.join(d, "git-ship.py"), "w", encoding="utf-8", newline="\n").write(
        SRC.replace(a, b)
    )
    shutil.copy(os.path.join(HERE, "test_git_ship.py"), d)
    r = subprocess.run(
        [sys.executable, os.path.join(d, "test_git_ship.py")],
        capture_output=True,
        text=True,
        env=dict(
            os.environ, GIT_SHIP_CFG_ROOT=os.environ.get("GIT_SHIP_CFG_ROOT", "H:/")
        ),
        timeout=1800,
    )
    caught = r.returncode != 0
    missed += not caught
    fails = [ln[5:] for ln in r.stdout.splitlines() if ln.startswith("FAIL ")]
    print(
        f"{'caught' if caught else 'MISSED'}: {name}"
        + (f"  <- {fails[0][:70]}" if fails else "")
    )
    shutil.rmtree(d, ignore_errors=True)
print(f"MUTATIONS MISSED: {missed}")
