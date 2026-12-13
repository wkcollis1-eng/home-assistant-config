"""git-ship.py - gated commit (+ optional push) of a session's work, in ONE call. 2026-12-13.

Why it exists: the commit/push ritual cost about 13 extra calls ($0.79) per committing
session, at end-of-session context [M, n=42 sessions, 11-13..12-13;
C:/sandbox/token_replay/git_cost_1213.py]. Each step it does by hand was earned by an
incident; this script runs all of them and refuses on any doubt. Read
CHANGELOG.md 2026-12-13 before changing it.

    python H:/scripts/git-ship.py commit PLAN.yaml        # commit, push if plan says so
    python H:/scripts/git-ship.py check  PLAN.yaml        # preflight only, changes nothing

The file NAME matters: .claude/hooks/context_hygiene.py spots a finished task with
TASK_END (`\\bgit\\b ... \\s(commit|push)`). "git-ship.py commit" matches it, "git_ship"
would not (`_` is a word character). test_git_ship.py pins this.

PLAN.yaml (write it with the Write tool; one plan = one repo):

    repo: H:/                 # or C:/repos/<name>
    push: true                # false = commit only
    commits:                  # in order; ONE unrelated change per commit (CLAUDE.md)
      - files: [CHANGELOG.md, scripts/x.py]
        stage_from:           # optional: stage THIS file's bytes instead of the working copy
          CHANGELOG.md: C:/sandbox/x/CHANGELOG.A    # (partial-file commit)
        message: |
          Subject

          Body.

          Co-Authored-By: Claude ...

Steps, each with the incident that earned it (memories: local-github-clones-in-c-repos,
precommit-exit-code-masked-by-pipe, git-identity-bill-author):
  1. Identity: repo user.name/user.email == the global ones, and not Claude (10-18).
  2. Fetch FIRST, refuse if behind origin (11-05: a duplicate commit, push rejected).
  3. Refuse if anything is already staged (a commit carries only the plan's files).
  4. Gate. Hooks installed -> plain `git commit` runs them. No hooks (H:) -> the
     staged gitleaks run, `pre-commit run gitleaks --files` (never without --files:
     it stashes the live tree; pre-commit 4.5.1 run.py:344). Never --no-verify or
     core.hooksPath (11-05).
  5. Every dirty file is hashed before and after: a hook that rewrote a file stops
     the run (09-16 fc342e1 ruff reformat; 09-18 "Passed" on new files; 09-22 CRLF flip).
  6. Verify HEAD: author, exact file list, each blob == hash-object of its source.
  7. Push only after 1-6 passed, in the same process (12-01: `;` pushed past a check).
  8. Sync the other checkout without touching a file: H: <-> C:/repos/home-assistant-config.
Git always runs as `git --git-dir --work-tree` from a C: cwd under a timeout
(11-01/11-22: discovery from cwd H: hung for hours).

Exit 0 only on full success. Output is short on purpose: a few lines plus a verdict.
"""

import hashlib
import os
import subprocess
import sys
import tempfile

import yaml

GIT = os.environ.get("GIT_SHIP_GIT", "git").split(
    "|"
)  # test hook: replace the git executable
NEUTRAL_CWD = os.environ.get("GIT_SHIP_CWD") or tempfile.gettempdir()
T_LOCAL, T_NET, T_HOOK = (
    int(os.environ.get("GIT_SHIP_T_LOCAL", 60)),
    180,
    600,
)  # env: test hook
PAIRS = {  # live tree <-> its GitHub clone; the push from one fast-forwards the other
    "h:/": "c:/repos/home-assistant-config/",
}
if os.environ.get("GIT_SHIP_PAIRS"):  # test hook: "live=clone"
    _live, _clone = (
        os.path.abspath(p).replace("\\", "/").rstrip("/").lower() + "/"
        for p in os.environ["GIT_SHIP_PAIRS"].split("=")
    )
    PAIRS = {_live: _clone}  # same normalisation as norm() below


class Fail(Exception):
    pass


def norm(p):
    return os.path.abspath(p).replace("\\", "/").rstrip("/").lower() + "/"


