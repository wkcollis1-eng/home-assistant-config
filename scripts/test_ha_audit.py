#!/usr/bin/env python
"""Two-direction test harness for scripts/ha_audit.py.

WHY THIS EXISTS. R7 says a gate untested against a known-bad input is not a
gate: prove a rule FIRES on an injected fault AND stays SILENT on a clean tree,
both directions, before trusting it. Until 2026-08-24 that was done by hand,
once, per rule - which means it was done for the rule being written and never
again for the ones already there.

It is not hypothetical. On 2026-08-24 the first cut of `rule_doc_ids` was
silently broken: two layers of escaping turned a `\\b` in its regex into a
literal backspace byte, so the pattern could never match and the rule reported
nothing on a tree that contained 17 real faults. Only direction 1 caught it.
A rule that cannot fail spends trust faster than a rule that is wrong.

HOW IT WORKS. The clean baseline is the REAL config, copied to a scratch tree -
not a synthetic minimal one, because a fixture that does not look like the live
house tests a different program. Faults are then injected into a second copy.

WHY ALL FAULTS AT ONCE (by default). The audit takes ~13.5 s per run, so one
fixture per rule would be a 7-minute suite that nobody runs. Injecting every
fault into one tree and asserting each expected rule id appears costs two runs.
The tradeoff is that faults could in principle mask one another, so `--only`
runs a single fault in isolation when a rule is under suspicion.

USAGE
    python scripts/test_ha_audit.py                # both directions, all faults
    python scripts/test_ha_audit.py --only dead-constraint
    python scripts/test_ha_audit.py --list         # coverage report
    python scripts/test_ha_audit.py --keep         # leave trees for inspection

Set HA_URL to include the live statistics-buffer check; without it the audit
correctly reports live-check-skipped (R8) and the harness expects that WARN.
Since 2026-09-18 live-check-skipped is itself a covered rule, so that WARN on
the CLEAN tree is a direction-2 failure, marked ENVIRONMENT: the harness cannot
prove the live check stays silent without reaching HA.

EXIT 0 = every covered rule fired when it should and the clean tree was clean.
"""

import argparse
import http.server
import importlib.util
import io
import os
import re
import shutil
import socket
import subprocess

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None
import sys
import tempfile
import threading

# Default matches ha_audit.py so the two agree when this runs on the HA host
# under shell_command, which sets no environment. Off-host sessions set
# HA_CONFIG explicitly (H:/ over Samba).
SRC = os.environ.get("HA_CONFIG", "/config").rstrip("/")
COPY = [
    "configuration.yaml",
    "automations.yaml",
    "scripts.yaml",
    "scenes.yaml",
    "pipelines.yaml",
    "entity_notes.yaml",
    "CLAUDE.md",
    "ENTITIES.md",
    "AUTOMATIONS.md",
    "PACKAGES.md",
    # CHANGELOG.md added 2026-12-05 for volatile-citation: without it the
    # clean tree itself reports volatile-citation-uncheckable (direction 2).
    "CHANGELOG.md",
    ".HA_VERSION",
    # 2026-12-22, for monthly-csv-row-missing. Named, not reports/ whole: that
    # directory holds a 4.7 MB statistics export.
    "reports/hvac_monthly.csv",
]
# dashboards/ added 2026-08-25. Without it _dashboard_files() returned []
# in BOTH trees, so entity-ref-unresolved and phantom-entity-id were listed
# COVERED while their dashboard path - the surface CLAUDE.md calls the one
# place a broken entity is completely silent - was never exercised in
# either direction.
COPY_DIRS = ["packages", "scripts", "docs", "dashboards"]
COPY_STORAGE = [
    "core.entity_registry",
    "core.restore_state",
    "core.device_registry",
    "core.config_entries",
]


# --------------------------------------------------------------------------
# fault injectors.  each returns None, mutating the tree at `root` in place.
# every one of these is a defect that actually reached the live config, or the
# exact shape of one that did.
# --------------------------------------------------------------------------


def _read(root, rel):
    return io.open(os.path.join(root, rel), encoding="utf-8").read()


def _write(root, rel, s):
    io.open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n").write(s)


def f_dead_constraint(root):
    """A CONSTRAINT naming an entity that does not exist - the shelly typo."""
    s = _read(root, "CLAUDE.md")
    anchor = "NEVER remove inline YAML comments\n"
    assert anchor in s, "CONSTRAINTS anchor moved"
    _write(
        root,
        "CLAUDE.md",
        s.replace(
            anchor, anchor + "NEVER touch sensor.this_entity_does_not_exist\n", 1
        ),
    )


def f_truncated_id(root):
    """A generated doc carrying an id cut mid-name - the gen_reference bug."""
    s = _read(root, "AUTOMATIONS.md")
    m = re.search(r"binary_sensor\.[a-z0-9_]{20,}", s)
    assert m, "no long binary_sensor id in AUTOMATIONS.md to truncate"
    _write(root, "AUTOMATIONS.md", s.replace(m.group(0), m.group(0)[:-1], 1))


def f_generated_doc_stale(root):
    """A generated doc that no longer matches what the generator would write."""
    _write(root, "PACKAGES.md", _read(root, "PACKAGES.md") + "\nhand-edited line\n")


def f_generated_doc_missing(root):
    """A generated doc deleted outright."""
    os.remove(os.path.join(root, "ENTITIES.md"))


def f_entity_ref_unresolved(root):
    """A template referencing an entity that never existed - the 15-night bug."""
    s = _read(root, "configuration.yaml")
    _write(
        root,
        "configuration.yaml",
        s
        + """
# injected by test_ha_audit.py
template:
  - sensor:
      - name: "Audit Test Probe"
        unique_id: audit_test_probe
        state: "{{ states('sensor.audit_test_phantom_entity') | float(0) }}"
""",
    )


def f_choose_without_default(root):
    """A choose: with no default: [] - silent no-op when nothing matches."""
    s = _read(root, "automations.yaml")
    _write(
        root,
        "automations.yaml",
        s
        + """
- id: audit_test_choose_no_default
  alias: Audit Test Choose No Default
  trigger:
    - platform: state
      entity_id: input_boolean.ha_maintenance_mode
  action:
    - choose:
        - conditions:
            - condition: state
              entity_id: input_boolean.ha_maintenance_mode
              state: "on"
          sequence:
            - delay: "00:00:01"
""",
    )


def f_unguarded_shell_command(root):
    """A shell_command fired without the ha_maintenance_mode guard.

    NOTE, found by this harness 2026-08-24: the injector must declare a NEW
    shell_command. The rule computes `called - guarded` per shell_command NAME,
    not per CALL SITE, so adding an unguarded call to a name that is guarded
    somewhere else fires nothing. That is a real limitation of the rule and is
    recorded in CLAUDE.md; this injector deliberately tests only what the rule
    actually covers, rather than papering over the gap by asserting a pass the
    rule cannot deliver.
    """
    s = _read(root, "configuration.yaml")
    _write(
        root,
        "configuration.yaml",
        s
        + """
# injected by test_ha_audit.py
shell_command:
  audit_test_probe_cmd: "echo probe"
""",
    )
    s = _read(root, "automations.yaml")
    _write(
        root,
        "automations.yaml",
        s
        + """
- id: audit_test_unguarded_shell
  alias: Audit Test Unguarded Shell
  trigger:
    - platform: time
      at: "03:17:00"
  action:
    - service: shell_command.audit_test_probe_cmd
  mode: single
""",
    )


def f_entity_note_orphan(root):
    """entity_notes.yaml annotating an entity that no longer exists."""
    s = _read(root, "entity_notes.yaml")
    _write(
        root,
        "entity_notes.yaml",
        s
        + """
sensor.audit_test_orphan_note:
  note: injected by test_ha_audit.py
""",
    )


def f_shell_command_multi_call(root):
    """A SECOND, UNGUARDED call site for a command that is guarded elsewhere.

    This is the exact scenario rule_shell_commands_guarded cannot see: the
    name is already in `guarded` because script.ha_audit guards its own call,
    so `called - guarded` is empty and unguarded-shell-command stays silent.
    The tripwire is the only thing that reports it - which is the point, and
    why this injector asserts on shell-command-multi-call rather than on
    unguarded-shell-command.
    """
    s = _read(root, "automations.yaml")
    _write(
        root,
        "automations.yaml",
        s
        + """
- id: audit_test_second_call_site
  alias: Audit Test Second Call Site
  trigger:
    - platform: time
      at: "03:19:00"
  action:
    - service: shell_command.ha_audit
  mode: single
""",
    )


# --------------------------------------------------------------------------
# injectors added 2026-08-25.  helpers first.
# --------------------------------------------------------------------------


def _add_pipeline(root, block):
    """Splice a raw YAML block in as the first entry under `pipelines:`."""
    s = _read(root, "pipelines.yaml")
    assert "pipelines:\n" in s, "pipelines: anchor moved"
    _write(root, "pipelines.yaml", s.replace("pipelines:\n", "pipelines:\n" + block, 1))


def _add_automation(root, block):
    _write(
        root,
        "automations.yaml",
        _read(root, "automations.yaml").rstrip("\n") + "\n" + block,
    )


def f_manifest_drift(root):
    """A pipeline declared in the manifest with no automation behind it.

    This is the drift pipelines.yaml exists to end, and the rule guarding it
    had never fired in 38 nightly runs and had no injector.
    """
    _add_pipeline(
        root,
        """  audit_test_ghost_pipeline:
    label: "ghost"
    kind: accumulator
    defined_in: automations.yaml
    at: '23:44:44'
    stamp: input_datetime.audit_test_stamp
    stale_detector: binary_sensor.audit_test_stale
    buffer_slots: 0
""",
    )


def f_eod_undeclared(root):
    """A pipeline with no `at` key at all - not even `at: null`."""
    _add_pipeline(
        root,
        """  audit_test_undeclared:
    label: "undeclared"
    kind: accumulator
    defined_in: automations.yaml
    stamp: input_datetime.audit_test_stamp2
    stale_detector: binary_sensor.audit_test_stale2
    buffer_slots: 0
""",
    )


