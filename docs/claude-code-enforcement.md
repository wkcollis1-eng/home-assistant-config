# claude-code-enforcement

How the hooks, deny rules and settings that enforce CLAUDE.md are wired,
why they live on C:, and how to test them.

Moved verbatim out of CLAUDE.md on 2026-09-16 so it loads only when
needed. "Above"/"below" in this text may point into CLAUDE.md.

---

### Wiring notes (moved verbatim from CLAUDE.md 2026-10-04)

"This file" below means `H:/CLAUDE.md`.

- **This file loads only because `~/.claude/CLAUDE.md` contains `@H:/CLAUDE.md`.**
  The project root is `C:\Users\wkcol`, so a CLAUDE.md on `H:` is never
  auto-loaded. If `H:` is not mounted the import fails silently; the
  SessionStart audit hook is what reports `H:` missing.

The four other notes that stood here (hooks run from C: on purpose, settings
load only from `~/.claude/settings.json`, deny rules run before hooks, the hook
guard sees Write/Edit only) are stated in full in the next section. The short
copies were removed on 2026-12-11 (R10: never a second copy).

### Hooks, deny rules and settings (from SESSION PROTOCOL)

**The hooks run from `C:` on purpose - do not "fix" this by moving them
into the repo.** They were briefly moved to `H:/.claude/hooks/` on 2026-08-25
so they would be version-controlled alongside the config they guard. That made
`ha_audit_gate.py`'s "H: is not mounted, say so and stop" message UNREACHABLE:
if H: is gone, python cannot open the script at all, exits before a line of it
runs, and Claude Code treats that as a non-blocking error - so the session
starts in silence, which is the precise failure that message exists to prevent.
**A guard that lives on the drive it guards cannot report that drive missing.**
They run from `~/.claude/hooks/` (local, always startable); `H:/.claude/hooks/`
holds the tracked source, and `deploy_drift()` compares the two at every
session start so the pair cannot silently diverge.

**FOR THE FILE TOOLS, DENY RULES RUN BEFORE HOOKS, so `ha_guard.py` is the
BACKSTOP, not the primary.** Do not be surprised that it almost never fires. Proven end-to-end
2026-08-26: an `Edit` on `H:/PACKAGES.md` is refused by the permissions layer
with *"File is in a directory that is denied by your permission settings"* and
the hook never runs. The hook's far more useful message - the one naming
`entity_notes.yaml` and `gen_reference.py` - is therefore NOT what you will
normally see.

*Narrowed 2026-12-12 (review B1):* the heading said this of deny rules in
general, and in general the order is the other way round. PreToolUse hooks run
before the permission prompt, a hook's decision cannot bypass a deny or ask
rule, and a hook that exits 2 stops the call before any rule is evaluated [S:
code.claude.com/docs/en/permissions.md, "Extend permissions with hooks" and
"Precedence among rules, hooks, and mods", fetched 2026-12-12]. "Validation
rejections ... happen before hooks run", whereas "Permission denials fire
`PreToolUse`" [S: hooks.md, "PostToolUseFailure"]. A plain rule denial would
therefore have let `ha_guard.py` block first with its own message, so the
2026-08-26 refusal is read as the file tools' path check rejecting the input
before any hook [I: falsified by `ha_guard.py`'s BLOCKED message on an Edit of a
path that an Edit deny rule also covers]. Bash goes the other way:
`bash_guard.py` runs, and can exit 2, before any Bash deny rule is checked.

Both layers now cover every path form (5 `Edit` deny rules each for `H:/...`,
`//h/...` and the `//10.0.0.210/config/...` UNC form the H: rules do not match,
plus the hook covering `h:/`, `/h/` and the UNC). That redundancy is deliberate
and is NOT R10: **a well-formed rule anchored to the wrong path form gets no
warning from anything** (see "Path forms" below), so a path could go unprotected
with nothing saying so. The hook is what catches that.

