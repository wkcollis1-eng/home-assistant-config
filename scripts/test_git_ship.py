"""Tests for git-ship.py (R2/R7: every refusal is made to fire, every happy path proven silent).

    python scripts/test_git_ship.py      -> "SUITE PASSED (n/n)"

Fixtures are throwaway repos under a temp dir with an isolated global git config
(GIT_CONFIG_GLOBAL) and a bare repo as origin, so nothing here reaches GitHub or H:.
The no-hooks gate runs the real pre-commit gitleaks hook with H:'s own
.pre-commit-config.yaml and .gitleaks.toml (copied from beside this file's repo root).
"""

import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "git-ship.py")
CFG_ROOT = os.environ.get("GIT_SHIP_CFG_ROOT") or os.path.dirname(
    HERE
)  # repo root holding the hook configs
HYGIENE = os.environ.get("GIT_SHIP_HYGIENE") or os.path.join(
    CFG_ROOT, ".claude", "hooks", "context_hygiene.py"
)
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
ROOT = tempfile.mkdtemp(prefix="gitship_")
ENV = dict(
    os.environ,
    GIT_CONFIG_GLOBAL=os.path.join(ROOT, "gitconfig"),
    GIT_TERMINAL_PROMPT="0",
)
for k in ("GIT_SHIP_PAIRS", "GIT_SHIP_GIT", "GIT_SHIP_T_LOCAL"):
    ENV.pop(k, None)
results = []


def rmtree(p):
    def onerr(f, path, _):
        os.chmod(path, stat.S_IWRITE)
        f(path)

    if os.path.exists(p):
        shutil.rmtree(p, onerror=onerr)


def git(cwd, *a, check=True):
    r = subprocess.run(["git", *a], cwd=cwd, env=ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {a} in {cwd}: {r.stderr}")
    return r.stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def fixture(name, hooks=False):
    """origin (bare) + live + clone, both clones at the seed commit. Returns dict of paths."""
    base = os.path.join(ROOT, name)
    rmtree(base)
    os.makedirs(base)
    write(
        ENV["GIT_CONFIG_GLOBAL"],
        "[user]\n\tname = William K. Collis\n\temail = bill@example.invalid\n"
        "[init]\n\tdefaultBranch = master\n[core]\n\tautocrlf = true\n[safe]\n\tdirectory = *\n",
    )
    origin, seed = os.path.join(base, "origin.git"), os.path.join(base, "seed")
    git(base, "init", "-q", "--bare", origin)
    git(base, "init", "-q", seed)
    for f in (".pre-commit-config.yaml", ".gitleaks.toml"):
        shutil.copy(os.path.join(CFG_ROOT, f), os.path.join(seed, f))
    write(os.path.join(seed, "a.txt"), "alpha\n")
    write(os.path.join(seed, "b.txt"), "bravo\n")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "seed")
    git(seed, "remote", "add", "origin", origin)
    git(seed, "push", "-q", "origin", "master")
    paths = {"base": base, "origin": origin}
    for n in ("live", "clone"):
        paths[n] = os.path.join(base, n)
        git(base, "clone", "-q", origin, paths[n])
    if hooks:
        r = subprocess.run(
            ["pre-commit", "install"],
            cwd=paths["live"],
            env=ENV,
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr
    return paths


def plan(fx, commits, push=True, repo="live", name="plan.yaml"):
    lines = [f"repo: {fx[repo]}", f"push: {'true' if push else 'false'}", "commits:"]
    for c in commits:
        lines.append(f"  - files: [{', '.join(c['files'])}]")
        if c.get("stage_from"):
            lines.append("    stage_from:")
            lines += [f"      {k}: {v}" for k, v in c["stage_from"].items()]
        lines.append("    message: |")
        lines += ["      " + ln if ln else "" for ln in c["message"].splitlines()]
    p = os.path.join(fx["base"], name)
    write(p, "\n".join(lines) + "\n")
    return p


def run(mode, plan_path, **env):
    r = subprocess.run(
        [sys.executable, TOOL, mode, plan_path],
        env=dict(ENV, **env),
        capture_output=True,
        text=True,
        timeout=900,
    )
    return r.returncode, r.stdout + r.stderr


def case(name, ok, detail=""):
    results.append(ok)
    print(
        f"{'ok  ' if ok else 'FAIL'} {name}"
        + ("" if ok else f"\n     {detail.strip()[-600:]}")
    )


def head(repo):
    return git(repo, "rev-parse", "HEAD")


def origin_head(fx):
    return git(fx["origin"], "rev-parse", "master")


def clean_index(repo):
    return git(repo, "diff", "--cached", "--name-only") == ""


# ---- silent direction: happy paths ----------------------------------------------------
fx = fixture("happy")
write(os.path.join(fx["live"], "a.txt"), "alpha 2\n")
write(os.path.join(fx["live"], "b.txt"), "bravo 2 working copy\n")
prepared = os.path.join(fx["base"], "b.prepared")
write(prepared, "bravo 2 prepared\n")
before_b = sha(os.path.join(fx["live"], "b.txt"))
p = plan(
    fx,
    [
        {"files": ["a.txt"], "message": "Change a" + TRAILER},
        {
            "files": ["b.txt"],
            "stage_from": {"b.txt": prepared},
            "message": "Change b" + TRAILER,
        },
    ],
)
rc, out = run("commit", p, GIT_SHIP_PAIRS=f"{fx['live']}={fx['clone']}")
case(
    "happy: two commits (one stage_from), pushed, PASS",
    rc == 0 and "GIT-SHIP: PASS committed 2" in out,
    out,
)
case("happy: origin == live HEAD", origin_head(fx) == head(fx["live"]), out)
case(
    "happy: clone fast-forwarded to the pushed head",
    head(fx["clone"]) == origin_head(fx),
    out,
)
case(
    "happy: stage_from committed the prepared bytes",
    git(fx["live"], "show", "HEAD:b.txt") == "bravo 2 prepared",
    out,
)
case(
    "happy: working b.txt untouched", sha(os.path.join(fx["live"], "b.txt")) == before_b
)
case(
    "happy: author is the identity",
    git(fx["live"], "log", "-1", "--format=%an") == "William K. Collis",
)
case("happy: index left clean", clean_index(fx["live"]))
case(
    "happy: gate was the staged gitleaks run",
    "pre-commit gitleaks --files (staged)" in out,
    out,
)

fx = fixture("nopush")
write(os.path.join(fx["live"], "a.txt"), "alpha 3\n")
o0 = origin_head(fx)
rc, out = run(
    "commit", plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}], push=False)
)
case(
    "push: false commits and does not push",
    rc == 0 and "NOT pushed" in out and origin_head(fx) == o0,
    out,
)

