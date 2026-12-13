"""R7 for the tests themselves: each mutation must make test_hygiene.py report FAILS > 0."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "context_hygiene.py"), encoding="utf-8").read()
MUT = [
    ("due line 1K late", "DUE_BEFORE = 40_000", "DUE_BEFORE = 39_000"),
    ("due line 1K early", "DUE_BEFORE = 40_000", "DUE_BEFORE = 41_000"),
    ("gate line 1K late", "GATE_BEFORE = 20_000", "GATE_BEFORE = 19_000"),
    ("gate line 1K early", "GATE_BEFORE = 20_000", "GATE_BEFORE = 21_000"),
    ("trigger gap 1K short", "TRIGGER_GAP = 34_000", "TRIGGER_GAP = 33_000"),
    ("ceiling 1K late", "CEILING_AFTER = 90_000", "CEILING_AFTER = 91_000"),
    (
        "gate lets any file through",
        "tool in CKPT_TOOLS and same_file(",
        "tool in CKPT_TOOLS or same_file(",
    ),
    (
        "path compared without normcase",
        "os.path.normcase(os.path.abspath(a))",
        "os.path.abspath(a)",
    ),
    ("gate never denies", 'if not d or d["ctx"] < d["gate"]:', "if True:"),
    ("deny not logged", 'gate_log(inp, "pretooluse-deny", d)', "pass"),
    (
        "stop ignores stop_hook_active",
        'def on_stop(inp):\n    if inp.get("stop_hook_active"):',
        "def on_stop(inp):\n    if False:",
    ),
    (
        "stop never blocks",
        '    d = checkpoint_due(inp)\n    if d:\n        gate_log(inp, "stop-block", d)',
        '    d = None\n    if d:\n        gate_log(inp, "stop-block", d)',
    ),
    ("manual /compact blocked", 'if inp.get("trigger") != "auto":', "if False:"),
    ("no ceiling", 'if d["ctx"] >= d["ceiling"]:', "if False:"),
    (
        "gave-way WARN dropped",
        'if status != "fresh" and win and seg and seg[-1][1] >= lines(win)[2]:',
        "if False:",
    ),
    ("no subagent skip", 'if inp.get("agent_id"):', "if False:"),
    (
        "boundary-written branch never taken",
        "if bnd and not any(t > bnd[-1] for t, _ in resp):",
        "if False:",
    ),
    (
        "dip does not restart the run",
        "        if n < thr:\n            break",
        "        if n < thr:\n            continue",
    ),
    (
        "audit found by substring",
        's.startswith("HA CONFIG AUDIT")',
        '"HA CONFIG AUDIT" in s',
    ),
    (
        "env var ignored",
        'v = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")',
        "v = None",
    ),
    ("no truncation", "body[:CKPT_MAX]", "body"),
    (
        "boundary found by substring",
        "            if is_boundary(r):\n                bnd.append",
        '            if b"compact_boundary" in line:\n                bnd.append',
    ),
    ("responses before the newest compaction kept", "if t > floor:", "if True:"),
    (
        "segment in file order",
        "out = set()\n    for r in recs:\n        n = ctx_of(r)\n        if n is not None:\n"
        '            t = epoch(r["timestamp"])\n            if t > floor:\n'
        "                out.add((t, n))\n    return sorted(out)",
        "out = []\n    for r in recs:\n        n = ctx_of(r)\n        if n is not None:\n"
        '            t = epoch(r["timestamp"])\n            if t > floor:\n'
        "                out.append((t, n))\n    return out",
    ),
    (
        "newest compaction by file order",
        'floor = max((epoch(r["timestamp"]) for r in recs if is_boundary(r)), default=0.0)',
        'floor = ([epoch(r["timestamp"]) for r in recs if is_boundary(r)] or [0.0])[-1]',
    ),
    (
        "scan not sorted",
        "return sorted(set(bnd)), sorted(set(resp)), sorted(set(aud))",
        "return bnd, resp, aud",
    ),
    (
        "no 4 MB fallback",
        " or last_context(\n        tail_records(path)\n    )",
        "",
    ),
    ("handler failure silent", 'if mode == "sessionstart":  # R8', "if False:  # R8"),
    # 2026-10-26: task-end nudge on commit too, from NUDGE_MIN, text "new conversation"
    ("nudge line 1K late", "NUDGE_MIN = 80_000", "NUDGE_MIN = 81_000"),
    ("nudge line 1K early", "NUDGE_MIN = 80_000", "NUDGE_MIN = 79_000"),
    ("stop nudge on MIN_CONTEXT", "ctx[0] < NUDGE_MIN", "ctx[0] < MIN_CONTEXT"),
    ("commit not a task end", "(?:commit|push)", "(?:push)"),
    ("commit-graph counted", "(?:commit|push)(?![\\w.-])", "(?:commit|push)\\b"),
    ("dotted name counted", "(?:commit|push)(?![\\w.-])", "(?:commit|push)(?![\\w-])"),
    ("verb after a slash counted", "*\\s(?:commit|push)", "*\\b(?:commit|push)"),
    ("stop nudge says /clear", "start a new conversation", "/clear first"),
    ("pause says /clear", "Send it in a new conversation", "/clear, then send it"),
    # 2026-11-01: commit_behind(), a nudge after a commit, never a gate
    (
        "behind nudge ignores the due line",
        "if not ctx or ctx[0] < lines(win)[0]:",
        "if not ctx:",
    ),
    ("behind nudge on any command", "        or not TASK_END.search(cmd)\n", ""),
    (
        "behind nudge in a subagent",
        '        inp.get("agent_id")\n        or inp.get("tool_name") not in SHELLS',
        '        inp.get("tool_name") not in SHELLS',
    ),
    (
        "behind nudge on any tool",
        '        or inp.get("tool_name") not in SHELLS\n',
        "",
    ),
    (
        "PowerShell commit missed",
        'SHELLS = ("Bash", "PowerShell")',
        'SHELLS = ("Bash",)',
    ),
    (
        "checkpoint write nudges itself",
        '        or ".claude/checkpoints" in cmd.replace("\\\\", "/")\n',
        "",
    ),
    ("Windows path not normalised", 'cmd.replace("\\\\", "/")', "cmd"),
    ("behind nudge not logged", 'gate_log(inp, "commit-nudge", b)', "pass"),
    (
        "behind nudge replaces the due nudge",
        "    d = checkpoint_due(inp)\n    if not d:\n        w = incomplete_write(inp)",
        "    d = None\n    if not d:\n        w = incomplete_write(inp)",
    ),
    # 2026-12-13 completeness layer (R20 sections + size cap)
    (
        "completeness ignored at the due line",
        "    if in_time and not gaps:",
        "    if in_time:",
    ),
    ("heading rule loosened to body text", 'r"^## (.*)$"', 'r"^#* ?(.*)$"'),
    (
        "size cap off",
        "    if len(body) > CKPT_MAX:\n        out.append",
        "    if False:\n        out.append",
    ),
    ("one section dropped from SECTIONS", '    "disproven",\n', ""),
    ("write note off", "        w = incomplete_write(inp)", "        w = None"),
    (
        "write note fires for subagents",
        'if inp.get("agent_id") or inp.get("tool_name") not in WRITE_TOOLS',
        'if inp.get("tool_name") not in WRITE_TOOLS',
    ),
    ("write note on Read", "WRITE_TOOLS = CKPT_TOOLS[:3]", "WRITE_TOOLS = CKPT_TOOLS"),
    (
        "write note for any file",
        '    if not same_file((inp.get("tool_input") or {}).get("file_path"), ck):\n        return None\n    gaps',
        "    gaps",
    ),
    (
        "incomplete WARN at compaction off",
        '    miss = [g for g in gaps_of(body) if g.startswith("no ")] if body else []',
        "    miss = []",
    ),
]
bad = 0
for name, old, new in MUT:
    assert SRC.count(old) == 1, (name, SRC.count(old))
    p = os.path.join(HERE, "mutant.py")
    open(p, "w", encoding="utf-8").write(SRC.replace(old, new))
    out = subprocess.run(
        [sys.executable, os.path.join(HERE, "test_hygiene.py")],
        capture_output=True,
        text=True,
        env=dict(os.environ, HYGIENE_HOOK=p),
        timeout=600,
    ).stdout
    caught = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("FAIL ")]
    bad += not caught
    print(
        f"{'CAUGHT' if caught else 'MISSED'}  {name}: {len(caught)} failing"
        + (f"  e.g. {caught[0][:90]}" if caught else "")
    )
os.remove(os.path.join(HERE, "mutant.py"))
print("MUTATIONS MISSED:", bad)