def f_eod_undocumented(root):
    """A trigger time that is not a row in the EOD schedule table.

    Until 2026-08-25 the check was `at not in <whole of CLAUDE.md>`, so any
    time string appearing in any paragraph satisfied it. 04:44:44 appears
    nowhere, which is what makes this a real test of the row parser.
    """
    _add_pipeline(
        root,
        """  audit_test_undocumented:
    label: "undocumented"
    kind: accumulator
    defined_in: automations.yaml
    at: '04:44:44'
    stamp: input_datetime.audit_test_stamp3
    stale_detector: binary_sensor.audit_test_stale3
    buffer_slots: 0
""",
    )
    _add_automation(
        root,
        """
- id: audit_test_undocumented
  alias: Audit Test Undocumented
  trigger:
    - platform: time
      at: "04:44:44"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_undoc
      data:
        value: 1
  mode: single
""",
    )


def f_no_liveness(root):
    """A pipeline that writes slots but stamps nothing."""
    _add_pipeline(
        root,
        """  audit_test_no_stamp:
    label: "no stamp"
    kind: accumulator
    defined_in: automations.yaml
    at: null
    buffer_slots: 5
""",
    )


def f_no_detector(root):
    """A pipeline with a stamp but no stale detector."""
    _add_pipeline(
        root,
        """  audit_test_no_detector:
    label: "no detector"
    kind: accumulator
    defined_in: automations.yaml
    at: null
    stamp: input_datetime.audit_test_stamp4
    buffer_slots: 5
""",
    )


def f_entity_missing_excused(root):
    """An excused_stamp that resolves nowhere (key added 2026-10-10).

    entity-missing had no injector. This pipeline carries ONLY excused_stamp,
    so the finding can come from nowhere else - and it runs SOLO, because in
    the batch the other test pipelines' unresolvable stamps would make
    entity-missing fire whether or not excused_stamp is checked.
    """
    _add_pipeline(
        root,
        """  audit_test_excused:
    label: "excused stamp missing"
    kind: accumulator
    defined_in: automations.yaml
    at: null
    excused_stamp: input_datetime.audit_test_no_such_excused
""",
    )


def f_unlatched_guard(root):
    """A guard reading a statistics sensor directly - the 15-night outage.

    CLAUDE.md cites unlatched-guard as a flagship rule, and it had neither an
    injector nor a single firing in 38 runs.
    """
    _add_pipeline(
        root,
        """  audit_test_unlatched:
    label: "unlatched"
    kind: spc
    defined_in: automations.yaml
    at: null
    stamp: input_datetime.audit_test_stamp5
    stale_detector: binary_sensor.audit_test_stale5
    buffer_slots: 5
    guard:
      source: sensor.audit_test_running_watts_24h
""",
    )


def f_stamp_not_snapshotted(root):
    """A capture stamping with a live now() instead of a trigger-time snapshot."""
    _add_pipeline(
        root,
        """  audit_test_live_stamp:
    label: "live stamp"
    kind: accumulator
    defined_in: automations.yaml
    at: '03:33:00'
    stamp: input_datetime.audit_test_stamp6
    stale_detector: binary_sensor.audit_test_stale6
    buffer_slots: 0
""",
    )
    _add_automation(
        root,
        """
- id: audit_test_live_stamp
  alias: Audit Test Live Stamp
  trigger:
    - platform: time
      at: "03:33:00"
  action:
    - service: input_datetime.set_datetime
      target:
        entity_id: input_datetime.audit_test_stamp6
      data:
        date: "{{ now().date() }}"
  mode: single
""",
    )


def f_eod_race(root):
    """Two same-second automations writing the same entity - write/write.

    DELIBERATELY UNDECLARED: no pipelines.yaml entry. Before 2026-08-25 the
    race check only inspected declared pipelines, so this exact pair produced
    NOTHING. It is the regression test for that scope, and it fails against the
    old rule by construction.
    """
    _add_automation(
        root,
        """
- id: audit_test_race_a
  alias: Audit Test Race A
  trigger:
    - platform: time
      at: "03:47:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_shared
      data:
        value: 1
  mode: single

- id: audit_test_race_b
  alias: Audit Test Race B
  trigger:
    - platform: time
      at: "03:47:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_shared
      data:
        value: 2
  mode: single
""",
    )


def f_eod_read_write(root):
    """One same-second automation reads what the other writes.

    Undeclared, like f_eod_race. B reads through is_state(), which _reads()
    could not see until 2026-08-25 - so this injector fails against BOTH the
    old scope and the old read regex, and passes only against the current rule.
    """
    _add_automation(
        root,
        """
- id: audit_test_rw_a
  alias: Audit Test RW A
  trigger:
    - platform: time
      at: "03:49:00"
  action:
    - service: input_boolean.turn_on
      target:
        entity_id: input_boolean.audit_test_flag
  mode: single

- id: audit_test_rw_b
  alias: Audit Test RW B
  trigger:
    - platform: time
      at: "03:49:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_rw_out
      data:
        value: "{{ 1 if is_state('input_boolean.audit_test_flag', 'on') else 0 }}"
  mode: single
""",
    )


def f_eod_write_unmodelled(root):
    """A same-second write whose target is a template - the unprovable case.

    FAIL since 2026-08-25: if the checker cannot model the target it cannot
    rule out a collision, and fail-safe means the unprovable case blocks.
    """
    _add_automation(
        root,
        """
- id: audit_test_um_a
  alias: Audit Test Unmodelled A
  trigger:
    - platform: time
      at: "03:51:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: "{{ 'input_number.audit_test_' ~ 'dynamic' }}"
      data:
        value: 1
  mode: single

- id: audit_test_um_b
  alias: Audit Test Unmodelled B
  trigger:
    - platform: time
      at: "03:51:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_um_other
      data:
        value: 2
  mode: single
""",
    )


def f_eod_time_unresolvable(root):
    """A time trigger whose `at` is not a literal - excluded from the check."""
    _add_automation(
        root,
        """
- id: audit_test_templated_time
  alias: Audit Test Templated Time
  trigger:
    - platform: time
      at: input_datetime.audit_test_when
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_templated
      data:
        value: 1
  mode: single
""",
    )


def f_generated_doc_ghost(root):
    """A generated doc listing an entity id that does not exist."""
    s = _read(root, "ENTITIES.md")
    i = s.index("```\n") + 4
    _write(root, "ENTITIES.md", s[:i] + "sensor.audit_test_ghost_entity\n" + s[i:])


def f_open_question(root):
    """R14: a question asked of Bill that never got an answer."""
    _write(
        root,
        "open_questions.yaml",
        """- asked: 2026-08-24
  question: Does the basement router's plug hang off the UPS?
  blocks: summing router draw with ups_outlet_current_consumption
""",
    )


def f_dashboard_not_pasted(root):
    """A view referencing an entity no live export contains - the P12 shape."""
    rel = "dashboards/views/dehumidifier.yaml"
    s = _read(root, rel)
    anchor = "badges:\n"
    assert anchor in s, "badges anchor moved in %s" % rel
    _write(
        root,
        rel,
        s.replace(
            anchor,
            anchor + "  - type: entity\n    entity: sensor.audit_test_never_pasted\n",
            1,
        ),
    )


def f_dashboard_bare_boolean(root):
    """An apexcharts annotation keyed `y:` unquoted - the 2026-09-16 shape.

    Pasted, that `y` became boolean `true`, and 24 threshold lines on the New UPS
    Dashboard silently stopped drawing. A second bare word, a state value `on`,
    rides along because the rule claims values too; one finding covers both.
    """
    _write(
        root,
        "dashboards/cards/audit_test_bare_boolean.yaml",
        "type: custom:apexcharts-card\n"
        "apex_config:\n"
        "  annotations:\n"
        "    yaxis:\n"
        "      - y: 12.4\n"
        "        borderColor: '#FF9800'\n"
        "card:\n"
        "  type: conditional\n"
        "  conditions:\n"
        "    - entity: binary_sensor.ups_monitor_on_battery\n"
        "      state: on\n",
    )


def f_chart_window_exceeds_recorder(root):
    """A history-graph asking for 30 days of recorder states kept for 14.

    Added 2026-12-14: the rule had no fixture, so it had never been proven to
    fire. The statistics-graph exemption is proven by direction 2 - the clean
    tree's dashboards/views/water.yaml asks for 365d on a statistics-graph.
    """
    _write(
        root,
        "dashboards/cards/audit_test_chart_window.yaml",
        "type: history-graph\n"
        "hours_to_show: 720\n"
        "entities:\n"
        "  - entity: sensor.water_meter_volume\n",
    )


def f_dashboard_boolean_key(root):
    """A live dashboard storing an annotation under `true` - the damage itself.

    HISTORY. This injector was deliberately withheld when the rule was written:
    direction 2 requires a covered rule to be silent on a copy of the real house,
    and the house then carried a genuine instance (five annotation keys stored as
    `true` in the dehumidifier view). Bill re-pasted that view the same day; with
    the house clean the rule could be covered. Proven by hand in the sandbox
    before that, in both directions (CHANGELOG 2026.09.16).

    Written into .storage, not an export, because .storage is the path the rule
    reads in production - build_tree copies lovelace.* for exactly this reason.
    """
    import json as _json

    _write(
        root,
        ".storage/lovelace.audit_test",
        _json.dumps(
            {
                "version": 1,
                "minor_version": 1,
                "key": "lovelace.audit_test",
                "data": {
                    "config": {
                        "views": [
                            {
                                "title": "Audit test",
                                "cards": [
                                    {
                                        "type": "custom:apexcharts-card",
                                        "header": {"title": "Audit test chart"},
                                        "apex_config": {
                                            "annotations": {"yaxis": [{"true": 12.4}]}
                                        },
                                    }
                                ],
                            }
                        ]
                    }
                },
            }
        ),
    )


def f_unparseable_yaml(root):
    """A config file that does not parse at all.

    Found 2026-08-25 while fault-testing rule_dashboard_pasted: this raised
    yaml.ParserError out of load() and killed the whole run before any rule
    executed, so the nightly job would have logged a traceback instead of a
    verdict. A config that will not parse is when the audit is most needed.
    """
    _write(
        root,
        "dashboards/views/audit_test_broken.yaml",
        "type: sections\ncards:\n  - type: entity\n   entity: sensor.bad_indent\n",
    )


# ---- SOLO: each of these suppresses a rule another injector depends on ----