fx = fixture("check")
write(os.path.join(fx["live"], "a.txt"), "alpha 4\n")
h0 = head(fx["live"])
rc, out = run("check", plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]))
case(
    "check: PASS and changes nothing",
    rc == 0
    and "PASS (check)" in out
    and head(fx["live"]) == h0
    and clean_index(fx["live"]),
    out,
)

fx = fixture("hooks_ok", hooks=True)
write(os.path.join(fx["live"], "a.txt"), "alpha clean\n")
rc, out = run("commit", plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]))
case(
    "hooks installed: clean file commits via the repo hooks",
    rc == 0 and "repo hooks" in out,
    out,
)

fx = fixture(
    "livesync"
)  # commit from the CLONE; the live tree is synced by reset --mixed
write(os.path.join(fx["clone"], "a.txt"), "alpha from clone\n")
write(os.path.join(fx["live"], "b.txt"), "live edit in progress\n")
live_b = sha(os.path.join(fx["live"], "b.txt"))
rc, out = run(
    "commit",
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}], repo="clone"),
    GIT_SHIP_PAIRS=f"{fx['live']}={fx['clone']}",
)
case(
    "live sync: live HEAD moved to the pushed head",
    rc == 0 and head(fx["live"]) == origin_head(fx),
    out,
)
case(
    "live sync: live working file untouched",
    sha(os.path.join(fx["live"], "b.txt")) == live_b,
)
case("live sync: said reset --mixed", "reset --mixed (no file touched)" in out, out)


# ---- firing direction: every refusal ------------------------------------------------
def refuses(name, fx, p, needle, **env):
    h0, o0 = head(fx["live"]), origin_head(fx)
    rc, out = run("commit", p, **env)
    case(
        f"refuses: {name}",
        rc == 1
        and "GIT-SHIP: FAIL" in out
        and needle in out
        and head(fx["live"]) == h0
        and origin_head(fx) == o0
        and clean_index(fx["live"]),
        out,
    )


fx = fixture("secret")
# A FAKE key, assembled at run time so this source file never holds a key-shaped
# literal: the first version did, and gitleaks blocked committing the test itself.
FAKE_ID = "AK" + "IA" + "Z7QW3RTX" + "5PLM2VBN"  # trips gitleaks rule aws-access-token
write(os.path.join(fx["live"], "a.txt"), f"aws_access_key_id = {FAKE_ID}\n")
refuses(
    "gitleaks finds a secret",
    fx,
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]),
    "gitleaks exit",
)

fx = fixture("identity")
git(fx["live"], "config", "user.name", "Claude Code")
write(os.path.join(fx["live"], "a.txt"), "alpha 5\n")
refuses(
    "Claude identity",
    fx,
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]),
    "authored as Bill",
)

fx = fixture("identity2")
git(fx["live"], "config", "user.name", "Someone Else")
write(os.path.join(fx["live"], "a.txt"), "alpha 5\n")
refuses(
    "identity differs from global",
    fx,
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]),
    "differs from the global",
)