class Repo:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        gd = os.path.join(self.path, ".git")
        if not os.path.isdir(gd):
            raise Fail(f"{self.path}: no .git directory")
        self.gitdir = gd

    def git(self, *args, timeout=T_LOCAL, ok=(0,), raw=False):
        cmd = GIT + [f"--git-dir={self.gitdir}", f"--work-tree={self.path}", *args]
        try:
            r = subprocess.run(
                cmd, cwd=NEUTRAL_CWD, capture_output=True, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            raise Fail(f"git {args[0]} timed out after {timeout} s") from None
        if r.returncode not in ok:
            err = (r.stderr or r.stdout).decode("utf-8", "replace").strip().splitlines()
            raise Fail(
                f"git {' '.join(args[:3])} exit {r.returncode}: {' / '.join(err[-3:])}"
            )
        return r if raw else r.stdout.decode("utf-8", "replace").strip()

    def file_hash(self, rel, source=None):
        """Blob id git would store for `rel` with this content (filters such as autocrlf applied)."""
        return self.git(
            "hash-object", f"--path={rel}", source or os.path.join(self.path, rel)
        )

    def dirty(self):
        """{path: sha256 of the working file} for every changed or untracked path."""
        out = self.git(
            "status", "--porcelain=v1", "-z", "--untracked-files=all", raw=True
        ).stdout
        paths, recs = [], out.split(b"\0")
        i = 0
        while i < len(recs):
            rec = recs[i]
            if len(rec) > 3:
                paths.append(rec[3:].decode("utf-8", "replace"))
                if rec[:1] in (b"R", b"C"):
                    i += 1  # rename/copy: the next record is the old path
            i += 1
        snap = {}
        for p in paths:
            f = os.path.join(self.path, p)
            snap[p] = (
                hashlib.sha256(open(f, "rb").read()).hexdigest()
                if os.path.isfile(f)
                else None
            )
        return snap


def load_plan(path):
    plan = yaml.safe_load(open(path, encoding="utf-8"))
    if not isinstance(plan, dict) or not plan.get("repo") or not plan.get("commits"):
        raise Fail("plan needs repo: and commits:")
    if plan.get("push") not in (True, False):
        raise Fail("plan needs push: true or push: false")
    for n, c in enumerate(plan["commits"], 1):
        files = c.get("files")
        if not files or not all(isinstance(f, str) for f in files):
            raise Fail(f"commit {n}: files: must be a list of paths")
        c["files"] = [f.replace("\\", "/").removeprefix("./") for f in files]
        sf = c.get("stage_from") or {}
        c["stage_from"] = {k.replace("\\", "/"): v for k, v in sf.items()}
        for k, v in c["stage_from"].items():
            if k not in c["files"]:
                raise Fail(f"commit {n}: stage_from {k} is not in files:")
            if not os.path.isfile(v):
                raise Fail(f"commit {n}: stage_from source missing: {v}")
        msg = c.get("message") or ""
        if not msg.strip().splitlines() or not msg.strip().splitlines()[0].strip():
            raise Fail(f"commit {n}: empty message")
        if "Co-Authored-By: Claude" not in msg:
            raise Fail(f"commit {n}: message lacks the Co-Authored-By: Claude trailer")
    return plan


def preflight(repo, plan):
    """Steps 1-3 plus per-file existence. Changes nothing but the remote-tracking refs (fetch)."""
    name, email = repo.git("config", "user.name"), repo.git("config", "user.email")
    gname = repo.git("config", "--global", "user.name", ok=(0, 1))
    gemail = repo.git("config", "--global", "user.email", ok=(0, 1))
    if "claude" in (name + email).lower() or "noreply" in email.lower():
        raise Fail(f"identity is {name!r} - commits must be authored as Bill")
    if (name, email) != (gname, gemail):
        raise Fail(
            f"repo identity {name!r} differs from the global identity {gname!r} (or its email)"
        )
    if repo.git("config", "--get", "core.hooksPath", ok=(0, 1)):
        raise Fail("core.hooksPath is set - hooks would be bypassed")
    branch = repo.git("rev-parse", "--abbrev-ref", "HEAD")
    if branch == "HEAD":
        raise Fail("detached HEAD")
    repo.git("fetch", "-q", "origin", timeout=T_NET)
    upstream = f"origin/{branch}"
    repo.git(
        "rev-parse", "--verify", "-q", upstream
    )  # raises if origin has no such branch
    behind = int(repo.git("rev-list", "--count", f"HEAD..{upstream}"))
    if behind:
        raise Fail(
            f"{branch} is {behind} commit(s) behind {upstream} - sync first (CLAUDE.md: never pull over H:)"
        )
    staged = repo.git("diff", "--cached", "--name-only")
    if staged:
        raise Fail(f"already staged, not in any plan: {staged.splitlines()[:5]}")
    for n, c in enumerate(plan["commits"], 1):
        for f in c["files"]:
            if f not in c["stage_from"] and not os.path.isfile(
                os.path.join(repo.path, f)
            ):
                raise Fail(
                    f"commit {n}: {f} does not exist (deletions are not supported)"
                )
    ahead = int(repo.git("rev-list", "--count", f"{upstream}..HEAD"))
    return branch, upstream, ahead, (name, email)


def hooks_installed(repo):
    return os.path.isfile(os.path.join(repo.gitdir, "hooks", "pre-commit"))


def stage(repo, c):
    for f in c["files"]:
        if f in c["stage_from"]:
            ls = repo.git("ls-files", "-s", "--", f)
            mode = ls.split()[0] if ls else "100644"
            blob = repo.git("hash-object", "-w", f"--path={f}", c["stage_from"][f])
            repo.git("update-index", "--add", "--cacheinfo", f"{mode},{blob},{f}")
        else:
            repo.git("add", "--", f)
    staged = set(repo.git("diff", "--cached", "--name-only").splitlines())
    if staged != set(c["files"]):
        missing = sorted(set(c["files"]) - staged)
        extra = sorted(staged - set(c["files"]))
        raise Fail(
            f"staged set differs from plan: unchanged/missing {missing}, extra {extra}"
        )


def unstage(repo, files):
    """Index only, never the working tree: put the index back as preflight found it (empty)."""
    try:
        repo.git("reset", "-q", "--", *files, ok=(0, 1))
    except Fail as e:
        print(f"  WARN could not unstage {files}: {e} - run: git reset -q -- <files>")


def gate_no_hooks(repo, files):
    exe = os.environ.get("GIT_SHIP_PRECOMMIT", "pre-commit")
    try:
        r = subprocess.run(
            [exe, "run", "gitleaks", "--files", *files],
            cwd=repo.path,
            capture_output=True,
            timeout=T_HOOK,
        )
    except subprocess.TimeoutExpired:
        raise Fail(f"gitleaks timed out after {T_HOOK} s") from None
    except FileNotFoundError:
        raise Fail(f"{exe} not found - the staged gitleaks gate cannot run") from None
    out = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        raise Fail(
            f"gitleaks exit {r.returncode}: "
            + " / ".join(out.strip().splitlines()[-4:])
        )
    if "Passed" not in out:  # exit 0 with the hook Skipped = not run (10-08)
        raise Fail(
            "gitleaks did not report Passed (skipped = not run): " + out.strip()[-200:]
        )


def compare(before, after, label):
    changed = sorted(
        p for p in set(before) | set(after) if before.get(p) != after.get(p)
    )
    if changed:
        raise Fail(
            f"{label} changed files it should not have: {changed[:8]} - "
            "inspect them (hook rewrite or CRLF flip) before anything else"
        )


def commit_one(repo, c, n, identity):
    before = None
    try:
        stage(repo, c)
        before = repo.dirty()
        if hooks_installed(repo):
            gate = "repo hooks (in git commit)"
        else:
            gate_no_hooks(repo, c["files"])
            gate = "pre-commit gitleaks --files (staged)"
        compare(before, repo.dirty(), "the gate")
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", suffix=".txt", delete=False, newline="\n"
        ) as m:
            m.write(c["message"].rstrip("\n") + "\n")
        try:
            repo.git("commit", "-q", "-F", m.name, timeout=T_HOOK)
        finally:
            os.unlink(m.name)
    except Fail:
        unstage(repo, c["files"])
        if before is None:
            raise
        after = repo.dirty()
        moved = sorted(
            p for p in set(before) | set(after) if before.get(p) != after.get(p)
        )
        if moved:
            print(f"  files changed by the failed gate (left as they are): {moved[:8]}")
        raise
    after = repo.dirty()
    # The committed files leave the dirty set unless their working copy differs (stage_from).
    for f in c["files"]:
        if f not in c["stage_from"]:
            before.pop(f, None)
    compare(before, after, "the commit (hooks)")
    sha = repo.git("rev-parse", "--short", "HEAD")
    who = tuple(repo.git("log", "-1", "--format=%an%n%ae").splitlines())
    if who != identity:
        raise Fail(f"{sha} authored as {who[0]!r} - not the repo identity")
    in_head = set(repo.git("show", "--name-only", "--format=", "HEAD").splitlines())
    if in_head != set(c["files"]):
        raise Fail(f"{sha} holds {sorted(in_head)}, plan said {sorted(c['files'])}")
    for f in c["files"]:
        want = repo.file_hash(f, c["stage_from"].get(f))
        if repo.git("rev-parse", f"HEAD:{f}") != want:
            raise Fail(f"{sha}:{f} blob differs from its source")
    subj = c["message"].strip().splitlines()[0][:72]
    print(f"  commit {n}: {sha} {len(c['files'])} file(s), gate: {gate} - {subj}")
    return sha