def f_doc_ids_uncheckable(root):
    """CLAUDE.md with no CONSTRAINTS section - rule_doc_ids cannot run.

    SOLO because it removes the section f_dead_constraint injects into.
    """
    # NOTE 2026-08-25: the first cut of this injector renamed the heading to
    # "## CONSTRAINTS-RENAMED" and the rule went on finding it, because its
    # regex is ^##\s+CONSTRAINTS.*?$ - the suffix still matched. The heading
    # has to stop starting with CONSTRAINTS for the section to be genuinely
    # missing. Direction 1 caught it; by eye it looked obviously correct.
    s = _read(root, "CLAUDE.md")
    _write(
        root,
        "CLAUDE.md",
        s.replace(
            "## CONSTRAINTS (CHECK BEFORE ANY ACTION)",
            "## PRECONDITIONS (CHECK BEFORE ANY ACTION)",
            1,
        ),
    )


def f_eod_doc_uncheckable(root):
    """The EOD schedule table gone from every file that may hold it.

    SOLO: with no table, every declared trigger time would also report
    eod-undocumented, which would mask what this is actually asserting.
    This is the exact failure that would have hit a CLAUDE.md restructuring.
    """
    import ast as _ast
    import re as _re

    # 2026-09-16: the table moved to docs/eod-timing.md and this injector
    # still stripped CLAUDE.md alone, so it left the table intact and the rule
    # stayed silent. The file list is read from ha_audit.py's own _EOD_DOCS
    # rather than restated here (R10), so the next move cannot repeat that.
    src = _read(root, "scripts/ha_audit.py")
    docs = _ast.literal_eval(_re.search(r"(?m)^_EOD_DOCS = (\(.*?\))$", src).group(1))
    for rel in docs:
        if os.path.exists(os.path.join(root, rel)):
            s = _read(root, rel)
            _write(root, rel, _re.sub(r"(?m)^\d{2}:\d{2}:\d{2}\s+\S.*$", "", s))


def f_open_questions_malformed(root):
    """open_questions.yaml that is not a list. SOLO: same file as f_open_question."""
    _write(root, "open_questions.yaml", "asked: 2026-08-24\nquestion: not a list\n")


def f_duplicate_automation_id(root):
    """Two automations sharing an `id:`.

    HA resolves this quietly and one of the two is inert - so the block you
    edited may not be the block that runs. Found 2026-08-25 when
    new_pipeline.py --apply was run twice; nothing in the audit noticed.
    """
    _add_automation(
        root,
        """
- id: audit_test_dup_id
  alias: Audit Test Dup One
  trigger:
    - platform: time
      at: "04:01:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_dup
      data:
        value: 1
  mode: single

- id: audit_test_dup_id
  alias: Audit Test Dup Two
  trigger:
    - platform: time
      at: "04:02:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_dup
      data:
        value: 2
  mode: single
""",
    )


def f_duplicate_automation_id_cross_file(root):
    """The same `id:` in automations.yaml AND in a package.

    The rule read automations.yaml alone until 2026-10-19, so this - the exact
    shape of a copy-not-move during the package split - was invisible, and so
    were the ~55 automations already under packages/. SOLO because the batch
    already holds f_duplicate_automation_id under the same rule id: in a shared
    tree that one would fire and this one would pass without proving anything.
    """
    block = """
- id: audit_test_xfile_dup_id
  alias: Audit Test Cross File Dup
  trigger:
    - platform: time
      at: "04:03:00"
  action:
    - service: input_number.set_value
      target:
        entity_id: input_number.audit_test_dup
      data:
        value: 3
  mode: single
"""
    _add_automation(root, block)
    pkg = "automation:\n" + "".join(
        ("  " + ln if ln else ln) + "\n" for ln in block.strip("\n").split("\n")
    )
    _write(root, "packages/zz_audit_test_xfile.yaml", pkg)


def f_duplicate_pipeline_key(root):
    """The same key twice under `pipelines:`.

    PyYAML keeps the LAST and drops the first with no error at all, so a
    pipeline can cease to exist while every file still appears to declare it.
    """
    block = """  audit_test_dup_key:
    label: "dup one"
    kind: accumulator
    defined_in: automations.yaml
    at: null
    stamp: input_datetime.audit_test_dupkey
    stale_detector: binary_sensor.audit_test_dupkey_stale
    buffer_slots: 0
  audit_test_dup_key:
    label: "dup two"
    kind: accumulator
    defined_in: automations.yaml
    at: null
    stamp: input_datetime.audit_test_dupkey
    stale_detector: binary_sensor.audit_test_dupkey_stale
    buffer_slots: 0
"""
    _add_pipeline(root, block)


def f_state_for_unsupported(root):
    """A state condition with `for` and a LIST of states, nested in an `or`.

    The shape that reached the live config on 2026-10-09: it loaded on core
    2026.9.4, failed to set up on 2026.10.0, and check_config said "valid".
    """
    _add_automation(
        root,
        """
- id: audit_test_state_for_list
  alias: Audit Test State For List
  trigger:
    - platform: state
      entity_id: input_boolean.ha_maintenance_mode
  condition:
    - condition: or
      conditions:
        - condition: state
          entity_id: input_boolean.ha_maintenance_mode
          state: "off"
        - condition: state
          entity_id: input_boolean.ha_maintenance_mode
          state: ["unavailable", "unknown"]
          for: "00:05:00"
  action:
    - delay: "00:00:01"
  mode: single
""",
    )


def f_volatile_citation(root):
    """A record citing a file in Claude Code's per-session scratchpad.

    The shape a session writes when it parks evidence or a rollback in the
    scratchpad and then cites it: the citation outlives the file by one cleanup.
    """
    rel = "docs/pending.md"
    _write(
        root,
        rel,
        _read(root, rel)
        + "\nEvidence: C:\\Users\\audit\\AppData\\Local\\Temp\\claude\\s\\1\\scratchpad"
        "\\evidence.py (rollback beside it)\n",
    )


def f_volatile_citation_undecodable(root):
    """A doc that is not UTF-8. The rule must say it skipped it, not crash.

    Without the guard, text() raised UnicodeDecodeError out of the docs walk
    and took every later rule down with it - a nightly traceback, not a verdict.
    """
    io.open(os.path.join(root, "docs", "audit_test_not_utf8.md"), "wb").write(
        b"# cp1252 doc\n\x93quoted\x94 \xe9t\xe9\n"
    )


def f_volatile_citation_uncheckable(root):
    """CHANGELOG.md gone - the file most citations land in went unscanned.

    SOLO: deleting a whole doc may suppress any later rule that reads it.
    """
    os.remove(os.path.join(root, "CHANGELOG.md"))


def f_monthly_csv_row_missing(root):
    """The newest finished month's row is gone - HA was down at 23:58:45."""
    rel = "reports/hvac_monthly.csv"
    lines = _read(root, rel).splitlines(True)
    assert len(lines) > 3, "hvac_monthly.csv too short to drop a row from"
    _write(root, rel, "".join(lines[:-2] + lines[-1:]))


FAULTS = [
    ("dead-constraint", f_dead_constraint),
    ("truncated-id", f_truncated_id),
    ("generated-doc-stale", f_generated_doc_stale),
    ("entity-ref-unresolved", f_entity_ref_unresolved),
    ("choose-without-default", f_choose_without_default),
    ("unguarded-shell-command", f_unguarded_shell_command),
    ("entity-note-orphan", f_entity_note_orphan),
    ("shell-command-multi-call", f_shell_command_multi_call),
    ("manifest-drift", f_manifest_drift),
    ("eod-undeclared", f_eod_undeclared),
    ("eod-undocumented", f_eod_undocumented),
    ("no-liveness", f_no_liveness),
    ("no-detector", f_no_detector),
    ("unlatched-guard", f_unlatched_guard),
    ("stamp-not-snapshotted", f_stamp_not_snapshotted),
    ("eod-race", f_eod_race),
    ("eod-read-write", f_eod_read_write),
    ("eod-write-unmodelled", f_eod_write_unmodelled),
    ("generated-doc-ghost", f_generated_doc_ghost),
    ("open-question", f_open_question),
    ("dashboard-not-pasted", f_dashboard_not_pasted),
    ("dashboard-bare-boolean", f_dashboard_bare_boolean),
    ("dashboard-boolean-key", f_dashboard_boolean_key),
    ("chart-window-exceeds-recorder", f_chart_window_exceeds_recorder),
    ("unparseable-yaml", f_unparseable_yaml),
    ("duplicate-automation-id", f_duplicate_automation_id),
    ("duplicate-pipeline-key", f_duplicate_pipeline_key),
    ("eod-time-unresolvable", f_eod_time_unresolvable),
    ("state-for-unsupported", f_state_for_unsupported),
    ("volatile-citation", f_volatile_citation),
    ("volatile-citation-uncheckable", f_volatile_citation_undecodable),
    ("monthly-csv-row-missing", f_monthly_csv_row_missing),
]

# generated-doc-missing deletes ENTITIES.md, which suppresses the ghost and
# truncated-id checks on that file, so it cannot share a tree with them.
SOLO_FAULTS = [
    ("generated-doc-missing", f_generated_doc_missing),
    ("doc-ids-uncheckable", f_doc_ids_uncheckable),
    ("eod-doc-uncheckable", f_eod_doc_uncheckable),
    ("open-questions-malformed", f_open_questions_malformed),
    ("entity-missing", f_entity_missing_excused),
    ("duplicate-automation-id", f_duplicate_automation_id_cross_file),
    ("volatile-citation-uncheckable", f_volatile_citation_uncheckable),
]


