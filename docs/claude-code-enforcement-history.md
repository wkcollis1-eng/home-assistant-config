# claude-code-enforcement - history and evidence

Dated history, live checks and install evidence, moved verbatim out of
[claude-code-enforcement.md](claude-code-enforcement.md) on 2026-12-12 (C7 of the
context-hygiene review, Bill's OK) so that the current rules read shorter. Each
section below names the section it came from, and a pointer line stands at the
original site. "Above" and "below" in this text point into
`claude-code-enforcement.md` as it stood before the move. Where this file and that
one disagree, that one is current.

## From "`context_hygiene.py` - the stale-session pause (added 2026-09-16)"

**History and evidence, oldest first.**

A token-cost hook, not a CLAUDE.md gate. It is wired twice in
`~/.claude/settings.json`: as the only `UserPromptSubmit` hook, and as a second
`Stop` entry after `ha_audit_gate.py stop`. The thresholds, the reasoning and the
measurement behind them are in the script's docstring. The install is recorded
in CHANGELOG.md under 2026.09.16.

**A prompt that comes back "Paused once (context_hygiene)"** was stopped by this
hook, not by a deny rule and not by the audit gate. The session sat idle past the
prompt-cache TTL while carrying a large context. Send the same prompt again to
continue, or send it in a new conversation if it is a new task (or `/clear`:
since 2026-11-29 it runs the start audit too). It pauses once per idle spell.
After a turn with a successful `git commit` or `git push`, at 80K tokens or more,
it may also print a one-line new-conversation suggestion. That one never blocks.
(Until 2026-10-26 it fired on a push only, from 150K, and said `/clear`.)

**It fails open, except in one case: python cannot open the script at all.**
Any error inside the script exits 0 silently. A missing or renamed file makes
`python` exit 2 (measured 2026-09-16). Per the Claude Code hooks reference
(`code.claude.com/docs/en/hooks.md`, "Exit code 2 behavior per event"), exit 2
on `UserPromptSubmit` "blocks prompt processing and erases the prompt", and on
`Stop` it "prevents Claude from stopping". This is the same
unreachable-script trap as the 2026-08-25 move to H: above, with the opposite
symptom: that session started in silence, whereas here no prompt would get
through. **To remove or rename the hook, delete every settings entry that names
`context_hygiene.py` first, then the file.** Since 2026-10-18 nothing blocks
either way, but in the other order each event prints `HOOK MISSING` until the
entries go. History: "delete both settings entries" was right until 2026-10-04.
(2026-10-04: there are now six entries - see "R20 gates" below. Delete
every entry that names `context_hygiene.py` first. The two added that day go through a
launcher that exits 0 when the file is missing; the four older ones do not. 2026-10-18: all six
now do, with every other hook entry - see "One hook launcher" below. A missing file now prints
`HOOK MISSING` on each event instead of blocking it.)

**Test:** `python .claude/hooks/test_hygiene.py` (111 checks since 2026-10-26, prints `FAILS: 0`), then
`python .claude/hooks/mutate_hygiene.py` (prints `MUTATIONS MISSED: 0`).
Live: create `~/.claude/hooks/.state/arm_test`, and the next prompt pauses once.

**R20 checkpoint (added 2026-09-23).** Two more entries: `PostToolUse` with no
matcher (`posttooluse`) and `SessionStart` matcher `compact` (`sessionstart`). A line
starting "R20 CHECKPOINT DUE" is the nudge: context has passed 80% of
`autoCompactWindow` and `~/.claude/checkpoints/<session>.md` is older than that
crossing. It repeats after every tool call until the file is written. After a
compaction, the checkpoint comes back verbatim with the session-start audit verdict,
and "WARN (R8, context_hygiene)" means it was missing, stale or over 8,000 chars.
Neither entry can wedge a session if the script goes missing: exit 2 on
`PostToolUse` only shows stderr to Claude, and on `SessionStart` only to the user
(hooks.md, "Exit code 2 behavior per event"). **There is deliberately no
PreCompact entry** - there, exit 2 blocks the compaction and at the context limit
the request fails. *(SUPERSEDED 2026-10-04, R13. That reasoning treated the
`autoCompactWindow` trigger as if it were the hard limit. Per hooks.md (fetched
2026-10-04), a block on a proactive auto-compaction is skipped and the conversation
continues. Only a compaction at the model's real limit fails. A PreCompact entry now
exists; it gives way at a ceiling well below that limit and is launcher-wrapped, so a
missing script cannot block. See "R20 gates" below. The 80% line above is also
superseded there.)* Per-compaction record: `~/.claude/checkpoints/compactions.log`,
columns now, session, window, ref, written, status, chars. Two transcript facts
measured on the first live compaction (2026-09-23, n=1) shape the code: **the
compact_boundary record is not yet on disk when the `SessionStart` hook runs** (it is
written in one batch with the hook's output), so the hook cannot read the trigger or
size and does not try; and **the transcript is not in time order** (that `/compact`
re-appended 117 older records, same uuids), so every segment decision is by timestamp
and never by file order.

**R20 gates (added 2026-10-04).** The 80% nudge left 24 of 99 compactions with a
checkpoint that was stale or missing [M: compactions.log, 2026-09-23..10-04]. It fired a
median of 2 calls before the compaction [M, n=102 compactions since 2026-09-23]. The lines
are now fixed gaps below the point where auto-compaction really fires: `TRIGGER_GAP`
34K under the window [M: auto preTokens min 166,234 at 200K, n=101]. At 200K the lines
are: due 126K, gate 146K, trigger about 166K, ceiling 256K [D]. All four layers read one
definition, `checkpoint_due()`:
1. `posttooluse` - the nudge, from the due line (was 80%). The last 40K before a
   compaction held a p10 of 9 calls [M], and on-time writes took at most 6.
2. `pretooluse` (`PreToolUse`, no matcher). From the gate line, every tool is denied
   except Write/Edit/MultiEdit/Read of the checkpoint path. A tool result starting
   "R20 GATE (context_hygiene)" is this layer. Only 2 of 3,145 calls grew more than
   20K [M].
3. `stop` - blocks the end of the turn once while the checkpoint is overdue, and honours
   `stop_hook_active`.
4. `precompact` (`PreCompact`, matcher `auto`). Blocks an auto-compaction while the
   checkpoint is overdue; Claude Code skips that compaction and carries on. It gives way
   at the ceiling (trigger + 90K; a design bound, not a measurement) so the session
   never runs into the hard limit. A manual `/compact` is never blocked.

**The commit nudge (added 2026-11-01), a nudge and never a gate.** `posttooluse` also
fires on a commit or push that succeeds past the due line while `checkpoint_due()` is
quiet: the checkpoint is in time, and now out of date. `commit_behind()` stays outside
`checkpoint_due()` on purpose, because inside it every late commit would arm layers 2-4.
It reuses `TASK_END`, in Bash or PowerShell, and skips subagents and any command naming
`.claude/checkpoints`. It keeps no state, so each commit or push gets one nudge. The text
tells the model to wait if another commit or push is its very next step. The reason and
the evidence are in CHANGELOG 2026.11.01.

Every deny and block is appended to `~/.claude/checkpoints/gate.log`, with columns now,
session, event (`pretooluse-deny`, `stop-block`, `precompact-block`,
`precompact-gave-way`, plus `commit-nudge`, which blocks nothing), ctx and window. **The escape hatch when the checkpoint cannot be
written:** Stop blocks only once, and Bill's `/compact` always runs. After a compaction,
`sessionstart` WARNs if the PreCompact gate gave way. **This changes what "fresh" means
in compactions.log:** from 2026-10-04 it means written after the due line (126K at 200K),
not after 80%. Rows before that date use the old line.

**The two new entries run through a launcher, not the bare script:**
`python -c "import os,runpy,sys;p='C:/Users/wkcol/.claude/hooks/context_hygiene.py';sys.argv[0]=p;sys.path.insert(0,os.path.dirname(p));os.path.exists(p) and runpy.run_path(p,run_name='__main__')" <mode>`.
On these two events, exit 2 from a missing script would deny every tool or block every
compaction. With the file missing, the launcher exits 0 and prints nothing [M:
test_hygiene.py launcher checks, plus the live check below]. The constants and their
basis are in the script's docstring; `trigger_growth.py` in `C:\sandbox\token_replay`
measured them.
*(SUPERSEDED 2026-10-18: these two entries and the other ten now use the launcher under "One
hook launcher" below. It still exits 0 on a missing file, but prints a `HOOK MISSING`
`systemMessage` instead of nothing, R8.)*
**Live check (2026-10-04):** the exact argv from settings.json, with the real 200K window
and a temp checkpoint dir, passed 9 of 9. Bash at 170K with no checkpoint was denied.
A Write of the checkpoint was allowed. 140K was allowed. auto/manual/260K PreCompact
returned block/allow/gave way. A fresh checkpoint allowed both. A missing script gave
exit 0 and silence. Each run took 26-49 ms [M, n=9].

## From "`model_router.py` + `ha-gate` agent - the Sonnet/Opus split (added 2026-09-19, RETIRED 2026-09-21)"

**Retired because it cost more tokens than it saved.** It was a `PreToolUse`
`Bash` hook that denied the five mechanical gate scripts (`gate.py`,
`ha_audit.py`, `validate_ha.py`, `gen_reference.py`, `export_dashboards.py`) on
the Opus thread and routed them to a `model: sonnet` subagent, to keep their
output out of the main context. Its premise, "six reruns of a 60-line gate", was
never measured before it was built. Measured 2026-09-21 over the main-thread
transcripts of 2026-08-21..2026-09-21:

- **What one spawn cost:** median 20,946 cache-write + 61,017 cache-read tokens
  [M, n=4 ha-gate transcripts, all 2026-09-19]; the smallest total was 71,192
  [D: 19,565 + 51,627]. The cost is fixed: every spawn starts cold, loads the
  system prompt, tools and CLAUDE.md, and re-reads them on each tool call.
- **What it kept out of Opus:** `gate.py` output median 661 chars, max 2,907
  [M, n=45 non-sandbox runs]; no routed script printed more than 4,714 chars
  [M, n=515 non-sandbox runs]. A delegated call still put a median 836 chars of prompt
  and returned verdict into the main thread [M, n=6 Agent calls].

So each run saved a few hundred chars of Opus context and spent 70K+ Sonnet
tokens doing it. The proposal that prompted the measurement - extending it to
`C:\sandbox` - would only have added spawns: 110 sandbox runs, median 1,234
chars each [M, same window].

**The lesson:** delegate to a subagent for token savings only when the output it
hides is far larger than a spawn's fixed cost, and measure the output before
building. The safety argument was sound and is not why it went: `gate.py`
generates its verdict string, so a cheaper model transcribing it could not
upgrade an assurance level.

**Removed 2026-09-21 (Bill authorised), in this order:** the `settings.json`
entry first, then `~/.claude/agents/ha-gate.md`, then `model_router.py` from
`~/.claude/hooks/` and `H:/.claude/hooks/`, with `test_model_router.py`. The H:
copies were never committed; the source survives only in the 2026-09-19 session
transcripts. The settings edit took effect mid-session - a command the router
denies ran unrouted right after it [M, n=1 probe, and the saved router denied the
same command] - so the files could go in the same session.

## From "`read_guard.py` - whole-file Read guard (added 2026-10-04)"

- **Live, 2026-10-04 [M, n=1 each]:**
  - A whole Read of a 25 KB file was denied; the identical repeat was allowed and
    returned the full file, untruncated.
  - A partial Read satisfied Edit's read-first precondition even for a line
    outside the range read, so the guard never forces a whole read before editing.

## From "`bash_guard.py` - doubled-backslash Bash guard (added 2026-10-11)"

- **Live, 2026-10-11 [M, n=1 each]:** a command with a doubled backslash was
  denied with the guard's message and logged; the same command with one
  backslash ran.
- **Premise re-tested 2026-12-07 (Bill's OK), VS Code extension 2.1.337 [M,
  n=1 per form]:** guard moved aside for one Bash call, then restored (cmp
  identical to the H: copy; its next deny logged at 09:09:47). Through the
  Bash tool, `a`+two backslashes+`b` arrived 3 chars long in single quotes,
  in a quoted heredoc (4 with its newline) and as a `python -c` argument, and
  four backslashes in double quotes arrived as 3 chars; the same four forms run
  from a file (`C:/sandbox/bash_guard/probe_1207.sh`) gave the intact 4/5/4/4.
  The collapse is still in the tool, not bash or MSYS, so the guard stays; the
  remedy for the deny rate is the habit (code needing a doubled backslash goes
  in a file), as the 2026-10-18 ledger row says.

## From "One hook launcher for every entry (added 2026-10-18)"

- **Install, 2026-10-18 [M, n=12 comparisons]:** FAILS: 0 against the installed file.
  Only the 12 `args` lists changed, and reversing them gives the 7,420-byte file from
  before the install. That file is the rollback:
  `C:/sandbox/hook_launcher/settings.orig.json`. The auto-mode classifier blocked
  the install as Self-Modification despite Bill's authorisations in chat. It went
  in once Bill turned auto mode off.

- **Install, 2026-12-12 [M, n=18 comparisons]:** FAILS: 0 against the new file,
  built in `C:/sandbox/settings_1212/`. Fault test, with bash_guard's `command`
  set to `C:/Python314/nope/python.exe`: FAILS: 3 on the new test, FAILS: 0 on
  the old one. Reversing every intended edit (14 commands, the matcher, the
  timeout, `statusLine`, 11 deny rules added, 10 removed, 19 allow rules removed)
  gives the pre-install file byte for byte. That file is the rollback:
  `C:/sandbox/settings_1212/settings.orig.json`. The auto-mode classifier let
  this install through. Live afterwards, `bash_guard.py` blocked a doubled
  backslash under the pinned path, and `claude doctor` reported no rule that "may
  not work as written".

## From "`doc_guard.py` - read the area's doc before its first edit (added 2026-10-25)"

- **Live, 2026-10-25 [M, n=1 each]:** a Write to `H:/dashboards/views/` was denied
  with the guard's message; a Write under `~/.claude/hooks/`, after this file was
  Read, ran and logged `allow-read`.
- **Live, 2026-12-11 [M, n=1 each, the deployed file run as the launcher runs it,
  state in a temp dir]:** a transcript holding only a Grep of this file -> deny,
  logged `deny-search-only`; this session's transcript, which holds a `sed` range
  read of it -> silent, `allow-read`; a Grep of `docs/dashboards.md` before a
  dashboards edit -> silent. R13: the first deny message put its note mid-sentence
  ("...around them of that doc since..."); the live check showed it, and it was
  fixed before this was written.
- **Replay [M, `C:/sandbox/doc_guard/replay.py`, 108 main-thread sessions
  2026-08-01..10-25]:** 0 dashboards edits before the install; 7 hooks/settings
  edits in 3 sessions, 3 of which would have been denied, in 2 sessions. A backstop
  that rarely fires.
- **Cost [M]:** median 35 ms per edit outside the areas (n=15, min 32, max 56);
  finding the doc in a 92.0 MB transcript took 75 ms (n=1).
- **Install:** `C:/sandbox/doc_guard/make_settings.py` adds the bare entry,
  `hook_launcher.py` rewrites it, and `--undo` gives back the 12,114-byte file from
  before, which is the rollback: `C:/sandbox/doc_guard/settings.orig.json`. The
  auto-mode classifier did not block the write this time.