def sync_other(repo, branch, head):
    other = PAIRS.get(norm(repo.path)) or {v: k for k, v in PAIRS.items()}.get(
        norm(repo.path)
    )
    if not other or not os.path.isdir(os.path.join(other, ".git")):
        return "no paired checkout"
    o = Repo(other)
    if o.git("rev-parse", "--abbrev-ref", "HEAD") != branch:
        return f"WARN {other} not on {branch}: not synced - fast-forward it by hand"
    o.git("fetch", "-q", "origin", timeout=T_NET)
    if o.git(
        "merge-base", "--is-ancestor", "HEAD", f"origin/{branch}", ok=(0, 1), raw=True
    ).returncode:
        return f"WARN {other} has commits origin lacks: not synced"
    if norm(other) in PAIRS:  # the other one is a live tree: move HEAD, touch no file
        if o.git("diff", "--cached", "--name-only"):
            return f"WARN {other} has staged changes: not synced - reset --mixed it by hand"
        o.git("reset", "-q", "--mixed", "--no-refresh", f"origin/{branch}")
        how = "reset --mixed (no file touched)"
    else:
        if o.git("status", "--porcelain", "--untracked-files=no"):
            return (
                f"WARN {other} has local edits: not synced - pull --ff-only it by hand"
            )
        o.git("merge", "-q", "--ff-only", f"origin/{branch}")
        how = "fast-forward"
    now = o.git("rev-parse", "HEAD")
    return f"{other} -> {now[:7]} by {how}" + (
        "" if now == head else " WARN: not the pushed head"
    )