# ENVIRONMENT FAULTS. live-check-skipped is caused by the environment the audit
# runs in, not by any file, so no tree edit can inject it. These drive the CLEAN
# tree's ha_audit.py with a broken live credential, and assert on the MESSAGE:
# the rule id alone was never the defect. Until 2026-09-18 every failed
# HA_TOKEN fetch read "HA_TOKEN was rejected", including a refused connection
# that never reached HA, so the WARN fired correctly and named the wrong fix.
#
# NEVER POINT THE FAKE TOKEN AT THE LIVE INSTANCE: each rejected token posts a
# "Login attempt failed" notification. The 401 comes from a local stub, the
# refusal from a port nothing listens on, and SUPERVISOR_TOKEN is removed so no
# second route is tried.
class _Stub401(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(401)
        self.end_headers()

    def log_message(self, *a):
        pass


def _closed_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def f_live_check_skipped(tree):
    """[(case, ok, message seen)] - both cases must name the right fix.

    Two cases, because each guards the other: "refused" alone would pass a
    classifier that always says "never answered", and "401" alone would pass
    the pre-2026-09-18 one that always said "rejected".

    IN-PROCESS, NOT A SUBPROCESS AUDIT, because of the UI button's budget. HA
    kills a shell_command at 60 s; on the host the suite took 51 s before this
    case existed, 68 s when it ran two full audits for it, and 51 s again in
    process [M, 2026-09-18, n=1 each, from the SSH add-on; one audit run 9 s].
    So the tree's own ha_audit.py is imported and driven through the two calls
    its main() makes, _live_states() into rule_statistics_buffer(). The WARN
    checked here is the one the audit prints; only the rules this fault cannot
    touch are skipped. 51 s leaves 9 s of headroom: any new rule that needs a
    full run of its own should check the host time first.
    """
    spec = importlib.util.spec_from_file_location(
        "ha_audit_under_test", os.path.join(tree, "scripts", "ha_audit.py")
    )
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Stub401)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    fake = {"HA_TOKEN": "audit-test-not-a-token", "SUPERVISOR_TOKEN": None}
    cases = [
        (
            "connection refused",
            dict(fake, HA_URL="http://127.0.0.1:%d" % _closed_port()),
            "never answered",
            "was rejected",
        ),
        (
            "HTTP 401",
            dict(fake, HA_URL="http://127.0.0.1:%d" % srv.server_port),
            "was rejected (HTTP 401)",
            "never answered",
        ),
    ]
    saved = {k: os.environ.get(k) for k in ("HA_TOKEN", "HA_URL", "SUPERVISOR_TOKEN")}
    out = []
    try:
        for case, env, want, never in cases:
            for k, v in env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            del audit.findings[:]
            audit.rule_statistics_buffer(audit._live_states())
            msgs = [
                m
                for sev, r, m, _fix in audit.findings
                if sev == "WARN" and r == "live-check-skipped"
            ]
            ok = any(want in m and never not in m for m in msgs)
            out.append((case, ok, msgs[0] if msgs else "live-check-skipped absent"))
    finally:
        # This process's environment is shared with every later run_audit():
        # restore it exactly, or the fake token would leak into them.
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        srv.shutdown()
        srv.server_close()
    return out


def _audit_module(tree):
    """The tree's own ha_audit.py, imported (not run) - as f_live_check_skipped."""
    spec = importlib.util.spec_from_file_location(
        "ha_audit_under_test", os.path.join(tree, "scripts", "ha_audit.py")
    )
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    return audit


def f_state_for_branches(tree):
    """[(case, ok, message)] - each rejection branch fires, each lookalike is silent.

    The injected tree above proves the rule fires on the real incident shape.
    This pins the BRANCHES of _state_for_problem, which that run cannot: it
    asserts a rule id, not which of the three rejections fired, and a rule that
    fires on everything passes it. So the silent cases matter as much as the
    loud ones. In-process: no extra audit run (the suite has ~9 s of headroom
    under the 60 s shell_command limit).
    """
    audit = _audit_module(tree)
    entity = "input_boolean.x"
    f = "00:05:00"
    cases = [
        # (name, condition, substring the reason must contain, or None = silent)
        (
            "list of 2 + for",
            dict(condition="state", entity_id=entity, state=["a", "b"], **{"for": f}),
            "list of states",
        ),
        (
            "attribute + for",
            dict(
                condition="state",
                entity_id=entity,
                attribute="x",
                state="a",
                **{"for": f},
            ),
            "attribute",
        ),
        (
            "input_select as state + for",
            dict(
                condition="state",
                entity_id=entity,
                state="input_select.mode",
                **{"for": f},
            ),
            "referencing an entity",
        ),
        (
            "list of 1 + for (allowed)",
            dict(condition="state", entity_id=entity, state=["a"], **{"for": f}),
            None,
        ),
        (
            "single state + for (allowed)",
            dict(condition="state", entity_id=entity, state="a", **{"for": f}),
            None,
        ),
        (
            "list of 2, no for (allowed)",
            dict(condition="state", entity_id=entity, state=["a", "b"]),
            None,
        ),
        (
            "attribute, no for (allowed)",
            dict(condition="state", entity_id=entity, attribute="x", state="a"),
            None,
        ),
        (
            "sensor.x as state + for (a literal string, allowed)",
            dict(
                condition="state", entity_id=entity, state="sensor.mode", **{"for": f}
            ),
            None,
        ),
        (
            "state TRIGGER, list + for (allowed)",
            {"platform": "state", "entity_id": entity, "to": ["a", "b"], "for": f},
            None,
        ),
    ]
    out = []
    for name, cond, want in cases:
        got = audit._state_for_problem(cond)
        ok = (got is None) if want is None else (got is not None and want in got)
        out.append((name, ok, "expected %s, got %r" % (want or "silence", got)))
    return out


def f_automation_unavailable(tree):
    """[(case, ok, message)] - FAIL on a failed setup, WARN on an orphan, else silent."""
    audit = _audit_module(tree)

    def st(eid, state, **attrs):
        return {"entity_id": eid, "state": state, "attributes": attrs}

    cases = [
        # (name, (states, why), expected [(severity, rule)] ; message must name `needle`)
        (
            "unavailable automation -> FAIL",
            ([st("automation.a", "unavailable")], None),
            [("FAIL", "automation-unavailable")],
            "automation.a",
        ),
        (
            "restored (orphan) -> WARN, not FAIL",
            ([st("automation.b", "unavailable", restored=True)], None),
            [("WARN", "automation-unavailable")],
            "automation.b",
        ),
        (
            "on and off -> silent",
            ([st("automation.c", "on"), st("automation.d", "off")], None),
            [],
            None,
        ),
        (
            "unavailable sensor, not an automation -> silent",
            ([st("sensor.e", "unavailable")], None),
            [],
            None,
        ),
        # Both rules run, as main() runs them: ONE skip WARN, naming BOTH checks.
        (
            "live check skipped -> one WARN naming this check",
            (None, "set HA_TOKEN"),
            [("WARN", "live-check-skipped")],
            "automation-unavailable",
        ),
    ]
    out = []
    for name, states, want, needle in cases:
        del audit.findings[:]
        audit.rule_statistics_buffer(states)
        audit.rule_automation_unavailable(states)
        got = [(sev, rule) for sev, rule, _m, _fx in audit.findings]
        msg = " | ".join(m for _s, _r, m, _f in audit.findings)
        ok = got == want and (needle is None or needle in msg)
        out.append((name, ok, "expected %s, got %s: %s" % (want, got, msg[:120])))
    return out


def f_fetch_health(tree):
    """[(case, ok, message)] - every branch of rule_fetch_health, plus silence."""
    audit = _audit_module(tree)
    from datetime import datetime, timedelta, timezone

    def ago(h):
        return (datetime.now(timezone.utc) - timedelta(hours=h)).isoformat()

    def st(eid, state, rep_h=0.1, **attrs):
        return {
            "entity_id": eid,
            "state": state,
            "attributes": attrs,
            "last_changed": ago(rep_h),
            "last_reported": ago(rep_h),
        }

    man = {
        "fetches": {
            "monthly": {
                "entity": "sensor.m",
                "status_attribute": "status",
                "ok": ["ok"],
                "max_age_h": 26,
            },
            "hourly": {"entity": "sensor.h", "ok": ["ok"], "max_age_h": 1},
        }
    }
    good_m = st("sensor.m", "2026-09", status="ok")
    good_h = st("sensor.h", "ok")
    cases = [
        # (name, manifest, (states, why), expected [(severity, rule)], needle
        #  [, reported: the live last_reported read, as main() supplies it])
        ("both fresh and ok -> silent", man, ([good_m, good_h], None), [], None),
        (
            # the 2026-10-01 outage exactly: HA killed the script, blanked attrs
            "unknown, no attributes -> FAIL",
            man,
            ([st("sensor.m", "unknown"), good_h], None),
            [("FAIL", "fetch-health")],
            "sensor.m is unknown",
        ),
        (
            "status attribute stale -> WARN, not FAIL",
            man,
            ([st("sensor.m", "2026-09", status="stale", detail="x"), good_h], None),
            [("WARN", "fetch-health")],
            "'stale'",
        ),
        (
            "state-as-status error -> WARN",
            man,
            ([good_m, st("sensor.h", "error")], None),
            [("WARN", "fetch-health")],
            "'error'",
        ),
        (
            "no report within max_age_h -> FAIL",
            man,
            ([good_m, st("sensor.h", "ok", rep_h=3)], None),
            [("FAIL", "fetch-health")],
            "stopped scanning",
        ),
        (
            "declared entity absent -> FAIL",
            man,
            ([good_h], None),
            [("FAIL", "fetch-health")],
            "sensor.m",
        ),
        (
            "no max_age_h -> WARN (staleness NOT checked, R8)",
            {"fetches": {"h": {"entity": "sensor.h"}}},
            ([good_h], None),
            [("WARN", "fetch-health")],
            "NOT checked",
        ),
        ("no fetches: section -> silent", {}, ([good_h], None), [], None),
        # 2026-10-15: the false FAIL exactly. /api/states froze last_reported
        # at the restart; the live object had it 24 h ago. Believe the object.
        (
            "/api/states last_reported 95 h, live 24 h -> silent",
            man,
            ([st("sensor.m", "2026-09", rep_h=95, status="ok"), good_h], None),
            [],
            None,
            ({"sensor.m": ago(24), "sensor.h": ago(0.1)}, None),
        ),
        (
            "live last_reported past max_age_h -> FAIL",
            man,
            ([good_m, good_h], None),
            [("FAIL", "fetch-health")],
            "stopped scanning",
            ({"sensor.m": ago(27), "sensor.h": ago(0.1)}, None),
        ),
        (
            "live read failed -> one WARN, never the /api/states value",
            man,
            ([st("sensor.m", "2026-09", rep_h=95, status="ok"), good_h], None),
            [("WARN", "fetch-health")],
            "NOT checked",
            (None, "POST /api/template -> refused"),
        ),
        # As main() runs them: ONE skip WARN, naming this check too.
        (
            "live check skipped -> one WARN naming this check",
            man,
            (None, "set HA_TOKEN"),
            [("WARN", "live-check-skipped")],
            "fetch-health",
        ),
    ]
    out = []
    for name, m, states, want, needle, *reported in cases:
        del audit.findings[:]
        audit.rule_statistics_buffer(states)
        audit.rule_fetch_health(m, states, *reported)
        got = [(sev, rule) for sev, rule, _m, _fx in audit.findings]
        msg = " | ".join(m_ for _s, _r, m_, _f in audit.findings)
        ok = got == want and (needle is None or needle in msg)
        out.append((name, ok, "expected %s, got %s: %s" % (want, got, msg[:120])))
    return out