*Corrected 2026-12-12 (review B2, R13):* this said "10 deny rules for `H:/...`,
10 for the UNC form" and that "a malformed permission rule is silently DROPPED,
not reported". Half of each 10 were `Write(path)` rules, which Claude Code
accepts and never matches: only `Edit(path)` and `Read(path)` rules are checked,
and an `Edit` rule covers every built-in editing tool [S: permissions.md,
"`Write(path)`, `Glob(path)`, and `Grep(path)` rules don't match"; M: probe p4
below; M: `claude doctor` listed all 10 as "not matched by file permission
checks"]. Bill had them removed 2026-12-12, which changes no protection. A
malformed rule is now reported: a "Settings Warning" at interactive start, the
entry skipped and the rest of the file kept [S: settings.md, "Fix a broken
settings file"]. `claude -p --settings` with `Edit(x) x` printed it on stderr as
"Malformed Tool(content) rule" and skipped it in text mode, and printed nothing
on stderr with `--output-format json` [M, n=1 each, 2.1.346, 2026-12-12].

**Six `Read` deny rules cover the secrets** (2026-12-12, review A6, Bill):
`secrets.yaml`, `esphome/secrets.yaml` and `.storage/auth*`, each as `//h/...`
and `H:/...`. A Read deny also blocks Edit and Write on that path, NotebookEdit
excepted [S: permissions.md, "Read and Edit"]. A script that opens the file
itself, as the `yaml.safe_load` recipes in `docs/off-host-access.md` do, is not
affected [S: same section, WARNING box]. There is no UNC form: a read from a
network path prompts even when a rule would allow it [S: permission-modes.md,
"How the classifier evaluates actions"].

**No allow rule may install settings or hooks** (2026-12-12, review A1, Bill).
An allow-rule match resolves before the auto-mode classifier sees the call [S:
permission-modes.md, same accordion, step 1]. Four allow rules (`cp
settings.new.json ...tmp-launcher`, `mv ...tmp-launcher
~/.claude/settings.json`, and a `cp` each into `~/.claude/hooks/` and
`/h/.claude/hooks/`) therefore let a settings or hook file be replaced without a
prompt. `~/.claude` is a protected path, but the docs do not say whether a
`cp`/`mv` destination counts as a protected-path write [S: by absence]. They went,
together with 15 one-off allow rules left by past sessions (one flagged by
`claude doctor`): 29 became 10. Do not re-add an allow rule that writes under
`~/.claude/` or `H:/.claude/`.

**HOW TO TEST A DENY RULE.** `claude doctor` reports rejected entries and rules
that cannot match (the `Write` rules above), but not a valid rule anchored to the
wrong path (corrected 2026-12-12: this heading said doctor tells you nothing).
Attempt the edit and read *which* message comes back:

| response | meaning |
|---|---|
| "denied by your permission settings" | the deny rule is live |
| `BLOCKED: ... GENERATED by scripts/gen_reference.py` | the deny rule was DROPPED; the hook caught it |
| the edit succeeds | BOTH layers are gone - fix immediately |

Permission changes take effect mid-session; no restart needed (verified
2026-08-26 by adding the UNC rules and hitting them on the next call).
Re-run the test for every path form after any Claude Code update
(`autoUpdatesChannel: "latest"` can change rule matching unannounced), and run
it on the build the session uses: the VS Code extension's own `claude.exe`
(2.1.346 on 2026-12-12), not the `claude` on PATH (2.1.314, last updated
2026-10-30) [M: `claude doctor` on each].

**Path forms** (added 2026-12-12, review B4). The documented grammar has four:
`//path` absolute, `~/path` from home, `/path` relative to the settings file
(for `~/.claude/settings.json`, under `~/.claude/`), and `path` or `./path`
relative to the current directory. On Windows a path is converted to POSIX form
before matching, so `C:\x` becomes `/c/x` [S: permissions.md, "Read and Edit"].
Read that way, `Edit(H:/PACKAGES.md)` is cwd-relative and
`Edit(//10.0.0.210/config/...)` is the absolute path `/10.0.0.210/...` [I]. Both
work anyway, which the docs do not promise, so the documented `//h/...` form now
stands beside them. Probes [M, n=1 each, 2026-12-12, build 2.1.346, `claude -p`
from an empty scratch folder with `--setting-sources project`, so no user
settings or hooks load; `--settings` holding the rule, `--add-dir H:\`,
`--allowedTools Write`, haiku; scored from the JSON `permission_denials`]:

| case | deny rule | write to | result |
|---|---|---|---|
| p0 | none | `H:/probe_1212_p0.md` | written |
| p1 | `Edit(//h/probe_1212_p1.md)` | `H:/probe_1212_p1.md` | denied |
| p2 | `Edit(H:/probe_1212_p2.md)` | `H:/probe_1212_p2.md` | denied |
| p3 | `Edit(//10.0.0.210/config/probe_1212_p3.md)` | the same UNC path | denied |
| p3c | none | `//10.0.0.210/config/probe_1212_p3c.md` | written, at `H:/`; a write to a network path does not prompt |
| p4 | `Write(//h/probe_1212_p4.md)` only | `H:/probe_1212_p4.md` | written: the `Write` rule is inert |

Every denial read "File is in a directory that is denied by your permission
settings." `--bare` would load less, but it needs an API key and does not use
the subscription.

**Settings live in `~/.claude/settings.json`, not a project file**, because
this session's project root IS `C:\Users\wkcol` - which is also HOME, so that
one file serves as both. A project-scoped settings file under `H:` never
loads, and moving the hooks there on 2026-08-25 silently disabled every hook
and every deny rule until it was caught. Scope advice that is correct in
general was wrong here, and nothing announced it.

**Hooks wait for workspace trust** (added 2026-12-12, review B6). An interactive
session holds back hooks from every settings file, `~/.claude/settings.json`
included, until the trust dialog for the folder is accepted; `-p` and SDK
sessions treat the folder as trusted [S: hooks.md, "Workspace trust"]. A session
started in the home folder, as this one is, holds that trust for the session
only and does not save it, and the VS Code extension asks in a dialog titled
"Trust this folder in Claude Code?" [S: permissions.md, "Project allow rules and
workspace trust"]. So the SessionStart audit runs only after trust is given. On
2026-12-12 `~/.claude.json` held two keys for HOME, `C:/Users/wkcol` with
`hasTrustDialogAccepted: false` and `C:\Users\wkcol` with `true` [M, n=1 read],
and this extension session's SessionStart audit ran [M]. Whether the
extension showed the dialog, and which key it reads, was not observed.

**The hook guard sees the Write/Edit TOOLS only.** A write through Bash
bypasses it; the Stop gate is the backstop, because it catches the consequence
however the edit was made. The deny layer reaches a little further (2026-12-12,
review B5): Read and Edit deny rules also apply to Bash redirect targets and to
file commands Claude Code recognises, such as `cat`, `head`, `tail`, `sed` and
`tee`. A script that opens files itself (`python x.py`) gets past both layers
[S: permissions.md, "Read and Edit", WARNING box]. The OS-level Bash sandbox
that would limit that runs on macOS, Linux and WSL2, not native Windows [S:
sandboxing.md], so the Stop gate stays the backstop.

*Corrected 2026-08-25:* until that date the Stop gate could not stop anything.
It emitted `systemMessage` only, which prints and lets the turn end - so the
sole backstop behind the Bash bypass was a printed line. It now returns
`{"decision": "block", ...}` and genuinely blocks, standing down after two
consecutive blocks so a broken gate cannot wedge a session. It also now watches
`dashboards/`, which it did not: editing `dashboards/views/*.yaml` never moved
its mtime stamp, so the gate silently skipped on the one surface this file
calls "the one place a broken entity is completely silent".

*Narrowed 2026-10-11:* the Stop gate blocked on ANY WARN, while DEFINITION OF
DONE step 2 asks only that the WARN count not rise; 85 of its 105 blocks in 30 d
named only the standing `open-question` WARN [M, transcripts], which no session
can fix. Session start now runs `ha_audit.py --baseline
~/.claude/hooks/.state/audit_baseline_<session id>.json --log <file>` once (an
audit takes 7.4 s [M, n=1]), and Stop runs `--baseline` against that file: it
blocks on any FAIL (never baselined) or a NEW WARN. With no baseline - no session
id, or a file that is missing, unreadable or vanished mid-run - it blocks on
every WARN, as before. (Until 2026-11-29 a session opened by `/clear` had no
baseline either: the matcher was `startup|resume`, then `startup|resume|clear`.
Until 2026-12-12 a forked session had none, for the same reason; the matcher is
now `startup|resume|clear|fork`, every documented source but `compact`, which
continues a session that already has its baseline [S: hooks.md, matcher table].
A real fork has not yet been observed to write its file.)
Tests: `python .claude/hooks/test_audit_baseline.py` (16 cases, a fake
audit that follows the CLI contract) and `mutate_audit_baseline.py` (9 mutants).

*Narrowed again 2026-12-07 (Bill):* 40 of 42 Stop blocks in the 30 d to 12-06
named only an `open-question` the same session had just filed under R14 [M,
transcripts, `stop_blocks.py`]. `ha_audit.py --baseline` now prints a NEW
`WARN|open-question|` key as `ASKED` and leaves it out of the NEW count and the
exit code (`_BASELINE_EXEMPT`), so the Stop gate and `gate.py` step 2 both stop
blocking on it; the hook file is unchanged. `open-questions-malformed`, every
other NEW WARN and any FAIL still block. Proof: `test_ha_audit.py` ENV case
`f_baseline_asked` (5 cases; the pre-change audit and 3 mutants each fail it),
and the deployed hook end to end on a sandbox tree (own question: no block;
pre-change audit on the same tree: block; plus dashboard-not-pasted: block)
[M, n=1 each, `C:/sandbox/oq_exempt_1207/`].

**`deploy_drift()` checks every deployed hook** (corrected 2026-09-16). It
compared only `ha_audit_gate.py` with its own tracked copy, so the other hooks
could drift, or run with no tracked copy at all, with nothing said. The
session-start output now names each deployed `*.py` that is `(differs)` or
`(no tracked copy)`. Tests: `python .claude/hooks/test_deploy_drift.py`.
**To change any hook:** edit it in `C:\sandbox`, copy it to BOTH
`H:/.claude/hooks/` and `~/.claude/hooks/`, then `cmp` the copies.

**`memory_index_size()` sizes MEMORY.md at session start** (added 2026-10-26). It
prints one line when the auto-memory index passes its 6,500 B budget, has a line
over 170 chars, or nears the loader's 200-line / 25 KB cut (from 180 lines or
22,500 B). It is silent otherwise, and prints `MEMORY INDEX CHECK DID NOT RUN`
when it cannot read the file. It reads `memory/MEMORY.md` beside the session's
transcript. The caps and their reasons are in the script's docstring. Tests:
`python .claude/hooks/test_memory_index_size.py` (prints `FAILS: 0`), then
`python .claude/hooks/mutate_memory_index.py` (prints `MUTATIONS MISSED: 0`).

### `context_hygiene.py` - the stale-session pause (added 2026-09-16)

**Current behaviour** [M: read from `~/.claude/settings.json` and the script on
2026-12-11]. The dated paragraphs after this block are the history and the evidence,
kept as written; where one disagrees with this block, this block is current.
- **Six settings entries, all through the one hook launcher.** A missing script prints
  `HOOK MISSING` and blocks nothing. They are `UserPromptSubmit`, `Stop` (after
  `ha_audit_gate.py stop`), `PostToolUse` and `PreToolUse` (no matcher),
  `SessionStart` matcher `compact`, and `PreCompact` matcher `auto`.
- **To remove or rename it:** delete every settings entry that names
  `context_hygiene.py`, then the file.
- **Stale-session pause** (`userpromptsubmit`): at 60 idle minutes (`IDLE_MIN`) with
  150K or more of context (`MIN_CONTEXT`), the prompt is paused once per idle spell
  ("Paused once (context_hygiene)"). Send it again to go on.
- **Task-end nudge** (`stop`): after a turn with a successful `git commit` or `git push`
  at 80K or more (`NUDGE_MIN`), a one-line new-conversation suggestion. Never blocks.
- **R20 lines** are fixed gaps from the auto-compaction trigger, the window minus 34K
  (`TRIGGER_GAP`): due = trigger - 40K, gate = trigger - 20K, ceiling = trigger + 90K.
  At a 200K window: due 126K, gate 146K, trigger about 166K, ceiling 256K [D]. All four
  layers read `checkpoint_due()`:
  1. `posttooluse`: "R20 CHECKPOINT DUE" after every tool call from the due line until
     the checkpoint is written.
  2. `pretooluse`: from the gate line, every tool is denied except Write, Edit,
     MultiEdit and Read of the checkpoint ("R20 GATE (context_hygiene)").
  3. `stop`: blocks the end of the turn once while the checkpoint is overdue.
  4. `precompact`: blocks an auto-compaction while overdue (Claude Code skips it and
     carries on), and gives way at the ceiling. A manual `/compact` is never blocked.
- **Commit nudge** (`posttooluse`): a commit or push past the due line, while the
  checkpoint is otherwise on time, says it is now out of date. One per commit; never a gate.
- **After a compaction** (`sessionstart`): the checkpoint is re-injected verbatim with
  the session-start audit verdict. "WARN (R8, context_hygiene)" means it was missing,
  stale or over 8,000 chars (`CKPT_MAX`), or that the PreCompact gate gave way.
- **Logs:** `~/.claude/checkpoints/compactions.log` (a row per compaction) and
  `gate.log` (each deny, block, give-way and commit nudge).
- **Tests:** `python .claude/hooks/test_hygiene.py` -> `FAILS: 0`, then
  `python .claude/hooks/mutate_hygiene.py` -> `MUTATIONS MISSED: 0` (both ran clean
  on 2026-12-11).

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

### `model_router.py` + `ha-gate` agent - the Sonnet/Opus split (added 2026-09-19, RETIRED 2026-09-21)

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

`HA_GATE_CONFIG`, `HA_GATE_URL`, `HA_GATE_AUDIT` and `HA_GATE_STAMP` in
`ha_audit_gate.py` and `ha_validate_edit.py` are unrelated: they configure the
audit hooks, and they stay. The `HA_GATE=1` command prefix now means nothing.

---

### `read_guard.py` - whole-file Read guard (added 2026-10-04)

PreToolUse, matcher `Read`, runpy launcher (missing script
-> exit 0).
- **What it denies:** a Read with no `offset`/`limit`/`pages` of a file over
  20,000 bytes that is not an image, PDF or notebook. It denies ONCE per
  (session, file); the identical repeat runs, so no task is ever stuck behind it.
- **Errors:** fail-open, logged as `error`.
- **State and log:** `~/.claude/hooks/.state/read_guard_<sid>.json` (pruned after
  7 days); `read_guard.log`, tab-separated `deny` / `allow-repeat` / `error`.
- **Tests:** in `H:/.claude/hooks/`, `python test_read_guard.py` -> "ALL PASSED"
  and `python mutate_read_guard.py` -> "11/11 caught".
- **Live, 2026-10-04 [M, n=1 each]:**
  - A whole Read of a 25 KB file was denied; the identical repeat was allowed and
    returned the full file, untruncated.
  - A partial Read satisfied Edit's read-first precondition even for a line
    outside the range read, so the guard never forces a whole read before editing.
- **Scoring:** against the CHANGELOG prediction-ledger row dated 2026-10-04.

### `bash_guard.py` - doubled-backslash Bash guard (added 2026-10-11)

PreToolUse, matcher `Bash`, runpy launcher (missing script -> exit 0).
- **Why:** the Bash tool turns every doubled backslash into one before bash
  runs, in any quoting, while the transcript and the hook still see both [M,
  2026-10-11, n=1 per form: single quotes, double quotes, quoted heredoc,
  `python -c` argument]. Of 155 commands holding one, 29 had a Python/shell
  error in the result, against 107 of 5,319 with no backslash (Fisher
  p=2.5e-18); lone backslashes only, 82 of 3,798 (p=0.65): safe [M, all
  main-thread transcripts, `C:/sandbox/token_replay/heredoc_cost.py`]. The
  silent case is the real risk: on 2026-10-10 two stray CRs went into a
  checkpoint with no error. A memory note did not stop it.
- **What it denies:** any Bash command containing two backslashes in a row.
  No repeat-allow: a file written with Write and run is always a way through.
- **Errors:** fail-open, logged as `error`.
- **Log:** `~/.claude/hooks/.state/bash_guard.log`, tab-separated `deny` /
  `error`, with the first 100 chars of the command.
- **Tests:** in `H:/.claude/hooks/`, `python test_bash_guard.py` -> "ALL PASSED
  (26 checks)". `BASH_GUARD_MODULE=<copy>` runs the suite on a mutant; three
  mutants (detection off, fail-open removed, lone backslash firing) all
  failed it on 2026-10-11.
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
- **Scoring:** against the CHANGELOG prediction-ledger row for `bash_guard.py`,
  dated 2026-10-11. That row was withdrawn on 2026-10-18 and re-registered the
  same day: the guard is kept for safety and scored on its deny count, due 2026-11-02.

### `bash_cut_guard.py` - says when a failing command's output was cut (added 2026-12-11)

PostToolUseFailure, matcher `Bash|PowerShell`, launcher form, timeout 10.
- **Why:** with `bashOutputMaxChars` set (see Settings below), a FAILING
  command's output past the cap is cut to its first <cap> chars, with no marker
  and no saved file [M, 2026-12-11, n=1: 8,514 chars at exit 1 arrived as
  "Exit code 1" + 8,000]. The tail (a traceback's last line, gate.py's verdict
  block, a compile error) disappears and the output looks complete: the R8 case.
  The hook cannot bring the tail back. Its `error` field is the text Claude
  already got [S: code.claude.com/docs/en/hooks.md, PostToolUseFailure input].
  It makes the cut visible and names the fix.
- **What it does:** it reads the cap from `~/.claude/settings.json` on every run
  (R10): default 30000, clamped to 4000-128000 [S: 2.1.345
  `claude-code-settings.schema.json`]. It fires when the output after the
  `Exit code N` line is at least the cap long, or holds a
  `[N characters truncated]` marker. It then adds an `additionalContext` note:
  the output was cut, the tail is not shown, so re-run with output sent to a
  file and read the file's tail. Interrupts and other tools are skipped.
- **Errors:** fail-open (exit 0), logged as `error`.
- **Log:** `~/.claude/hooks/.state/bash_cut_guard.log` (`BASH_CUT_GUARD_STATE`
  overrides). Tab-separated `fire` lines give the tool, body length, cap,
  `cap`/`marker`, and the first 100 chars of the command. The three lines dated
  2026-12-11 19:41:08, 19:41:22 and 19:42:17 are the live tests below; leave
  them out of any score.
- **Tests:** in `H:/.claude/hooks/`:
  - `python test_bash_cut_guard.py bash_cut_guard.py` -> "FAILS: 0" (18 cases,
    the floor and ceiling clamps both ways, one log line per fire).
  - `python mutate_bash_cut_guard.py bash_cut_guard.py test_bash_cut_guard.py`
    -> "SURVIVORS: 0 of 10".
  - `test_hook_launcher.py` carries one firing and one silent payload for the
    event -> "18 real-hook comparisons; FAILS: 0".
- **Live, 2026-12-11 [M, n=1 each]:**
  - A Bash command printing 8,500 chars at exit 1 fired, and its tail was cut.
  - A short failure stayed silent and logged nothing.
  - A PowerShell failure carrying the marker fired. Its first message said "no
    marker" even on a marker fire (R13: my error). The message is now per path,
    and it was re-verified live.
- **Rate:** 10 failing outputs over 8,000 chars in 988 failing results, from
  2026-09-18 to 12-12 UTC [M, `C:/sandbox/token_replay/bash_cap_sweep.py`]. No
  failing output exceeded 11,000 chars. Expect about one fire a week at cap 8000
  [D: 10 / 12.1 weeks].

### One hook launcher for every entry (added 2026-10-18)

Every hook entry in `~/.claude/settings.json` runs `python -c <launcher> <mode>`,
not `python <script> <mode>`, with `python` written as `C:/Python314/python.exe`
since 2026-12-12 (below). Source: `H:/.claude/hooks/hook_launcher.py`. Its `CODE`
is the launcher, and `python hook_launcher.py <in> <out> [<python.exe>]` rewrites a settings file
after checking that the file round-trips.
- **Why:** eight entries called their script bare. Python exits 2 on a missing or
  renamed script, and that blocks every prompt on `UserPromptSubmit` and every
  stop on `Stop` (see "It fails open" above). The four in the 2026-10-04 launcher
  skipped silently, which R8 forbids.
- **Script present:** it runs as `__main__`, exactly as `python <script>` would:
  same argv, `__file__`, `sys.path[0]`, stdin, stdout and exit code. The cwd
  entry that `-c` puts on `sys.path` is dropped before any import, so a stray
  `json.py` in the cwd cannot shadow the stdlib.
- **Script missing:** exit 0 and a JSON `systemMessage`: "HOOK MISSING: <path> -
  copy it back from H:/.claude/hooks, or remove its entries from
  ~/.claude/settings.json (H:/docs/claude-code-enforcement.md)".
- **To remove or rename a hook:** delete its settings entries first, then the file.
  In the other order nothing blocks, but every event prints the HOOK MISSING
  line until the entries go.
- **Adding a hook:** its entry goes through the launcher too. Write the entry bare,
  then rewrite the file with `hook_launcher.py`; entries already in launcher form
  come out byte-identical. Then run the test.
- **Tests:** in `H:/.claude/hooks/`, `python test_hook_launcher.py <old settings>
  <new settings>` -> `FAILS: 0`. Part 1 is the probe (`hook_launcher_probe.py`:
  exit 0, exit 2 and an uncaught exception, plus a missing script). Part 2 has five
  mutants, each of which must fail part 1. Part 3 runs every real hook under the old
  and new argv with the same payload, in a temp home. `ha_audit_gate.py` is skipped
  because it runs the live audit; the probe covers how its argv is passed.
  Since 2026-10-25 `doc_guard.py` gets a third Write payload, a dashboards path:
  it is silent on the other two, which made its comparison vacuous. Each run
  gets its own `DOC_GUARD_STATE`, or the old argv's deny would turn the new
  argv's run into an `allow-repeat`.
- **Install, 2026-10-18 [M, n=12 comparisons]:** FAILS: 0 against the installed file.
  Only the 12 `args` lists changed, and reversing them gives the 7,420-byte file from
  before the install. That file is the rollback:
  `C:/sandbox/hook_launcher/settings.orig.json`. The auto-mode classifier blocked
  the install as Self-Modification despite Bill's authorisations in chat. It went
  in once Bill turned auto mode off.
- **Interpreter pinned, 2026-12-12 (review A3, Bill):** every entry and the
  `statusLine` name `C:/Python314/python.exe`, not bare `python`. That day `where
  python` listed a WindowsApps Store redirector second on PATH [M], and if
  `python` stops resolving every hook stops at once: a hook that cannot start is
  a non-blocking error unless `onFailure` is set [S: hooks.md, "Block the action
  when a hook fails"]. The third argument writes the path. It must exist and use
  `/` with no spaces, and a re-run without it leaves an existing pin alone. After
  a Python upgrade, re-run with the new path, then the test. The test now starts
  each side's own `command`. Until that day it ran bare `python` for both, so a
  pinned path that did not exist passed it.
- **`onFailure: "block"`** (v2.1.295 and later) makes a failure to start block,
  on every event except `Stop`, `SubagentStop`, `TaskCompleted` and
  `TeammateIdle` [S: same section]. It does not replace the launcher, which exits
  0 on a missing script, so `onFailure` never sees that case. It is not set; per
  guard, that is Bill's choice. Claude Code now also treats a `Stop` hook whose
  stdout is blank and whose stderr says `No such file` as a non-blocking error [S:
  hooks.md, "Exit code output"]. A `UserPromptSubmit` hook from user settings
  still blocks on exit 2, and that is the case the launcher is for.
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

### `doc_guard.py` - read the area's doc before its first edit (added 2026-10-25)

PreToolUse, matcher `Write|Edit|NotebookEdit` (shared with `ha_guard.py`), launcher form,
timeout 10 (2026-12-12, review A5: none was set, so a hang would have held every
edit for the 600 s default [S: hooks.md, "Timeouts"]).
- **Why:** the 2026-10-25 re-cut moved two CLAUDE.md blocks into docs that are read
  on a path trigger. A hook can check a path; a session after a compaction has to
  remember one.
- **Areas:** `H:/dashboards/` except `lovelace/` (`ha_guard.py` walls that) ->
  `docs/dashboards.md`; `.claude/hooks/` and `.claude/settings[.local].json`, under
  `~` or `H:` -> this file. The `/h/`, `/c/` and `//10.0.0.210/config/` forms match too.
- **What it denies:** the first edit in an area per (session, area, compaction) when
  nothing since the transcript's last `compact_boundary` read the doc. The repeat
  runs, so no task is ever stuck behind it. A read is a Read of any range whose path
  is the doc, or a Bash/PowerShell command in which a read verb (`cat`, `sed`,
  `head`, `Get-Content`, ...) comes before the doc in the same `;`/`&`/`|`/newline
  segment, any heredoc body cut off first. A search (the Grep tool, `grep`, `rg`,
  `Select-String`, `sls`) counts in the dashboards area but NOT in the hooks area.
  With no transcript it denies once (`deny-no-transcript`).
- **Searches stopped counting for hooks on 2026-12-11 (Bill).** His review of this
  file found a one-line Grep was enough to pass, and a Grep shows matching lines,
  not the wiring notes or the removal order around them. He approved the hooks area
  only, so `DOCS` carries a per-area flag. A deny where a search of the doc was
  seen logs `deny-search-only`; how often that happens is unmeasured, and the log
  is what will measure it.
- **Errors:** fail-open, logged as `error`.
- **State and log:** `~/.claude/hooks/.state/doc_guard_<sid>.json` (pruned after 7
  days; `DOC_GUARD_STATE` overrides the directory); `doc_guard.log`, tab-separated
  `deny` / `deny-search-only` / `deny-no-transcript` / `allow-read` / `allow-repeat`
  / `error`.
- **Limits:** a Bash write bypasses it, as it bypasses `ha_guard.py`. Any command
  with a read verb beside the doc's path counts as a read, a commit message
  included: it is a reminder, not a wall. In the hooks area `sed -n '/x/p'`,
  `awk '/x/'` and `cat doc | grep x` are searches that still pass.
- **Tests:** in `H:/.claude/hooks/`, `python test_doc_guard.py` -> "ALL PASSED" and
  `python mutate_doc_guard.py` -> "37/37 caught" (27/27 before the 2026-12-11
  change). It mutates a temp copy and runs the
  suite with `-B`: a cached `.pyc` once let two mutants of equal length run the same
  bytecode.
- **R13, three false accepts found before the commit [M, n=1 each]:** the bare name
  `dashboards.md` in a `python -c` counted as a read (the needle is now
  `docs/<name>`); a checkpoint heredoc that only quoted the doc let the first live
  probe Write through (hence the read-verb rule; replayed on that transcript's
  prefix, the old hook runs the Write and the new one denies it); and the mutation
  harness's stale `.pyc`.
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
- **Scoring:** against the CHANGELOG prediction-ledger row for `doc_guard.py`, dated
  2026-10-25, due 2026-11-25.

### `~/.claude/checkpoints/.markdownlint.json` (added 2026-10-04)

`{"default": false}`. markdownlint diagnostics were injected into context after
Edits of R20 checkpoint files: 112 injections, 562,031 chars, in 7 days [M].
- **R2, n=1 each [M]:** an Edit without the config returned 31 diagnostics; with
  it, none.
- **Write vs Edit:** a new-file Write returned none even without the config. The
  injections come on Edit.
- **Memory folder (2026-10-18):** the same file in
  `~/.claude/projects/C--Users-wkcol/memory/`. An Edit there returned 3 diagnostics
  before it and none after [M, n=1 each].
- **Global (2026-10-25, Bill: "apply the markdownlint setting"):** VS Code user
  setting `"markdownlint.config": {"default": false}` in
  `%APPDATA%\Code\User\settings.json`. Rollback:
  `C:/sandbox/vscode_settings/settings.orig.json`. Why: 39 injections, 123.9K
  chars in 7 days, all markdownlint; Pylance and Python 0 in 14 days [M,
  `C:/sandbox/token_replay/diag_scan.py`]. A folder `.markdownlint.json` outranks
  the user setting and does not merge with it [S: vscode-markdownlint 0.62.1
  README.md:208-213; M below], so HVAC-Baseline, whose CI runs markdownlint-cli2
  and whose file only disables rules, keeps its lint. The folder copies above
  and in `Documents\EdgewaterHill` are now redundant; kept until Bill decides.
- **R2, n=1 each [M]:** a new file Written then Edited, MD001 and MD012 seeded.
  Scratchpad 2 diagnostics before, 0 after; HVAC-Baseline 2 before, 2 after; a
  sandbox copy of its config 2, and the same plus `"default": true` 2.
- **Probe trap (R13, 2026-10-25):** a repeat Edit of a probe file proves nothing.
  Claude Code reports only diagnostics absent from a PreToolUse baseline (same
  message, code and severity, line shift up to the file's line-count change), and
  every probe Edit stopped after 750 ms with "the editor sent no update" [S:
  extension.js 2.1.310 `findNewDiagnostics`, `areDiagnosticsEqual`; M:
  `Claude VSCode.log`]. Four repeat-Edit probes went silent on both sides of the
  change, HVAC included. Probe with a NEW file: Write, then Edit.

### Settings `env`, `skillOverrides`, `disableClaudeAiConnectors`, `bashOutputMaxChars`; `spanedit.py` (added 2026-10-04; `bashOutputMaxChars` 2026-12-11)

In `~/.claude/settings.json`:

- **`env.HA_URL`** = `http://10.0.0.210:8123`, so the off-host audit's live check
  reaches HA, not the localhost default at `ha_audit.py:725`. `HA_CONFIG` is
  deliberately absent: without it every script fails loudly, and a default would
  let a forgotten sandbox path hit the live tree. `env` was not visible to the
  session that set it [M, n=1].
- **`skillOverrides`**: `off` hides a synced skill from the model and from
  `/name`; `user-invocable-only` hides it from the model but keeps `/name`;
  `name-only` lists it without its description (2.1.289 binary schema text [M]).
  Off: docx, pptx, xlsx, computer-use, chrome-browser, built-in-browser,
  google-workspace, morning, import-memory, web-artifacts-builder, docs,
  deep-research, and since 2026-10-11 artifact-design, artifact-diagramming,
  artifact-capabilities (see the `Artifact` deny below). User-invocable only:
  pdf, skill-creator. Claude Code only; claude.ai web keeps its own skill
  toggles.
- **`disableClaudeAiConnectors: true`**: the claude.ai connectors (Claude Docs,
  Gmail, Calendar, Drive) are not loaded in Claude Code. Remove the key to get
  them back. Not applied mid-session: they re-listed after a compaction [M, n=1].
- **`permissions.deny`: bare `Artifact`, `ArtifactComments`, `ArtifactData`**
  (2026-10-11, Bill authorised). A bare tool name removes the tool from the
  model's context, not only its calls [S: code.claude.com/docs/en/permissions.md
  line 66]. With tool search on, the definition stays in the request of the
  session that adds the deny, so the saving starts at the next session [S:
  code.claude.com/docs/en/prompt-caching.md, "Denying an entire tool"]. Why:
  1 `Artifact` call in 97 main-thread transcripts [M, transcript scan
  2026-10-11], while the definition rides on every request. Falsifier: the
  CHANGELOG prediction-ledger row of 2026-10-11. To restore: delete the three
  deny entries and the three `artifact-*` overrides.
- **`bashOutputMaxChars: 8000`** (2026-12-11, Bill's OK: a one-week trial). It
  takes effect mid-session, with no restart [M, n=1].
  - **Successful output** over the cap is saved to `tool-results/<id>.txt`, and
    Claude gets only the first 2 KB as a preview [M, n=1 each, Bash and
    PowerShell]. A verdict or summary printed last (gate.py, a passing ESPHome
    compile) is therefore not in the preview: read the saved file's tail before
    quoting it.
  - **Failing output** over the cap is cut silently; `bash_cut_guard.py` above
    flags it.
  - **Choosing the cap:** gross saving [D, replay cited below] falls from
    2.99-3.98 % of input tokens at 4000 to 1.73-2.30 % at 8000 and 1.04-1.38 %
    at 12000 [D, same replay]. Each persisted
    output that Claude has to re-read costs an extra call. Break-even is a
    re-read share f* of 0.27 at 4000, 0.43 at 8000 and 0.54 at 12000 [D: each
    cap replayed over M inputs, 365 sessions and 27,284 shell results,
    2026-09-18 to 12-12 UTC, `C:/sandbox/token_replay/bash_cap_sweep.py`].
    R13: on 2026-12-11 I first tagged these [M]. No cap below 30000 had run
    over that window, so they are a counterfactual and [D]; Bill's review
    caught it. f has not been
    measured [I]. The trial measures it, and the cap is then set from the
    sweep. Falsifier: the CHANGELOG prediction-ledger row of 2026-12-11.
  - **To restore:** delete the line (the default is 30000).
- **`modelSettings.claude-opus-5-5.effortLevel: "high"`** (2026-12-12, Bill's OK:
  a one-week trial; was `xhigh`). The top-level `effortLevel` was deleted: user
  settings ignore it for Opus, Sonnet and Haiku 5.5 and Fable 5.2 [S:
  code.claude.com/docs/en/model-config.md L711, fetched 12-12]. A settings edit
  does not reach the running session [M, n=4 calls]. Falsifier: the CHANGELOG
  prediction-ledger row of 2026-12-12. To restore: set it back to `xhigh`.

`~/.claude/tools/spanedit.py` is a library, not a hook. Use it for any scripted
text edit, above all on a CRLF file (until 2026-10-25 also on an H: `.md`,
where the Edit tool drew markdownlint diagnostics; the global setting above
ended that):

    import sys; sys.path.insert(0, "C:/Users/wkcol/.claude/tools")
    from spanedit import edit, install
    edit(path, [(old, new), ...])             # in place, line endings kept
    edit(live, pairs, out=sandbox_copy)       # build a copy, live untouched
    install(live, sandbox_copy, expect=orig)  # deploy only if live == orig

Its guards and the fault that earned it are in its docstring. Tests:
`python ~/.claude/tools/test_spanedit.py` -> "ALL PASSED (28 checks)".

_Moved verbatim from CLAUDE.md (SESSION PROTOCOL, enforcement table + Aligned skills) on 2026-10-25; the pointer left there names this file. That pointer ("What enforces
the rules") was removed on 2026-11-29, CLAUDE.md tier C; its REFERENCE DOCS row names this file._

### The rules are enforced by three things, and only three

Most of R1-R14 are behavioural; these are the only mechanised levers:

| lever | covers | where |
|---|---|---|
| `ha_audit.py` | R5, R8, R9, R19, and R10's doc-drift class | `scripts/test_ha_audit.py --list` prints the live count - **do not write it down here**; three copies of it drifted before 2026-08-25 |
| Claude Code hooks | "never hand-edit a GENERATED doc", "never edit .storage", running the audit at session start / after any turn that changed `H:`, and R20's checkpoint nudge + re-injection after compaction, MEMORY.md's size at session start (`memory_index_size()`), and reading a moved doc before the first edit in its area (`doc_guard.py`) | `~/.claude/settings.json` + `~/.claude/hooks/` |
| deletion | R10 itself | the R10 answer is always to remove the second copy, never to add a checker that keeps two copies in step |

R1-R4, R6, R7, R11-R14 remain judgement, enforced by the OUTPUT FORMAT making
omission visible - except R14, which became a file on 2026-08-25:
`open_questions.yaml`, which `ha_audit.py` checks as `open-question` (CLAUDE.md
R14, "Mechanised"). Until 2026-12-11 this line read "(see below)" with nothing
below, and a pointer above it sent the reader to this same file; both came
with the 2026-10-25 verbatim move.

### Aligned skills

| skill | gate it owns | local artifact |
|---|---|---|
| `homeassistant-config-validator` | HA YAML, Layers 0–4 | `scripts/validate_ha.py`, `docs/ha-validator-checks.md` |
| `esp-firmware-validation` | ESPHome lambdas → real compile | `esphome/` |
| `engineering-monthly-update` | monthly rollup | `reports/`, archive automations |

`ha_audit.py` is the layer none of the skills cover: it checks that references
**resolve**, that alarms **can fire**, and that the manifest and the config still
agree. A validator answers "is this well-formed"; the audit answers "does this
mean what it claims".