fx = fixture("behind")
write(os.path.join(fx["clone"], "b.txt"), "bravo upstream\n")
git(fx["clone"], "commit", "-qam", "upstream")
git(fx["clone"], "push", "-q", "origin", "master")
write(os.path.join(fx["live"], "a.txt"), "alpha 6\n")
h0 = head(fx["live"])
rc, out = run("commit", plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]))
case(
    "refuses: behind origin",
    rc == 1 and "behind origin/master" in out and head(fx["live"]) == h0,
    out,
)

fx = fixture("prestaged")
write(os.path.join(fx["live"], "a.txt"), "alpha 7\n")
write(os.path.join(fx["live"], "b.txt"), "bravo 7\n")
git(fx["live"], "add", "b.txt")
h0 = head(fx["live"])
rc, out = run("commit", plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]))
case(
    "refuses: something already staged",
    rc == 1
    and "already staged" in out
    and head(fx["live"]) == h0
    and git(fx["live"], "diff", "--cached", "--name-only") == "b.txt",
    out,
)

fx = fixture("trailer")
write(os.path.join(fx["live"], "a.txt"), "alpha 8\n")
refuses(
    "no Co-Authored-By trailer",
    fx,
    plan(fx, [{"files": ["a.txt"], "message": "A\n"}]),
    "trailer",
)

fx = fixture("unchanged")
write(os.path.join(fx["live"], "a.txt"), "alpha 9\n")
refuses(
    "a planned file has no change",
    fx,
    plan(fx, [{"files": ["a.txt", "b.txt"], "message": "A" + TRAILER}]),
    "staged set differs",
)

fx = fixture("missing")
refuses(
    "a planned file does not exist",
    fx,
    plan(fx, [{"files": ["nope.txt"], "message": "A" + TRAILER}]),
    "does not exist",
)

fx = fixture("hooks_rewrite", hooks=True)
write(os.path.join(fx["live"], "a.txt"), "trailing space here   \n")
refuses(
    "a hook rewrote the file",
    fx,
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]),
    "exit 1",
)

fx = fixture("second_fails")
write(os.path.join(fx["live"], "a.txt"), "alpha 10\n")
h0, o0 = head(fx["live"]), origin_head(fx)
rc, out = run(
    "commit",
    plan(
        fx,
        [
            {"files": ["a.txt"], "message": "A" + TRAILER},
            {"files": ["b.txt"], "message": "B" + TRAILER},
        ],
    ),
)
case(
    "refuses: 2nd commit fails -> 1st kept, nothing pushed, says so",
    rc == 1
    and "after 1 commit(s) made" in out
    and "NOT pushed" in out
    and head(fx["live"]) != h0
    and origin_head(fx) == o0
    and clean_index(fx["live"]),
    out,
)

fx = fixture("timeout")
sleeper = os.path.join(fx["base"], "sleeper.py")
write(sleeper, "import time\ntime.sleep(30)\n")
write(os.path.join(fx["live"], "a.txt"), "alpha 11\n")
rc, out = run(
    "commit",
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}]),
    GIT_SHIP_GIT=f"{sys.executable}|{sleeper}",
    GIT_SHIP_T_LOCAL="3",
)
case(
    "refuses: a hung git is killed by the timeout",
    rc == 1 and "timed out after 3 s" in out,
    out,
)

fx = fixture("livestaged")
write(os.path.join(fx["clone"], "a.txt"), "alpha from clone\n")
write(os.path.join(fx["live"], "b.txt"), "staged on live\n")
git(fx["live"], "add", "b.txt")
h_live = head(fx["live"])
rc, out = run(
    "commit",
    plan(fx, [{"files": ["a.txt"], "message": "A" + TRAILER}], repo="clone"),
    GIT_SHIP_PAIRS=f"{fx['live']}={fx['clone']}",
)
case(
    "live sync: refuses to reset a live tree with staged changes (WARN, HEAD kept)",
    rc == 0 and "has staged changes: not synced" in out and head(fx["live"]) == h_live,
    out,
)

# ---- the context_hygiene contract ---------------------------------------------------
src = open(HYGIENE, encoding="utf-8").read()
TASK_END = re.compile(
    eval(re.search(r"TASK_END = re\.compile\((r\".*?\")\)", src).group(1))
)
case(
    "context_hygiene TASK_END sees 'git-ship.py commit'",
    bool(TASK_END.search("python H:/scripts/git-ship.py commit C:/x/plan.yaml")),
)
case(
    "context_hygiene TASK_END ignores 'git-ship.py check'",
    not TASK_END.search("python H:/scripts/git-ship.py check C:/x/plan.yaml"),
)

rmtree(ROOT)
n, ok = len(results), sum(results)
print(f"SUITE {'PASSED' if ok == n else 'FAILED'} ({ok}/{n})")
sys.exit(0 if ok == n else 1)