def f_baseline_asked(tree):
    """[(case, ok, message)] - _baseline_report: a NEW open-question is ASKED, not NEW.

    ADDED 2026-12-07 with _BASELINE_EXEMPT in ha_audit.py. The Stop gate and
    gate.py step 2 both read this function's exit code and NEW lines, so it is
    pinned in both directions: the session's own question must NOT block, and
    the lookalikes - open-questions-malformed, any other NEW WARN, a FAIL beside
    the question - MUST. A wider exemption (every WARN) passes the first case
    and fails the rest; a missing one fails the first. In-process, no audit run.
    """
    import contextlib
    import json

    audit = _audit_module(tree)
    old = (
        "WARN",
        "open-question",
        "UNANSWERED since 2026-11-01 - 36 days outstanding: old (blocks: a)",
        "",
    )
    mine = (
        "WARN",
        "open-question",
        "UNANSWERED since 2026-12-07 - 0 days outstanding: mine (blocks: b)",
        "",
    )
    fail = ("FAIL", "dead-constraint", "automation x: dead", "")
    cases = [
        # (name, baseline findings, current findings, exit, must contain, must not contain)
        (
            "own question only -> ASKED, exit 0",
            [old],
            [old, mine],
            0,
            ["ASKED  WARN  open-question", "0 NEW, 0 FIXED", "1 ASKED:"],
            ["NEW    WARN"],
        ),
        (
            "own question + another NEW WARN -> exit 1",
            [old],
            [old, mine, ("WARN", "dashboard-not-pasted", "view x", "")],
            1,
            [
                "NEW    WARN  dashboard-not-pasted",
                "ASKED  WARN  open-question",
                "1 NEW, 0 FIXED",
            ],
            [],
        ),
        (
            "open-questions-malformed is NEW, exit 1",
            [old],
            [old, ("WARN", "open-questions-malformed", "not a list", "")],
            1,
            ["NEW    WARN  open-questions-malformed", "1 NEW, 0 FIXED"],
            ["ASKED"],
        ),
        (
            "own question + a pre-existing FAIL -> exit 1",
            [old, fail],
            [old, fail, mine],
            1,
            ["ASKED  WARN  open-question", "0 NEW, 0 FIXED"],
            [],
        ),
        (
            "nothing new -> exit 0, nothing ASKED",
            [old],
            [old],
            0,
            ["0 NEW, 0 FIXED, 1 UNCHANGED"],
            ["ASKED", "NEW    "],
        ),
    ]
    out = []
    d = tempfile.mkdtemp(prefix="baseline_asked_")
    try:
        for i, (name, prev, cur, want_rc, need, forbid) in enumerate(cases):
            path = os.path.join(d, "b%d.json" % i)
            keys = sorted(
                "%s|%s|%s" % (s, r, audit._BASELINE_VOLATILE.sub("", m))
                for s, r, m, _f in prev
                if s != "INFO"
            )
            with io.open(path, "w", encoding="utf-8") as fh:
                json.dump({"findings": keys}, fh)
            del audit.findings[:]
            audit.findings.extend(cur)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = audit._baseline_report(path, "SUMMARY")
            text = buf.getvalue()
            missing = [s for s in need if s not in text]
            present = [s for s in forbid if s in text]
            ok = rc == want_rc and not missing and not present
            out.append(
                (
                    name,
                    ok,
                    "exit %s (want %s), missing %s, unwanted %s: %s"
                    % (rc, want_rc, missing, present, text.replace("\n", " / ")[:200]),
                )
            )
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return out


def f_baseline_live_numbers(tree):
    """[(case, ok, message)] - _baseline_report: a moved LIVE number is not NEW.

    ADDED 2026-12-26 with _BASELINE_BY_ENTITY. The findings come from the real
    rule_statistics_buffer, not typed strings, so rewording its message so the
    entity no longer comes first fails here. Both directions: the moved number
    must be quiet, and the lookalikes - another entity, an entity whose id
    starts the same, a WARN that became a FAIL, a config count that rose - must
    not. In-process, no audit run.
    """
    import contextlib
    import json

    audit = _audit_module(tree)

    def buf(eid, ratio, cov):
        del audit.findings[:]
        audit.rule_statistics_buffer(
            (
                [
                    {
                        "entity_id": eid,
                        "attributes": {
                            "buffer_usage_ratio": ratio,
                            "age_coverage_ratio": cov,
                        },
                    }
                ],
                None,
            )
        )
        assert len(audit.findings) == 1, audit.findings
        return audit.findings[0]

    def age(h):
        return (
            "FAIL",
            "fetch-health",
            "sensor.f last reported %.1f h ago (max 26 h): the sensor has "
            "stopped scanning" % h,
            "",
        )

    def keys(n):
        return (
            "WARN",
            "dashboard-boolean-key",
            "lovelace.x, view y: %d key(s) named true/false" % n,
            "",
        )

    m = "sensor.mean"
    same = ["0 NEW, 0 FIXED, 1 UNCHANGED"]
    rule = "statistics-buffer-truncating"
    cases = [
        # (name, baseline, current, exit, must contain, must not contain)
        (
            "FAIL, coverage 0.79 -> 0.94: not NEW, still exit 1",
            [buf(m, 1.0, 0.79)],
            [buf(m, 1.0, 0.94)],
            1,
            same,
            ["NEW    ", "FIXED  "],
        ),
        (
            "WARN, 92% -> 93%: not NEW, exit 0",
            [buf(m, 0.92, 1.0)],
            [buf(m, 0.93, 1.0)],
            0,
            same,
            ["NEW    ", "FIXED  "],
        ),
        (
            "FAIL eased to WARN: not NEW, exit 0",
            [buf(m, 1.0, 0.79)],
            [buf(m, 0.87, 1.0)],
            0,
            same,
            ["NEW    ", "FIXED  "],
        ),
        (
            "WARN worsened to FAIL: NEW, exit 1",
            [buf(m, 0.87, 1.0)],
            [buf(m, 1.0, 0.79)],
            1,
            ["NEW    FAIL  " + rule, "1 NEW, 0 FIXED, 0 UNCHANGED"],
            ["FIXED  "],
        ),
        (
            "another entity, id starts the same: NEW, exit 1",
            [buf(m, 0.92, 1.0)],
            [buf(m, 0.92, 1.0), buf(m + "_2", 0.92, 1.0)],
            1,
            ["NEW    WARN  " + rule + "  sensor.mean_2:", "1 NEW, 0 FIXED"],
            [],
        ),
        (
            "finding gone: FIXED, exit 0",
            [buf(m, 0.92, 1.0)],
            [],
            0,
            ["FIXED  WARN  " + rule, "0 NEW, 1 FIXED, 0 UNCHANGED"],
            [],
        ),
        (
            "same entity, another rule: NEW, exit 1",
            [buf(m, 0.92, 1.0)],
            [buf(m, 0.92, 1.0), ("WARN", "entity-missing", m + ": gone", "")],
            1,
            ["NEW    WARN  entity-missing", "1 NEW, 0 FIXED"],
            [],
        ),
        (
            "a CONFIG count that rose, 3 -> 5 keys: NEW, exit 1",
            [keys(3)],
            [keys(5)],
            1,
            ["NEW    WARN  dashboard-boolean-key", "1 NEW, 1 FIXED"],
            [],
        ),
        (
            "fetch age 30.1 -> 31.4 h: not NEW, still exit 1",
            [age(30.1)],
            [age(31.4)],
            1,
            same,
            ["NEW    ", "FIXED  "],
        ),
    ]
    out = []
    d = tempfile.mkdtemp(prefix="baseline_live_")
    try:
        for i, (name, prev, cur, want_rc, need, forbid) in enumerate(cases):
            path = os.path.join(d, "b%d.json" % i)
            # Raw text, as a baseline written before this change holds it.
            with io.open(path, "w", encoding="utf-8") as fh:
                json.dump({"findings": ["%s|%s|%s" % f[:3] for f in prev]}, fh)
            del audit.findings[:]
            audit.findings.extend(cur)
            got = io.StringIO()
            with contextlib.redirect_stdout(got):
                rc = audit._baseline_report(path, "SUMMARY")
            text = got.getvalue()
            missing = [s for s in need if s not in text]
            present = [s for s in forbid if s in text]
            out.append(
                (
                    name,
                    rc == want_rc and not missing and not present,
                    "exit %s (want %s), missing %s, unwanted %s: %s"
                    % (rc, want_rc, missing, present, text.replace("\n", " / ")[:200]),
                )
            )
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return out