def main(argv):
    if len(argv) != 3 or argv[1] not in ("commit", "check"):
        print(__doc__.split("\n\n")[2])
        return 2
    mode, plan_path = argv[1], argv[2]
    shas, plan = [], None
    try:
        plan = load_plan(plan_path)
        repo = Repo(plan["repo"])
        branch, upstream, ahead, identity = preflight(repo, plan)
        print(
            f"git-ship {mode}: {repo.path} {branch}, {ahead} unpushed before, identity {identity[0]}, "
            f"hooks {'installed' if hooks_installed(repo) else 'absent -> staged gitleaks'}"
        )
        if mode == "check":
            print(
                f"GIT-SHIP: PASS (check) - {len(plan['commits'])} commit(s) planned, nothing changed"
            )
            return 0
        for n, c in enumerate(plan["commits"], 1):
            shas.append(commit_one(repo, c, n, identity))
        head = repo.git("rev-parse", "HEAD")
        if not plan["push"]:
            print(
                f"GIT-SHIP: PASS committed {len(shas)} ({', '.join(shas)}), NOT pushed (push: false)"
            )
            return 0
        repo.git("push", "-q", "origin", f"HEAD:refs/heads/{branch}", timeout=T_NET)
        if repo.git("rev-parse", upstream) != head:
            raise Fail(f"after push {upstream} is not HEAD")
        print(
            f"  push: {upstream} = {head[:7]}; sync: {sync_other(repo, branch, head)}"
        )
        print(f"GIT-SHIP: PASS committed {len(shas)} ({', '.join(shas)}) and pushed")
        return 0
    except (Fail, OSError, yaml.YAMLError) as e:
        done = (
            f" after {len(shas)} commit(s) made ({', '.join(shas)}), NOT pushed"
            if shas
            else ", nothing committed"
        )
        print(f"GIT-SHIP: FAIL{done}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