def f_empty_buffer_demand(tree):
    """[(case, ok, message)] - the demand: excuse for empty-buffer, every branch.

    Added 2026-12-09. IN-PROCESS for the same 60 s budget as f_live_check_skipped:
    the rule reads .storage/core.restore_state, so a throwaway one is written
    and the module pointed at it; the history main() would fetch is passed in
    directly, shaped as /api/history/period minimal_response returns it (first
    row full, later rows state + last_changed).
    """
    import json

    audit = _audit_module(tree)
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)

    def ago(h):
        return (now - timedelta(hours=h)).isoformat()

    def hist(eid, *changes):
        """changes: (hours ago, state), oldest first; the first is the window start."""
        rows = [
            {
                "entity_id": eid,
                "state": changes[0][1],
                "last_changed": ago(changes[0][0]),
            }
        ]
        return rows + [{"state": s, "last_changed": ago(h)} for h, s in changes[1:]]

    def man(demand=True):
        p = {
            "season": "none",
            "buffer": ["input_number.b1", "input_number.b2"],
        }
        if demand:
            p["demand"] = {"entities": ["binary_sensor.d", "switch.s"], "days": 8}
        return {"pipelines": {"p": p}}

    quiet_d = hist("binary_sensor.d", (192, "off"))
    quiet_s = hist("switch.s", (192, "off"))
    zeros = {"input_number.b1": "0.0", "input_number.b2": "0.0"}
    cases = [
        # (name, manifest, buffer states, demand arg, expected [(sev, rule)], needle)
        (
            "no demand: key -> WARN, as before",
            man(False),
            zeros,
            None,
            [("WARN", "empty-buffer")],
            "empty sentinel (0)",
        ),
        (
            "both off all window -> INFO excuse",
            man(),
            zeros,
            {"p": ({"binary_sensor.d": quiet_d, "switch.s": quiet_s}, None)},
            [("INFO", "empty-buffer")],
            "excused",
        ),
        # the live 2026-12-09 shape: reload blips, longest ~12 min
        (
            "unavailable blips, ends off -> INFO excuse",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": hist(
                            "binary_sensor.d",
                            (192, "off"),
                            (50, "unavailable"),
                            (49.8, "off"),
                        ),
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [("INFO", "empty-buffer")],
            "excused",
        ),
        (
            "should_run on once -> WARN",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": hist(
                            "binary_sensor.d", (192, "off"), (100, "on"), (99, "off")
                        ),
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [("WARN", "empty-buffer")],
            "binary_sensor.d was on",
        ),
        (
            "plug on with should_run off (backstop) -> WARN",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": quiet_d,
                        "switch.s": hist(
                            "switch.s", (192, "off"), (30, "on"), (29, "off")
                        ),
                    },
                    None,
                )
            },
            [("WARN", "empty-buffer")],
            "switch.s was on",
        ),
        (
            "ends unavailable -> WARN",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": hist(
                            "binary_sensor.d", (192, "off"), (2, "unavailable")
                        ),
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [("WARN", "empty-buffer")],
            "does not read off",
        ),
        (
            "unknown a day or more -> WARN",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": hist(
                            "binary_sensor.d",
                            (192, "off"),
                            (100, "unavailable"),
                            (75, "off"),
                        ),
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [("WARN", "empty-buffer")],
            "unknown for a day",
        ),
        (
            "no history rows -> WARN",
            man(),
            zeros,
            {"p": ({"binary_sensor.d": [], "switch.s": quiet_s}, None)},
            [("WARN", "empty-buffer")],
            "no recorded history",
        ),
        (
            "times do not parse -> WARN",
            man(),
            zeros,
            {
                "p": (
                    {
                        "binary_sensor.d": [
                            {"state": "off", "last_changed": "garbage"}
                        ],
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [("WARN", "empty-buffer")],
            "do not parse",
        ),
        (
            "history not read -> WARN, NOT checked",
            man(),
            zeros,
            {"p": (None, "GET /api/history/period -> refused")},
            [("WARN", "empty-buffer")],
            "NOT checked",
        ),
        (
            "main() passed nothing -> WARN, NOT checked",
            man(),
            zeros,
            None,
            [("WARN", "empty-buffer")],
            "NOT checked",
        ),
        (
            "a real reading in the buffer -> silent, demand never consulted",
            man(),
            {"input_number.b1": "0.0", "input_number.b2": "1.2"},
            {
                "p": (
                    {
                        "binary_sensor.d": hist("binary_sensor.d", (192, "on")),
                        "switch.s": quiet_s,
                    },
                    None,
                )
            },
            [],
            None,
        ),
    ]
    out = []
    d = tempfile.mkdtemp(prefix="empty_buffer_demand_")
    saved = audit.CONFIG
    try:
        os.makedirs(os.path.join(d, ".storage"))
        audit.CONFIG = d
        for name, m, buf, demand, want, needle in cases:
            with io.open(
                os.path.join(d, ".storage", "core.restore_state"), "w", encoding="utf-8"
            ) as fh:
                json.dump(
                    {
                        "data": [
                            {"state": {"entity_id": e, "state": v}}
                            for e, v in buf.items()
                        ]
                    },
                    fh,
                )
            del audit.findings[:]
            audit.rule_buffer_health(m, demand)
            got = [(sev, rule) for sev, rule, _m, _fx in audit.findings]
            msg = " | ".join(m_ for _s, _r, m_, _f in audit.findings)
            ok = got == want and (needle is None or needle in msg)
            out.append((name, ok, "expected %s, got %s: %s" % (want, got, msg[:160])))
    finally:
        audit.CONFIG = saved
        shutil.rmtree(d, ignore_errors=True)
    return out


def f_empty_buffer_quiet(tree):
    """[(case, ok, message)] - the quiet_source: excuse and the capture window.

    Added 2026-12-09 (the Jan 1 fix). IN-PROCESS, as f_empty_buffer_demand.
    The verdict cases pass the evidence main() would fetch; the fetch cases
    stub _capture_window, _ws_call and _live_history to prove the WINDOW each
    excuse asks HA about - the part a live run cannot see.
    """
    import json

    audit = _audit_module(tree)

    def man(quiet=True, demand=False):
        p = {"season": "none", "at": "23:59:30", "buffer": ["input_number.acc"]}
        if quiet:
            p["quiet_source"] = {
                "statistic": "sensor.c",
                "since": "year",
                "tolerance": 0.005,
            }
        if demand:
            p["demand"] = {"entities": ["binary_sensor.d"], "days": 8}
        return {"pipelines": {"p": p}}

    def ev(**kw):
        e = {
            "statistic": "sensor.c",
            "tolerance": 0.005,
            "start": "2026-01-01T00:00:00-05:00",
            "end": "2026-12-08T23:55:00-05:00",
            "empty_window": False,
            "has_stats": True,
            "change": 0.0,
        }
        e.update(kw)
        return {"p": (e, None)}

    zero = {"input_number.acc": "0.0"}
    cases = [
        # (name, manifest, buffer states, quiet arg, expected [(sev, rule)], needle)
        (
            "statistic unchanged -> INFO excuse",
            man(),
            zero,
            ev(),
            [("INFO", "empty-buffer")],
            "excused",
        ),
        (
            "moved below tolerance -> INFO excuse",
            man(),
            zero,
            ev(change=0.004),
            [("INFO", "empty-buffer")],
            "excused",
        ),
        (
            "moved one cent -> WARN",
            man(),
            zero,
            ev(change=0.01),
            [("WARN", "empty-buffer")],
            "moved since the yearly reset",
        ),
        (
            "moved negative a cent -> WARN",
            man(),
            zero,
            ev(change=-0.01),
            [("WARN", "empty-buffer")],
            "moved since the yearly reset",
        ),
        (
            "no change returned -> WARN",
            man(),
            zero,
            ev(change=None),
            [("WARN", "empty-buffer")],
            "no statistics for the window",
        ),
        (
            "no long-term statistics -> WARN",
            man(),
            zero,
            ev(has_stats=False),
            [("WARN", "empty-buffer")],
            "no long-term statistics",
        ),
        (
            "Jan 1 before the first capture -> INFO excuse",
            man(),
            zero,
            ev(empty_window=True, has_stats=None, change=None),
            [("INFO", "empty-buffer")],
            "nothing captured since the yearly reset",
        ),
        (
            "evidence not read -> WARN, NOT checked",
            man(),
            zero,
            {"p": (None, "websocket -> refused")},
            [("WARN", "empty-buffer")],
            "NOT checked",
        ),
        (
            "main() passed nothing -> WARN, NOT checked",
            man(),
            zero,
            None,
            [("WARN", "empty-buffer")],
            "NOT checked",
        ),
        (
            "no quiet_source: key -> plain WARN",
            man(False),
            zero,
            ev(),
            [("WARN", "empty-buffer")],
            "empty sentinel (0)",
        ),
        (
            "demand: and quiet_source: -> demand read first",
            man(True, True),
            zero,
            ev(),
            [("WARN", "empty-buffer")],
            "demand excuse NOT checked",
        ),
        (
            "a real reading -> silent",
            man(),
            {"input_number.acc": "12.5"},
            ev(change=5.0),
            [],
            None,
        ),
    ]
    out = []
    d = tempfile.mkdtemp(prefix="empty_buffer_quiet_")
    saved = audit.CONFIG
    try:
        os.makedirs(os.path.join(d, ".storage"))
        audit.CONFIG = d
        for name, m, buf, quiet, want, needle in cases:
            with io.open(
                os.path.join(d, ".storage", "core.restore_state"), "w", encoding="utf-8"
            ) as fh:
                json.dump(
                    {
                        "data": [
                            {"state": {"entity_id": e, "state": v}}
                            for e, v in buf.items()
                        ]
                    },
                    fh,
                )
            del audit.findings[:]
            audit.rule_buffer_health(m, None, quiet)
            got = [(sev, rule) for sev, rule, _m, _fx in audit.findings]
            msg = " | ".join(m_ for _s, _r, m_, _f in audit.findings)
            ok = got == want and (needle is None or needle in msg)
            out.append((name, ok, "expected %s, got %s: %s" % (want, got, msg[:160])))
    finally:
        audit.CONFIG = saved
        shutil.rmtree(d, ignore_errors=True)

    # The fetch side: what window each excuse asks HA for.
    win = {
        "end": "2026-12-08T23:59:30-05:00",
        "end5": "2026-12-08T23:55:00-05:00",
        "year_start": "2026-01-01T00:00:00-05:00",
    }
    calls = []
    real = (audit._capture_window, audit._ws_call, audit._live_history)
    try:
        audit._capture_window = lambda at: (dict(win), None)

        def ws(msgs, timeout=20):
            calls.append(msgs)
            return [[{"statistic_id": "sensor.c"}], {"change": 0.0}], None

        audit._ws_call = ws
        p = man()["pipelines"]["p"]
        e, why = audit._quiet_source_change(p, True, None)
        fp = calls[-1][1].get("fixed_period") if calls else None
        out.append(
            (
                "fixed_period is Jan 1 00:00 to the capture floored to 5 min",
                fp == {"start_time": win["year_start"], "end_time": win["end5"]}
                and e is not None
                and e["change"] == 0.0,
                "asked %s, got %s %s" % (fp, e, why),
            )
        )

        del calls[:]
        audit._capture_window = lambda at: (
            {
                "end": "2025-12-31T23:59:30-05:00",
                "end5": "2025-12-31T23:55:00-05:00",
                "year_start": "2026-01-01T00:00:00-05:00",
            },
            None,
        )
        e, why = audit._quiet_source_change(p, True, None)
        out.append(
            (
                "Jan 1 before the capture: empty window, no websocket call",
                e is not None and e["empty_window"] and not calls,
                "got %s %s, %d call(s)" % (e, why, len(calls)),
            )
        )

        bad = dict(
            p,
            quiet_source={
                "statistic": "sensor.c",
                "since": "month",
                "tolerance": 0.005,
            },
        )
        e, why = audit._quiet_source_change(bad, True, None)
        out.append(
            (
                "malformed quiet_source: -> (None, needs ...)",
                e is None and "needs statistic:" in (why or ""),
                "got %s %s" % (e, why),
            )
        )

        e, why = audit._quiet_source_change(p, False, "HA_URL unreachable")
        out.append(
            (
                "HA not live -> (None, the live error)",
                e is None and why == "HA_URL unreachable",
                "got %s %s" % (e, why),
            )
        )

        # demand: window must END at the last scheduled capture (R13, 2026-12-09).
        asked = []
        audit._capture_window = lambda at: (dict(win), None)

        def lh(eid, start, end):
            asked.append((eid, start, end))
            return [], None

        audit._live_history = lh
        audit._demand_rows(man(False, True)["pipelines"]["p"], True, None)
        want = ("binary_sensor.d", "2026-11-30T23:59:30-05:00", win["end"])
        out.append(
            (
                "demand window = 8 days back from the last capture, not from now",
                asked == [want],
                "asked %s, wanted %s" % (asked, [want]),
            )
        )
    finally:
        audit._capture_window, audit._ws_call, audit._live_history = real
    return out


def f_monthly_csv_clock(tree):
    """[(case, ok, message)] - rule_monthly_csv_row at fixed clocks.

    IN-PROCESS, as f_live_check_skipped, for the UI button's 60 s budget. The
    batch fault proves the rule is wired into main(); these prove WHEN it fires,
    which one run at today's date cannot.
    """
    from datetime import datetime

    audit = _audit_module(tree)
    work = tempfile.mkdtemp(prefix="ha_audit_csv_")
    audit.CONFIG = work
    os.makedirs(os.path.join(work, "reports"))
    path = os.path.join(work, "reports", "hvac_monthly.csv")
    miss, unchecked = "monthly-csv-row-missing", "monthly-csv-unchecked"
    to_nov = [("2026-%02d" % m, "30") for m in range(1, 12)]
    to_dec = to_nov + [("2026-12", "31")]
    jan1 = datetime(2027, 1, 1, 0, 30)
    cases = [
        # (name, rows or raw bytes or None, now, expected rule ids, needle)
        (
            "Dec 31 23:59, December not due",
            to_nov,
            datetime(2026, 12, 31, 23, 59),
            [],
            "",
        ),
        ("Jan 1 00:30, December present", to_dec, jan1, [], ""),
        ("Jan 1 00:30, December missing", to_nov, jan1, [miss], "for 2026-12 -"),
        (
            "Mar 5, still missing: does not go quiet",
            to_nov + [("2027-01", "31"), ("2027-02", "28")],
            datetime(2027, 3, 5, 0, 30),
            [miss],
            "for 2026-12 -",
        ),
        (
            "a sparse row (no days) does not count",
            to_nov + [("2026-12", "")],
            jan1,
            [miss],
            "for 2026-12 -",
        ),
        ("file missing", None, jan1, [unchecked], "FileNotFoundError"),
        ("header only", [], jan1, [unchecked], "no YYYY-MM"),
        ("not UTF-8", b'"month","days"\n"\x93","1"\n', jan1, [unchecked], "Unicode"),
    ]
    out = []
    try:
        for case, rows, now, want, needle in cases:
            if rows is None:
                if os.path.exists(path):
                    os.remove(path)
            else:
                body = rows
                if not isinstance(rows, bytes):
                    body = "".join(
                        '"%s","%s"\n' % r for r in [("month", "days")] + rows
                    )
                    body = body.encode()
                with io.open(path, "wb") as fh:
                    fh.write(body)
            del audit.findings[:]
            audit.rule_monthly_csv_row(now)
            got = [(r, m) for _sev, r, m, _fix in audit.findings]
            ok = [r for r, _m in got] == want and all(needle in m for _r, m in got)
            out.append((case, ok, "got %s, wanted %s" % (got, want)))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return out


ENV_FAULTS = [
    ("live-check-skipped", f_live_check_skipped),
    ("state-for-unsupported", f_state_for_branches),
    ("automation-unavailable", f_automation_unavailable),
    ("fetch-health", f_fetch_health),
    ("open-question", f_baseline_asked),
    ("statistics-buffer-truncating", f_baseline_live_numbers),
    ("empty-buffer", f_empty_buffer_demand),
    ("empty-buffer", f_empty_buffer_quiet),
    ("monthly-csv-unchecked", f_monthly_csv_clock),
]


# THE RULE-ID INVENTORY IS DERIVED, NEVER TYPED. Until 2026-08-25 `UNCOVERED`
# was a hand-kept list, and the counts appeared in three more places in
# CLAUDE.md ("32 rule ids... proves 8", "9 of 33", "8 of 32"). All four had
# drifted, and `eod-concurrent` had fallen out of the accounting entirely -
# present in neither FAULTS nor UNCOVERED, so it was invisible to --list while
# looking exactly like a rule someone had considered. That is R10 inside the
# harness that enforces R10, and the R10 answer is to delete the second copy.
def _emitters():
    """{rule_id: {"fail","warn","info"}} scraped from ha_audit.py itself."""
    src = io.open(os.path.join(SRC, "scripts", "ha_audit.py"), encoding="utf-8").read()
    out = {}
    for sev, rid in re.findall(r'\b(fail|warn|info)\(\s*"([a-z0-9-]+)"', src):
        out.setdefault(rid, set()).add(sev)
    # EVERY CALL SITE MUST HAVE YIELDED AN ID. The <20 floor in inventory()
    # only catches the regex failing wholesale; a single
    # fail(SOME_CONSTANT, ...) would drop exactly one id and nothing would say
    # so - the same R8 inversion, one rule at a time. Count the call sites and
    # insist they match.
    # (?<!def ) so the three `def fail(...)` / `def warn(...)` /
    # `def info(...)` definitions are not counted as call sites. Without it
    # this guard fired on a perfectly healthy ha_audit.py - a false alarm in
    # the check written to stop false silence.
    sites = len(re.findall(r"(?<!def )\b(?:fail|warn|info)\(", src))
    matched = len(re.findall(r'\b(?:fail|warn|info)\(\s*"[a-z0-9-]+"', src))
    if sites != matched:
        raise SystemExit(
            "test_ha_audit: %d fail()/warn()/info() call site(s) in ha_audit.py "
            "but only %d gave a literal rule id. The %d unmatched one(s) would "
            "be invisible to the coverage report. Use a literal string, or "
            "teach _emitters() about the new form." % (sites, matched, sites - matched)
        )
    return out


def inventory():
    """(testable, info_only) rule ids.

    fired() matches FAIL|WARN only, so an id emitted solely through info() can
    never be asserted by this harness. That is defensible - an INFO that needs
    an action is a WARN (R8) - but it has to be SAID rather than silently
    dropped, which is exactly how eod-concurrent went missing.
    """
    em = _emitters()
    # AN EMPTY SCRAPE MUST NOT READ AS FULL COVERAGE. Found 2026-08-25 by
    # stubbing _emitters() to {}: `uncovered` became [], --list printed
    # "NOT COVERED (0)", and the percentage read 2600%. Silence indistinguishable
    # from success - R8 inverted, inside the code written to fix an R8
    # inversion. ha_audit.py has had 30+ rule ids since it was worth testing,
    # so anything under 20 means the regex stopped matching, not that the rules
    # went away.
    if len(em) < 20:
        raise SystemExit(
            "test_ha_audit: scraped only %d rule id(s) from ha_audit.py - the "
            "inventory regex has stopped matching, so coverage numbers would be "
            "meaningless. Refusing to report. Check the fail()/warn()/info() "
            "call sites." % len(em)
        )
    info_only = set(r for r, sev in em.items() if sev == {"info"})
    return set(em) - info_only, info_only


# --------------------------------------------------------------------------


def build_tree(dest):
    os.makedirs(dest, exist_ok=True)
    for rel in COPY:
        src = os.path.join(SRC, rel)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(dest, rel)), exist_ok=True)
            shutil.copy2(src, os.path.join(dest, rel))
    for d in COPY_DIRS:
        src = os.path.join(SRC, d)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, d), dirs_exist_ok=True)
    st = os.path.join(dest, ".storage")
    os.makedirs(st, exist_ok=True)
    for rel in COPY_STORAGE:
        src = os.path.join(SRC, ".storage", rel)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(st, rel))
    # Live Lovelace dashboards, added 2026-09-16 for dashboard-boolean-key. Without
    # them that rule falls back to the dashboards/lovelace/ exports, so the suite
    # would prove the fallback while production runs the .storage path - a fixture
    # that tests a different program. Globbed: the set of dashboards is the user's.
    src_st = os.path.join(SRC, ".storage")
    if os.path.isdir(src_st):
        for f in sorted(os.listdir(src_st)):
            if f.startswith("lovelace."):
                shutil.copy2(os.path.join(src_st, f), os.path.join(st, f))
    return dest


def _creds_from_secrets():
    """(token, url) recovered from SRC/secrets.yaml's ha_audit_cmd, or (None, None).

    HA's `!secret` cannot be used inside a string, so the WHOLE shell_command
    lives in secrets.yaml as one value - which means the token is embedded in a
    command line rather than sitting in a field of its own. Parsing it back out
    is less elegant than a dedicated key and considerably safer than minting a
    duplicate.

    Read from SRC, never from the throwaway tree: the temp trees must never
    contain a credential.
    """
    path = os.path.join(SRC, "secrets.yaml")
    if not os.path.exists(path) or yaml is None:
        return None, None
    try:
        with io.open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except Exception:
        # A malformed secrets.yaml is not this harness's problem to report; the
        # audit will still say live-check-skipped, which is the honest outcome.
        return None, None
    cmd = data.get("ha_audit_cmd")
    if not isinstance(cmd, str):
        return None, None
    tok = re.search(r"HA_TOKEN=(\S+)", cmd)
    url = re.search(r"HA_URL=(\S+)", cmd)
    return (tok.group(1) if tok else None), (url.group(1) if url else None)


def run_audit(tree):
    env = dict(os.environ, HA_CONFIG=tree)
    # GIVE THE CHILD AUDIT THE SAME CREDENTIAL THE NIGHTLY RUN USES.
    # Without it the audit under test has no live entity union, sun.sun reports
    # as unresolved, and entity-ref-unresolved fires on the CLEAN tree - so the
    # suite was testing a configuration we do not ship (found 2026-08-25 when
    # Bill ran the button on the HA host). Environment only; nothing is written.
    # Env wins, exactly as CLAUDE.md specifies for the InfluxDB credentials, so
    # an explicit export still overrides this and nothing that worked changes.
    if not env.get("HA_TOKEN"):
        tok, url = _creds_from_secrets()
        if tok:
            env["HA_TOKEN"] = tok
            if url and not env.get("HA_URL"):
                env["HA_URL"] = url
    r = subprocess.run(
        [sys.executable, os.path.join(tree, "scripts", "ha_audit.py")],
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    return (r.stdout or "") + (r.stderr or "")


def fired(out):
    """Rule ids that produced a FAIL or WARN."""
    return {r for r, _m in findings(out)}


def findings(out):
    """(rule_id, message) pairs.

    RULE ID ALONE IS NOT ENOUGH. Direction 1 used to subtract clean-tree rule
    IDS from faulty-tree rule IDS, which silently erases any rule that already
    fires for an unrelated reason - the injected fault then reads as "did not
    fire" when it fired correctly with a different message. Found 2026-08-25:
    entity-ref-unresolved fires on the clean tree whenever the live check is
    skipped (the sun.sun false positive), so its injector reported a failure it
    had not caused. Comparing messages distinguishes the two.
    """
    out_set = set()
    for line in out.splitlines():
        m = re.match(r"^(FAIL|WARN)\s+([a-z0-9-]+)\s+(.*)$", line)
        if m:
            out_set.add((m.group(2), m.group(3).strip()))
    return out_set


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", metavar="RULE")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument(
        "--json",
        action="store_true",
        help="machine-readable single line, for script.ha_audit_tests",
    )
    a = ap.parse_args()
    say = (lambda *x: None) if a.json else print

    all_faults = FAULTS + SOLO_FAULTS + ENV_FAULTS
    covered = set(r for r, _ in all_faults)
    testable, info_only = inventory()
    uncovered = sorted(testable - covered)
    ghosts = sorted(covered - testable)
    if a.list:
        print("COVERED (%d):" % len(covered))
        for rid in sorted(covered):
            print("   ", rid)
        print("\nNOT COVERED (%d) - no fault injector written yet:" % len(uncovered))
        for rid in uncovered:
            print("   ", rid)
        if info_only:
            print(
                "\nINFO-ONLY (%d) - untestable here by construction, because "
                "fired() matches FAIL|WARN:" % len(info_only)
            )
            for rid in sorted(info_only):
                print("   ", rid)
        if ghosts:
            print(
                "\nSTALE INJECTORS (%d) - assert a rule id ha_audit.py no "
                "longer emits:" % len(ghosts)
            )
            for rid in ghosts:
                print("   ", rid)
        print(
            "\ncoverage: %d of %d testable rule ids (%.0f%%)"
            % (
                len(covered),
                len(testable),
                100.0 * len(covered) / max(len(testable), 1),
            )
        )
        return 0

    # The clean tree's own findings ARE the baseline. Direction 1 asserts each
    # rule id appears in (faulty - clean), so a genuine WARN in the live house
    # can neither mask a rule nor fail the suite - which it did until
    # 2026-08-25, contradicting DoD step 2 ("WARN count must not INCREASE").
    #
    # This also retires `expected_noise`, whose sentinel was keyed off HA_URL
    # while the audit gates its live fetch on HA_TOKEN. Following the command
    # documented in CLAUDE.md (HA_URL, no token) made the harness expect
    # silence, get live-check-skipped, and report a spurious SUITE FAILED.
    # A skip now appears in BOTH trees and cancels.
    work = tempfile.mkdtemp(prefix="ha_audit_test_")
    failures = []
    try:
        # ---- direction 2: clean tree must be clean ------------------------
        say("DIRECTION 2  clean tree must produce no FAIL/WARN")
        clean = build_tree(os.path.join(work, "clean"))
        clean_out = run_audit(clean)
        clean_findings = findings(clean_out)
        clean_ids = {r for r, _ in clean_findings}
        # When the live check did not run, the audit is measurably worse: the
        # sun.sun false positive returns (CLAUDE.md, SESSION PROTOCOL). Any
        # covered rule firing on the clean tree in that state is an ENVIRONMENT
        # gap, not a broken rule, and saying "X fired on the CLEAN tree" without
        # that context sends you hunting the wrong thing.
        live_skipped = "live-check-skipped" in clean_ids

        # ONLY these rules read the live entity union, so only these can be
        # false-positived by its absence. Attaching the explanation to any
        # other rule is a confident wrong answer - the first cut of this note
        # put it on generated-doc-stale, whose actual fix is gen_reference.py.
        LIVE_DEPENDENT = {
            "entity-ref-unresolved",
            "phantom-entity-id",
            "entity-missing",
            "doc-ids",
            "generated-doc-ghost",
        }

        def why_for(rid):
            if rid == "live-check-skipped":
                return (
                    " -- ENVIRONMENT, not a broken rule: the harness itself "
                    "could not reach HA, and the WARN's own message says why"
                )
            if live_skipped and rid in LIVE_DEPENDENT:
                return (
                    " -- ENVIRONMENT, not a broken rule: the live check did "
                    "not run here (no HA_TOKEN), which reintroduces the "
                    "known sun.sun false positive. Give the harness a token "
                    "so it tests the audit as actually deployed."
                )
            if rid == "automation-unavailable":
                return (
                    " -- the LIVE HOUSE has an unavailable automation right "
                    "now (a finding about the house, not a broken rule)"
                )
            if rid == "fetch-health":
                return (
                    " -- a LIVE fetch sensor is down or on its fallback right "
                    "now (a finding about the house, not a broken rule)"
                )
            return ""

        if clean_ids:
            # Shown, never hidden (R8), but not a suite failure: these are
            # findings about the HOUSE, not about the audit.
            say(
                "   baseline: %d pre-existing finding(s) in the live config, "
                "excluded from direction 1" % len(clean_ids)
            )
            for rid in sorted(clean_ids):
                say("      - %s" % rid)
        else:
            say("   OK - clean tree silent")
        # R7 direction 2, stated per rule: a covered rule must NOT fire on a
        # clean tree. Sharper than "no findings at all", and unaffected by
        # whatever else the house happens to be reporting today.
        compromised = set()
        for rid, _fn in [(r, f) for r, f in all_faults if not a.only or r == a.only]:
            if rid in clean_ids:
                compromised.add(rid)
                failures.append("%s fired on the CLEAN tree%s" % (rid, why_for(rid)))
                say("   FAIL - %s fired with no fault injected%s" % (rid, why_for(rid)))

        # ---- direction 1: each fault must fire its rule -------------------
        selected = [(r, f) for r, f in all_faults if not a.only or r == a.only]
        if a.only and not selected:
            say("no such fault: %s" % a.only)
            return 2

        batch = [(r, f) for r, f in selected if (r, f) in FAULTS]
        solo = [(r, f) for r, f in selected if (r, f) in SOLO_FAULTS]

        if batch:
            say("\nDIRECTION 1  %d fault(s) injected together" % len(batch))
            tree = build_tree(os.path.join(work, "faulty"))
            for rid, fn in batch:
                fn(tree)
            # Message-level delta, so a rule that already fires for another
            # reason can still be shown to have fired for THIS fault.
            got = {r for r, _m in findings(run_audit(tree)) - clean_findings}
            for rid, _ in batch:
                ok = rid in got
                say("   %-4s %s" % ("OK" if ok else "FAIL", rid))
                if not ok:
                    failures.append("%s did not fire" % rid)

        for rid, fn in solo:
            say("\nDIRECTION 1  %s (isolated)" % rid)
            # Named by injector, not rule id: two SOLO faults may share a rule
            # id (duplicate-automation-id has a same-file and a cross-file one),
            # and build_tree reuses an existing dir without clearing it.
            tree = build_tree(os.path.join(work, "solo_" + fn.__name__))
            fn(tree)
            got = {r for r, _m in findings(run_audit(tree)) - clean_findings}
            ok = rid in got
            say("   %-4s %s" % ("OK" if ok else "FAIL", rid))
            if not ok:
                failures.append("%s did not fire" % rid)

        # Environment faults reuse the clean tree: the fault is the env, not a file.
        for rid, fn in [(r, f) for r, f in selected if (r, f) in ENV_FAULTS]:
            say("\nDIRECTION 1  %s (environment faults, clean tree)" % rid)
            for case, ok, msg in fn(clean):
                say("   %-4s %s: %s" % ("OK" if ok else "FAIL", rid, case))
                if not ok:
                    failures.append("%s (%s) failed: %s" % (rid, case, msg[-160:]))
    finally:
        if a.keep:
            say("\ntrees kept at %s" % work)
        else:
            shutil.rmtree(work, ignore_errors=True)

    if a.json:
        import json as _json

        summary = (
            (
                "SUITE PASSED - %d rule(s) proven in both directions"
                % len({r for r, _ in selected})
            )
            if not failures
            else ("SUITE FAILED (%d): %s" % (len(failures), "; ".join(failures)))
        )
        sys.stdout.write(
            _json.dumps(
                {
                    "passed": not failures,
                    "summary": summary,
                    "failures": failures,
                    "covered": len(covered),
                    "total_rule_ids": len(testable),
                    "uncovered": uncovered,
                    "info_only": sorted(info_only),
                }
            )
        )
        return 1 if failures else 0

    print("\n" + "=" * 60)
    if failures:
        print("SUITE FAILED (%d)" % len(failures))
        for f in failures:
            print("   " + f)
        return 1
    print(
        "SUITE PASSED - %d rule(s) proven in both directions"
        % len({r for r, _ in selected})
    )
    print(
        "%d of %d testable rule ids covered; run --list for the gap"
        % (len(covered), len(testable))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
