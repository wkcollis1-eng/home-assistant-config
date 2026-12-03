# pending

Open items. Anything RESOLVED is closed and lives in CHANGELOG.md.

Moved verbatim out of CLAUDE.md on 2026-09-16 so it loads only when
needed. "Above"/"below" in this text may point into CLAUDE.md.

---

## PENDING (address in next update)

### P3 — Dehumidifier SPC 68 °F curve: re-fit after the spring warm-up [MEDIUM]
Live since 2026-10-23 14:14 (restart, reseed). The fit, the build and the reseed
are in CHANGELOG.md [2026.10.23]. What is left is the curve's own test:
1. Until the basement warms back above 62.4 °F, a night of 2 or more cycles is an
   EXCUSED skip, never a capture: it read 62.07 °F at 14:14 on 2026-10-23 [M].
   The slots keep the October 68 °F seed until then (mean 455.9 W, limits
   454.1-457.7 W [M, live, 2026-10-23]), so the first spring capture is judged
   against October limits. Nothing automates on the out-of-control binary.
2. Re-fit once `sensor.dehumidifier_steady_inlet_temperature` has covered
   62.4-72 °F again. Widen the range in `sensor.dehumidifier_steady_outside_fit`
   only on a new fit, never by moving the bounds alone.
3. Falsifier [I]: the normalised weekly mean tracks basement temperature by more
   than ~2 W across the range. Then the curve is wrong, not the machine, and an
   out-of-control on the 68 °F series is read as the curve until shown otherwise.
4. **2026-11-07: a +3 W compressor shift the curve does not explain** (CHANGELOG [2026.11.07]).
   Since ~10-29 runs sit above the curve inside the fit range too [M: n=17 after 10-23 14:14,
   +3.25 W, t=5.2; fit period n=434, mean +0.01 W, sd 2.51]. Item 3's trigger is met (weekly
   mean 454.48 -> 458.52 W as the basement cooled [M]) but not its conclusion: at the same
   temperature the weeks differ, so the cause is time, not the curve's shape. Ruled out [M,
   InfluxDB]: a re-fit (leaves a 2.97 W weekly range at 62-64 °F); plug voltage; node RH;
   furnace heat or blower (0 min in every power band 11-04..11-07 while the shift held
   +2.8..+3.7 W a day); off-time (the shift survives it, +3.42 W, t=7.9, n=482); node drift
   (node minus Shelly +0.31..+0.41 °F daily 10-01..11-07, no step); the fan (fan-only
   57.1-58.5 W, flat). So the extra watts are compressor-side, or a plug-metering gain shift
   the fan's 57 W cannot resolve [D: 3.25 W / 455 W = 0.7 %]. One change at a time:
   a. Shelly at the E080 intake from 2026-11-08 (Bill). The curve was fitted on the node, so a
      steady intake-node offset is already in its intercept: only a change since ~10-29 can
      explain the shift, and one reading cannot confirm it. Intake minus node at or below 0
      makes the intake unlikely (it would have had to read ~1.1 °F colder than the node before
      10-29 [D: 3.42 W / 3.07 W/°F; slope at 62 °F = 4.920 + 2(0.154)(62-68)]). It confirms only
      if the per-run residual tracks intake minus node at ~3 W/°F. The Shelly's own offset to
      the node is known: they sat side by side until 11-08 (Bill, 2026-11-07), so the Shelly
      reads 0.31..0.41 °F low [M: daily node minus Shelly, 10-01..11-07]. Intake on the node's
      scale = Shelly + ~0.36 °F [D: midpoint]. Side by side, the node-drift test above is direct.
      R18: the Shelly writes a median 12 min apart (p90 84, max 234) vs the node's 0.2 [M: n=328,
      7 days to 2026-11-07, InfluxDB], so a steady-window intake value is usually carried from
      before the run. Read (a) over days; it can refute, and b is the test that can confirm.
   b. Then clean the filter (never cleaned since 2026-08-01): the one intervention with a clean
      before/after. Not back near 0 within a day of runs means not the filter [D: one day is
      ~7 runs, sem 2.51 / sqrt(7) = 0.95 W, so a 3 W drop is ~3 sem].
   `binary_sensor.basement_rh_sensors_disagree` (tolerance 1.0 %RH [M]) will trip while the
   Shelly is moved; nothing automates on it. Do not re-fit or widen the range until this is
   explained: every run below 62.41 °F is from the shifted weeks.

### P11 — SCM tamper baselines need history before they can alarm [LOW]
```
gas       TamperPhy 3 on all 61 frames ever received; TamperEnc 0
electric  TamperPhy 0 on all 1,704 frames;            TamperEnc 0
A constant is a meter-type characteristic, not an event — alarming on the
VALUE would fire forever and be muted within a day. The signal is a
TRANSITION. Sensors exist now so history accumulates; add a change-detect
alarm once gas has a few weeks of frames. 61 frames is not a baseline.
```

### P14 — `snapshot-bot` Grafana service account is unaccounted for [LOW]
```
Two Editor-role Grafana service accounts exist: ha-grafana-snapshot and
snapshot-bot. secrets.yaml's grafana_token is confirmed (2026-09-11, via
last-used-timestamp correlation) to belong to ha-grafana-snapshot.
snapshot-bot's token is not referenced anywhere in this repo or in any
documented env var. Either an intended spare/rotation credential nobody
wrote down, or leftover from something retired. Find out which before
trusting it for anything; if leftover, delete the service account rather
than leave a live Editor-role token with no known owner or purpose.
```

### P16 — press "Reset peaks" at the first real heat call (multiple reasons stacked now) [MEDIUM]
```
Pre-existing reason: sensor.furnace_peak_watts is a COOLING-mode number until
the furnace's first heat call this winter (heat mode adds the inducer motor
and igniter, unmeasured). See backup_sizing.yaml and the card header.

Added 2026-09-11: sensor.backup_essentials_peak_watts (the actual SIZING
number) is latched at 3395 W, occurred 2026-08-24T06:43:08 - from BEFORE the
coffee-maker-to-Family-Room swap, i.e. it includes a load no longer on the
bank. It will not self-correct on its own (a new peak would have to exceed
3395, unlikely soon) and will not be reset early: input_button.reset_load_
peaks clears ALL peaks at once (fridge, furnace, HWH, monitoring), and Bill
chose to wait rather than lose the furnace's cooling-mode baseline before a
heat-mode reading exists. Until the reset, 3395 W looking stale on the card
is EXPECTED, not a bug - do not "helpfully" reset early.
```

---

### P17 — SDR per-packet signal level: implement and gate it [MEDIUM]
```
NEXT SESSION ITEM, at Bill's request 2026-09-17. The full procedure is written
up in docs/sdr-signal-level.md - read that, not this summary.

WHAT: rtlamr reports no signal level at all, so antenna and POSITION questions
currently have no instrument (capture rate is the wrong one, and it saturates).
The route: rtlamr's own -samplefile dump, which it writes only around packets
it decoded, read offline by rtl_433 -M level on Windows off the H: share. The
pipeline keeps running - no need to stop rtlamr2mqtt.

STATE, corrected 2026-10-23 (this said "nothing deployed, nothing run" from
09-17 on). The route RAN 2026-09-17/18 for the gain sweep (CHANGELOG
[2026.09.18], "SDR gain sweep closed"): `-samplefile` on, rtl_433 -M level
over the dump, then `-samplefile` removed again by scripts/sdr_gain_set.py.
Gate (doc section 6), as far as that run shows:
- step 1 MET: rtl_433 decoded all three meters from the dump, so [I1]
  survives;
- step 4 MET: median rssi -2.42 / -3.17 / -1.30 dB for water / gas /
  electric [M, n = 594 / 273 / 343, overnight 09-17/18];
- step 2 NOT RECORDED: whether any id besides the three meters decoded;
- step 3 NOT SCORED: rtl_433 re-decoded 2.324/min against 5.573/min
  delivered on the evening AGC blocks [M], and decoding each 65,536 B block
  alone recovers different packets from decoding the whole file (open, same
  entry).
FIRST ACTION: steps 2 and 3 on a fresh dump. The survey waits for them.

NEEDS BILL (R12): one add-on config change plus a restart - see that doc's
section 3, including why fixed gain takes BOTH rtltcp -g 40 and rtlamr
-tunergain=40 (the first sets it, the second stops rtlamr handing the tuner
back to AGC on connect; -g 40 on its own is inert), and why -s 2621440 must be
kept. The doc's gain bullet asserted the opposite until 2026-09-17 - corrected
in place with the source citations, R13.

DO NOT move the antenna while the 09-18..09-24 ledger row is live; the survey
in section 8 voids it.

2026-10-16: that row is SCORED - FALSIFIED on water, but the timing does not
put it on the antenna (CHANGELOG 2026.10.16). It no longer constrains a move.
Water capture switches level for days at a time, so judge any placement
change by same-hour A/B, not day against day.
```

---

### P18 — SDR reading guard + add-on config drift check: build it [HIGH]
```
NEXT SESSION ITEM, at Bill's request 2026-09-18. The full design is in
CHANGELOG.md [2026.09.18], "NEXT SESSION: SDR reading guard" - read that, not
this summary.

WHY: 9/13 water zeros were a valid-but-wrong add-on protocol (Bill's typo), and
nothing downstream questioned a 0. Two glitches had to be hand-repaired out of
statistics, utility meters, InfluxDB, the CSV and recorder states.

WHAT: Layer A - the three *_meter_* template sensors become trigger-based and
reject/hold implausible readings (limits from measured max rates), with a
10-min alarm and a reanchor script. Layer B - export the rtlamr2mqtt options to
a tracked file, and an ha_audit rule sdr-config-drift.

STATE: design only, replay-tested offline. Nothing deployed.

FIRST ACTION: ask Bill the two open decisions in that entry (hold-vs-unavailable,
drift-rule workflow). Build nothing that depends on them until answered.

REPLAY VECTOR, 2026-10-02: gas_meter_volume 569842 -> 569840 at 09-21 08:23:29,
back to 569842 at 08:24:01 [M, InfluxDB]. sensor.gas_monthly lost 2 ft3 there
and 2 more at 09-15 11:02:18, so its September last_period is 1050 against the
register's 1054 [M].
```

### P19 — `*_last_year` bill helpers: a second copy, with a guard that misfires [LOW]
```
Found 2026-09-22 building the Cost Overview (CHANGELOG [2026.09.22]).

1. R10. input_number.{electricity,gas}_bill_{amount,kwh|ccf}_last_year now hold
   the same value as the new *_archive_ly_<latest statement month>_* slot. Six
   sensors in configuration.yaml read them (effective_rate_last_year x2,
   usage_change_yoy x2, bill_change_yoy x2; the rate_change_yoy pair reads the
   first two), and the live Billing view shows four.
2. Their Save Bill guard compares ONE field (`archive_val != current_*`). When
   this year's integer kWh or CCF equals last year's for that month, that helper
   silently keeps the PREVIOUS month's last-year value. The new _ly_ roll is
   gated on the year stamp and is not affected.

FIX (not built): point the six sensors at the _ly_ slot for the latest statement
month, then retire the four helpers and their eight save-automation steps.
Touches the existing Billing view's YoY cards, so it needs its own session.
```

### P23 — `ha_audit.py` entity-ref rule is blind to bare list items and flow lists [MEDIUM]
```
Opened 2026-09-26. rule entity-ref-unresolved reads only states('x')-style
calls and single-id `entity(_id):` lines. An id in a bare list (a trigger's
entity_id list, a history-graph entities list) or in [a, b] is never checked.
Proven by R2: a family id injected into the office package's trigger list
passed the audit at 0 FAIL, 0 WARN. Stopgap gate used for the mmwave deploy:
C:/Users/wkcol/ha-data-repairs/refs_check.py (live states + services + the
package's own declarations). Fix: widen the rule, add both shapes to
test_ha_audit.py (fires on the injected id, silent on the clean tree), then
retire refs_check.py rather than keep two checkers (R10). CHANGELOG
[2026.09.26].
```

### P24 — office mmWave bathroom filter live 2026-09-27: scored HIT, open for tuning [LOW]
```
Opened 2026-09-26. Presence lamp control went live ahead of repo item 11
(design doc, "office max gates: measure at the mount"). On the bench, a
person in the bathroom next door read 7.4-10.3 ft, gates 3-4, and fired the
lamp three times [M, design doc line 1214]. Expected symptom until fixed:
the lamp comes on in an empty dark office while the bathroom is in use, and
goes off after the idle timeout. Needs Bill at the mount: measure, set the
gates in esphome/, real-compile, flash via Device Builder. Close when a
bathroom occupancy with the office empty produces no presence edge.
CHANGELOG [2026.09.26].

First at-mount measurement, 2026-09-26 (Bill: "around 9:10 was in the
bathroom"; office empty, label "no one present"). The lamp came on at
21:10:06 EDT. From 21:09:50 the still target read 104.7-121.7 in [M: HA
history, sensor.office_mmwave_still_distance, n=10 changes] = gates 3-4
[D: 29.5 in per gate], inside the bench's 7.4-10.3 ft: the bench result
holds at the mount (n=1). Risk for the fix: his walk-in was first seen as a
moving target at 116.5 in at 21:10:47, also gate 3, so the doorway may share
gates 3-4 with the bathroom and a max-gates cut could see entries late [I:
falsified if the doorway reads under 88.6 in at the mount]. Where the door
sits is part of the mount measurement this item waits for.

At-mount bathroom run, 2026-09-27 (Bill: office empty, label "no one present"
13:13:47-13:26:34Z, repeated trips in and out of the bathroom): 8 presence
edges in 12.8 min, lamp lit once at 13:24:00Z [M: HA history]. Every edge
opened on a moving target at 89.4-118.1 in (gate 3), energy 21-46; the still
target reached 132 in (gate 4), energy up to 99. Nearest reading of the whole
run 89.4 in [M, full-rate target series]. Per-gate peaks, ~1 frame per 5 s
[M]: g2 move 11 / still 17 against 40 / 40, g3 still 47 against 40, g4 still
100. The [I] above is CONFIRMED: 10 of 10 labelled walk-ins 09-26/27 first
read 115-117 in at energy 26-49 [M], so the doorway is gate 3 and no
first-frame or energy rule separates entry from bathroom. Approach does:
every walk-in reached <= 88.6 in with energy > 40 within 1.4-5.0 s [M, n=10];
the bathroom never did.
Candidate fix (DROPPED 2026-09-27, see below): max_move_gate 2 AND max_still_gate 2. Replay of the sampled
per-gate energies, 09-26 14:31Z - 09-27 13:32Z (it matches actual presence
in 81,824 of 82,860 s [M]): 0 dropouts in 15,372 s labelled occupied at every
cap down to move 1 / still 2; empty-room edges 31 actual -> 3 at cap 2, and
all 3 are real walk-ins labelled late (18:51:49Z, 22:53:33Z, 01:10:49Z).
Still must be capped too: still 3 kept one bathroom edge. Cost: lamp-on
+1.4-5.0 s [M, n=10], and nothing detected past 88.6 in (7.4 ft).
Limits: the replay sees ~1 frame in 5 and found 11 of the 31 actual empty
edges at today's 4/4, so its bathroom silence is weak evidence; that the
module reports the NEAREST over-threshold gate is [I]. Falsifier for both: a
live 2/2 write, then the same bathroom run - any presence edge kills it.
A max-gate write RESTARTS the radar [S: esphome 2026.9.0 ld2410.cpp:697-726];
the reconciler re-opens engineering mode under the calibration hold (common
file 1032-1034). The YAML change blocks on open_questions.yaml 2026-09-27
(anywhere still past 7.4 ft?).

Second run, 2026-09-27, and the cap dropped. Bill set both max gates to 2 at
~13:42Z and repeated the run (label "no one present" 13:43:17Z, office empty
from the presence-off at 13:43:47Z to 13:47:51Z): 5 presence edges in 4.1 min,
every one gate 3, 92-118 in, energy <= 43 [M: HA history]. It was NOT a cap
test. The writes were Developer Tools > States "set state": the logbook
entries carry a user id but no context_service, the states read "2" where a
real set_value reads as a float ("70.0", G0 on 09-26), and no engineering-mode
restart followed [M]. That
path changes HA's record only; the radar stayed 4/4, and HA still showed 2/2
afterwards. R13: my instruction said "Set ... from 4 to 2" without naming the
path (dashboard, or Actions > number.set_value), so the ambiguity was mine.
Bill's answer to the open question (2026-09-27): "the door way" - he stays put
there, 115-117 in, gate 3 [M: first reading of 11 of 11 walk-ins]. A 2/2 cap
would read him empty in the doorway, so the cap is dropped.
Proposed instead, NOT built: presence may only START when a target is inside
70 in; once started, any detection holds it. Across both runs the bathroom
never came nearer than 89.4 in [M: 112 target readings, 13 edges, both target
kinds, full-rate distance series], a 19.4 in margin [D: 89.4 - 70]. Every
walk-in reached <= 70 in within 1.7-4.5 s, median 2.9 [M, n=11]; that is the
lamp-on delay the rule would add. Other thresholds tried: <= 88.6 in, 11/11
walk-ins, median 2.1 s, but only 0.8 in of margin [D]; <= 60 in, 10/11 [M].
Failure modes: (1) someone who only ever stands in the doorway never starts
presence; (2) a bathroom trip straight after leaving the office holds
presence and the lamp on, because holding cannot tell doorway from bathroom.
Limits: 2 runs, one morning, one person; other bathroom activity (a shower,
a longer stay) is unmeasured. Falsifier: any bathroom target reported
<= 70 in. Layer (HA package
vs firmware) awaits Bill.

BUILT, 2026-09-27 (Bill: "yes to both" - build it as an HA change, and set
the max gates back to 4 with a real write). Title changed from "max gates
still 4/4 while the lamp is live": 4/4 is now deliberate.
Max gates: a real number.set_value 4 restarted the radar but HA kept the
States-tab '2'; homeassistant.update_entity fixed both, '4.0' from 14:03:04Z
[M]. The ESPHome integration drops a device report equal to its cache [S:
HA 2026.9.3 esphome/entry_data.py:459-470].
Filter: binary_sensor.mmw_office_occupied in packages/mmwave_presence.yaml,
live 14:31Z. The lamp-on trigger and its post-wait re-check follow it;
sensor.mmw_office_state reads DETECTED_FAR for presence with no approach.
Replay of the deployed template text [M]: bathroom 0 occupied edges from 13
raw edges; walk-ins 11/11, 1.7-4.3 s, median 2.4. This supersedes the
1.7-4.5 s / median 2.9 above, which was read from whole-second times. From
09-26 11:41Z to 09-27 13:31Z: raw on-edges 48 -> occupied 17, "no one
present" 36 -> 3 (all late-labelled walk-ins), 1 s lost while seated/moving.
The gate and the details are in CHANGELOG [2026.09.27].
CLOSE WHEN: a live bathroom run with the office empty and labelled shows
DETECTED_FAR and no occupied on-edge, AND a straight walk-in reaches occupied
within 5 s of the presence edge. Both are pre-registered in the CHANGELOG
ledger (2026-09-27). Score from the history of binary_sensor.office_mmwave_
presence, binary_sensor.mmw_office_occupied, sensor.mmw_office_state and
input_select.mmw_office_label, all recorded.
RECORDER CAVEAT: the package excludes the moving/still distance series
(added 2026-09-22). That is not yet in force and starts at the next HA
restart. The filter reads live state, so it keeps working, but the falsifier
above ("any bathroom target <= 70 in") can then no longer be checked from
history. Keeping the two series costs 33,144 rows/day [M: 24 h to 14:40Z,
two test runs included]. That is Bill's decision.
SCORED, 2026-09-27 - HIT, both halves, first run (n=1). With the office
labelled "no one present" (14:42:46-14:46:48Z): 4 presence on-edges, each
DETECTED_FAR, 0 occupied on-edges [M]. Nearest bathroom target 89.0 in
(still, n=14 flag-on readings), margin 19.0 in [D: 89.0 - 70]. Walk-in:
presence -> occupied in 2.4 s, crossing at 65.7 in [M]. The lamp stayed off,
but the room was lit (EMPTY_LIT), so the lamp half did not discriminate.
CLOSE WHEN is met. Kept open for the tuning Bill named ("we need the 2
distance readings for tuning"), at LOW, since the lamp fault is fixed.
RECORDER CAVEAT RESOLVED, same day: Bill kept the two distance series. They
are out of the exclude list (source + derived package, CHANGELOG
[2026.09.27]), so history continues across the next restart. Re-exclude
them when the tuning is done.
PRODUCTION RECORD, 2026-09-28. The only "no one present" occupied on-edge
since 14:31Z 09-27 (00:25:40Z 09-28) was Bill: "yes i entered and forgot to
hit the button" (open_questions.yaml, 2026-09-28). So the filter has 0 false
starts in 12.91 h labelled empty [M: HA history to 09-28 12:20Z].
GO-LIVE DECISIONS, Bill, 2026-09-28 - authoritative, do not re-open:
- Idle timeout: input_number.mmw_office_idle_timeout = 10 "works well for
  me". The off automation waits max(10 - 30, 0) = 0 s past the radar's own
  30 s hold [D: package `for:` template, live values read 09-28], so the lamp
  goes off ~30 s after the last detection. Any value 1-30 behaves the same;
  only above 30 adds time; 0 means never off.
- Lux: input_number.mmw_office_lux_on = 30 "works well for the room". It
  stays a dashboard helper so he can adjust it.
- Heat-on test (collection B, design doc A6) WAIVED: "no curtains in the
  room, no plants that could move with the breeze". Blower-on behaviour is
  therefore unmeasured [M: every mmw_office_cal_class sample since deploy
  is blower_off]; the first heating-season week is a first observation, not
  a gate.
INSTALLED + SEEDS, 2026-09-28 (Bill: "flashed ... change the seeds to
30/10"). Firmware 0.4 is on the node and P25 is closed (CHANGELOG
[2026.09.28]). The seed automation now writes 30 lx / 10 s into a helper
that reads 0, not 18 / 120 [M: loaded config read back after the reload].
A10 (power cycle, sitting still), n = 1, at the 0.4 Install [M: HA
history]: presence on at 12:52:48.5Z, 3 s after boot; off at 50.3 with
the radar's OUT pin following at 50.4, so the module itself dropped the
target. Lamp off at 50.7 (idle 10 waits 0 s past presence-off [D]), back
on at 12:53:17.5 when Bill moved: off for 26.8 s [D]. Not the boot push,
whose earliest time is ~12:52:53.4 [D: first frame + 5 s on a 5 s
interval]. The cause is not established [I]; a node log attached across a
boot would decide it. A10's "recovers unaided" is not shown for someone
who stays still: not passed, not failed. Cost at idle 10: one lamp-off per
node boot while someone sits still. The node ran from 09-26 14:20:22Z to
this Install with no boot [M].
Still open here: the tuning Bill named, then the recorder re-exclusion.
With the re-exclusion, also remove the "Target distance (P24 tuning)"
card from the office view (repo source first, then the H: copy per its
note); after the re-exclusion it draws nothing. Added 2026-09-28.
2026-10-02, three asks from Bill (CHANGELOG [2026.10.02]):
- NOTIFICATION REMOVED. "mmWave calibration: contradicted label" went on
  every time he sat down for a minute: the office label has read "no one
  present" since 15:38Z 09-28 (the autoclear downgrades to it and nothing
  moves it back), 86 state changes of binary_sensor.mmw_office_label_
  contradicted 09-28 13:00Z..10-02 12:05Z [M]. The office line is out of
  mmw_label_contradicted_alert (source repo); the alert is family-only now
  and held back from the office package. The binary_sensor stays, recorded:
  it lists the intervals any §5.9 analysis must discard.
- DAYLIGHT ON/OFF BUILT. mmw_office_lux_dim_on: lux below lux_on for 1 min
  while occupied -> lamp on. mmw_office_lux_bright_off: lamp on and latched,
  lux > lux_on + 18 + 5 (= 53 at lux_on 30) for 5 min -> lamp off. The 18 is
  the lamp's own largest measured lift (+10.6..+17.7 lx, n=22 night edges
  [M]); without it the lamp turns itself off and back on. Replay 09-28..
  10-02: 3 dim-ons, 1 daylight-off, 0 off->on within 30 min [D].
  Pre-registered in the CHANGELOG ledger.
- DISTANCE NOT BUILT (R14). Lamp on at ~3 ft, he wants ~6 ft. The lamp
  follows occupied by 0.28-0.40 s [M, n=17]; the delay is in reaching 70 in,
  median 2.51 s from presence on a walk-in [M, n=41], plus up to 1 s of
  distance-sensor throttle. approach_in 84 would give median 1.92 s [M,
  same n] but leave 5 in to the bathroom's 89.0 in [M]. Blocks on
  open_questions.yaml 2026-10-02 (the radar's reading at his 6-ft spot).
- NODE OFFLINE OVERNIGHT, 3 nights ~23:00-07:00 EDT (7.77/8.02/8.01 h [M]),
  lamp held at its last state. Bill: the node shares the computer's outlet,
  which he cuts overnight; he is moving it to an always-on outlet. Check:
  the first night after the move shows no 23:00-07:00 gap in
  sensor.office_mmwave_ambient_light.
- DISTANCE ANSWERED, same day (open_questions.yaml 2026-10-02). His 6-ft
  spot is on the path in from the doorway and reads moving 116.5 / still
  122.0 in, medians [M, n=7 / 48, 12:23:46-12:25:34Z]: the doorway's own
  reading, and beyond the bathroom's nearest 89.0 in. No distance rule on
  this radar can light the lamp there without readmitting the bathroom; the
  lamp waits until he is seen inside 70 in, which on that path is the ~3 ft
  he reported. Left for Bill to choose, none built: (1) approach_in 84,
  median 1.92 s from presence against 2.51 s [M, n=41 walk-ins], 5 in from
  the bathroom's nearest on 2 runs; (2) cut the 1 s distance-sensor
  throttle (firmware), up to 1 s sooner, costs recorder rows; (3) a radar
  that reports direction might separate the bathroom by angle [I: untested;
  falsified if bathroom and doorway targets share a bearing]. Also, n=1:
  standing still at the spot the radar lost him for 47 s (no reading
  12:23:49.4-12:24:36.6Z) [M] - failure mode 1 above, now measured.
- THROTTLE CUT, same day (Bill: "no downside to removing the 1s trottle";
  option (2) above). `throttle: 1s` removed from moving/still distance only
  (energies and detection_distance keep it: recorder-excluded, no logic
  reads them); compiled on ESPHome 2026.9.1, PASS, main.cpp.obj built;
  Bill flashes, then re-runs the bathroom test with the office labelled
  empty. The 89.0 in bathroom nearest was measured through the throttle
  (about one reading a second of a ~10 Hz stream), so it is a bound, not
  a fact, for the full stream (R18). Cost: InfluxDB has no entity filter
  and keeps everything (docs/influx-grafana.md), so a recorder exclude
  will not stop the rows; putting the throttle back will. Ledger row
  2026-10-02 in CHANGELOG.md holds the falsifier.
  CORRECTED same day (R13, mine): that first flash (12:52:57Z) still
  throttled at 1 s - ESPHome 2026.9.1 gives ld2410 distances default
  filters (timeout + throttle_with_priority, 1000 ms) when `filters:` is
  absent. Reading gaps after it: min 0.915 s, median 1.10 s [M, n=213].
  Bathroom run on it (12:54:55-13:00:28Z): 4 DETECTED_FAR on-edges, 0
  occupied, nearest 92.9 in [M] - the throttled stream again, not the
  test. Fixed with `filters: []` (main.cpp: no filter on either distance);
  needs a second flash and a second bathroom run.
  SECOND FLASH 13:14:27Z: throttle gone (gaps median 0.18 s [M, n=179]).
  Bathroom run 13:16:00-13:20:44Z, prediction (a) HELD: 4 DETECTED_FAR
  on-edges, 0 occupied, 0 of 207 readings <= 70 in, nearest 83.5 in [M]
  (per trip 93.7/89.4/85.0/83.5 [M]) - nearer than the throttled 89.0, so
  the margin is 13.5 in [D: 83.5 - 70]. Entry: occupied 1.198 s after
  the first reading inside 70 in [M]; the gate skipped 7 readings while
  "Moving target" was off. Same skip on 8 of 47 throttled-era on-edges,
  0.117-1.103 s, once 12.502 s [M]. Cause (radar move bit vs ESPHome's
  default `settle: 1000ms` on the flags) not separable in HA history [I];
  measure on ordinary walk-ins before any change. The comment above the
  P24 filter ("at a distance update the flag is that frame's own")
  ignores that settle filter (binary_sensor/filter.cpp:107-119): correct
  it at the source with the next package edit.
  NORMAL-PACE ENTRIES 13:29-13:31Z, prediction (b) SUPPORTED: presence
  to occupied 1.92 / 1.92 / 1.52 s [M, n=3] vs throttled median 2.51 s
  [M, n=41], exact one-sided rank-sum p = 0.0093 [D]; no flag skip.
  Confirm on ordinary walk-ins 10-03.
2026-10-11, TUNING DONE (Bill: "tuning done for both the office and family
mmWave so we can exclude"; CHANGELOG [2026.10.11]). All four target
distances are back in recorder.exclude (repo 7df49f0), effective at the
next HA restart, and the "Target distance" cards are gone from both views,
which settles the 09-28 "Still open here" note. Influx keeps every point,
so the tuning history stays in Grafana. The filter comment flagged above
(settle) is corrected at the source (repo c98dfb8). Close condition not
re-scored here: open until Bill says a bathroom occupancy with the office
empty produced no presence edge.
2026-10-16, APPROACH LIMIT 70 -> 82 in (Bill: "increase the light on
distance threshold from 70 to just under the minimum bath room value";
CHANGELOG [2026.10.16]). Live from the 16:12:18Z template reload. Bathroom
nearest, unthrottled: 83.46 in (212 cm) on the labelled 10-02 run [M], and
82.28 in (209 cm) on an unlabelled DETECTED_FAR episode 10-10 17:43:52Z
[M; what it was, I]. 82 is under both; 83 would have started on 10-10 [M,
replay]. Replay 10-02..10-16: 0 new starts in 42 never-entered episodes,
starts a median 0.20 s sooner [M, n=129]. Margin 1 cm [D]. Expected cost
about 1.0 empty-office start per 14 days [D: 1/41 per far episode, order
statistics, exchangeability I]; ledger row 2026-10-16 scores it on 10-30.
Source commit da3a374, pushed 2026-10-16. Rollback copy in
C:\sandbox\mmw_approach_1016.
```

### P26 — ups-monitor "INA260 Alert" reads an unconnected pin: V1.21 fix written, withdrawn until Bill can test [LOW]
```
Opened 2026-10-01. The UPS-Monitor-THT PCB routes INA260 ALERT (socket pin 5,
R2 pull-up) to XIAO D3 = GPIO5. The footprint NAMES that pad "GPIO3". Since
V1.9.2 the firmware has read GPIO3 (D1), which is unconnected [M: KiCad pad
positions; confirmed by Bill, open_questions.yaml 2026-10-01].
binary_sensor.ups_monitor_ina260_alert therefore cannot fire. Its "off"
history is not evidence that ALERT never asserted. Nothing else uses it: the
firmware arms no INA260 alert, no automation reads the entity, and only
dashboards show it. Hence LOW.

V1.21 was written, compiled, and withdrawn the same day.
- What it changes. Outside comments, 4 of 3205 lines [M: diff]:
    - pin `number: GPIO3` -> `GPIO5` under `id: ina260_alert` (the only
      behaviour change);
    - the WARN log text "on GPIO3" -> "on GPIO5";
    - project version 1.20 -> 1.21, and the boot log line to match.
  It also adds V1.21 notes to the header pin map, the changelog and the sensor
  comment.
- Gate. ESPHome 2026.9.1 from PowerShell: main.cpp.obj built, 0 errors,
  EXIT 0 [M]. The one -Wformat warning predates it (the outage-log %u).
- Withdrawn from esphome/ at Bill's request because the Device Builder picks
  up any file there. The git sequence was: 01045d0 (V1.21, auto-commit),
  then 8732be9 (back to V1.20, auto-commit). The device never left V1.20
  (config hash 0x8b6edc04) [M].
- Held at C:/sandbox/ups_v121/: ups-monitor.yaml (V1.21), edit_v121.py (9
  exact-match edits, plus --reverse), and changelog_entry.md (draft). That is
  scratch space and may be wiped; the edits above are enough to redo it.

TO DEPLOY:
1. Re-apply the edits to whatever H:/esphome holds then. edit_v121.py aborts
   if any site has changed.
2. Real-compile on the add-on's ESPHome version.
3. Stage the file only when Bill is ready to Install.
4. Write the CHANGELOG entry dated the Install.
5. Fix the repo docs that still say GPIO3 (D1):
   UPS_SurvivalSleep_Design_Summary_v11.md and v12.md, and the
   DIY-LiFePO4-UPS copy of ups-monitor.yaml.

2026-11-04: SUPERSEDED BY HARDWARE on the deployed board. The monitor is now
on UPS-Monitor Rev 3 (Bill; board file in open_questions.yaml 2026-11-04),
which routes ALERT to D1 = GPIO3, the pin V1.20 reads [M: pad positions].
- Do NOT apply V1.21: on Rev 3, GPIO5 is unconnected.
- Everything above about pins describes Rev 1.
- Rev 3 has no test points. For the test below, ALERT is R1 pad 1 (the
  pull-up's other end is +3V3) or the INA260 socket's Alert pin; GND is TB1
  pin 2. Run it on V1.20 as is: there is nothing to Install.
- TO DEPLOY above is void on Rev 3, step 5 included: docs that say GPIO3
  (D1) are right for this board.
- C:/sandbox/ups_v121/ deleted 2026-11-04 at Bill's request, so nothing can
  load V1.21 by mistake. It survives only in git 01045d0.
CLOSE WHEN, after Install:
- the sensor reads off at idle;
- holding the ALERT test point to the GND test point for >200 ms
  [S: delayed_on] turns it ON with the WARN log line;
- on release it turns OFF.
```

---

### P27 — top-off charger V0.5: flashed; the post-flash steps and T17 [MEDIUM]
```
Opened 2026-10-30. esphome/top-off-charger.yaml is V0.8 (sha1 3f82958602a5),
flashed by Bill 2026-11-24 about 17:51 EST [M: config hash 0x5a2cb048, the local
compile's]. V0.7 (sha1 116df9e36a24) was flashed 2026-11-23 17:49 EST [M: config
hash 0x5fdd1b3c; the 2026-11-24 rebuild of V0.7 gives the same hash].
V0.6 (sha1 3daf29e04028) was flashed 2026-11-23 16:24 EST [M: config hash 0x347e7447].
V0.5 (sha1 523bec0a672c) was flashed 2026-10-30 12:25:15 EDT [M: reset reason
esphome.ota]. Story: CHANGELOG 2026.10.30, and design rev 0.13 in DIY-LiFePO4-UPS.

The first 8 h session ran 2026-10-30 (S7, DONE 22:53:30). L6 answered: no timer in
the circuit, so no layer covers a #2814 failed short (open_questions.yaml).
The DMM check closed 2026-10-31: VBUS is the pack at rest (design rev 0.15).

2026-11-23: V0.6 written (CHANGELOG 2026.11.23, design rev 0.22), compiled on
2026.11.0, host-replayed, and installed by Bill 2026-11-23 (Device Builder). Then:
a. DONE 2026-11-23: the id is sensor.basement_top_off_charger_charge_current_net [M];
   annotated in entity_notes.yaml, ENTITIES.md regenerated. Charge Power,
   Session Charge and Last Session Charge notes now say they use raw I.
b. Bench: Start Permitted stays off for 5 min after boot; a refused Start logs
   "idle offset settling, N of 300 s of idle readings"; Charge Current Net reads
   unknown for 5 min, then about 0 A in IDLE.
   At the flash: Net read unknown until 300.8 s after boot, then -0.035 to
   +0.042 mA [M, n = 57]. Start Permitted was not testable: VBUS 14.422 V is over
   v_start_max 14.40 V, so the start gate held it off.
c. T17 (bench BMS open) now expects FAULT "BMS open" at about 300 s, not 120 s.

2026-11-23: V0.7 written (CHANGELOG 2026.11.23, design rev 0.23): Charge Power Net,
Session Charge Net and Charge After Settle Net. Compiled on 2026.11.0 (config hash
0x5fdd1b3c), host-replayed, installed to H:, and flashed by Bill 2026-11-23 (OTA):
d. DONE 2026-11-23: the version sensor reads config hash 0x5fdd1b3c [M]. Ledger row
   2026-11-23: (a) and (b) as predicted; (c) waits on the first V0.7 session.
e. DONE 2026-11-23: the three ids are live [M]; annotated in entity_notes.yaml,
   ENTITIES.md regenerated.

After the flash, in order:
1. R5: python C:\sandbox\topoff_v05\verify_view_ids.py. It reads the rev 0.3 view
   draft against /api/states. R13, 2026-10-30: run after the flash, it still lists
   all 12 new ids. The draft guessed top_off_charger_; the live ids are
   basement_top_off_charger_ [M], e.g. sensor.basement_top_off_charger_bms_cuts and
   binary_sensor.basement_top_off_charger_status. Fix the 12 in edit_view.py and the
   `.top_off_charger_` patterns in verify_view_ids.py (they cannot match the new
   ids), then re-run: none missing. The sandbox can be wiped: edit_view.py beside it
   rebuilds the draft from H:, and the 12 names are in the CHANGELOG entry.
2. Copy the draft to dashboards/views/, gate it, hand it to Bill to paste (R19),
   then export_dashboards.py. This also clears dashboard-not-pasted.
3. entity_notes.yaml for the 12, gen_reference.py, ENTITIES.md in the same commit.
4. DoD step 5: read the new entities and say what they read. Bill confirms the LED.
5. T17 (a real QD pull) and design section 11's re-run list.
6. V0.8, recommended 2026-11-24 (CHANGELOG [2026.11.24], second entry): FW-5 on
   the CHARGE-delta block mean, dead 0.020 mA, armed 0.040 mA, no low rule; net
   tail figures; a block-current sensor; FW-13 on a block mean. Written 2026-11-24
   at Bill's go, with t_hold_s 32400 (CHANGELOG [2026.11.24], third entry):
   compiled on 2026.11.0 (config hash 0x5a2cb048), host-tested, installed to H:.
   Flashed by Bill 2026-11-24 (Device Builder). After the Install:
   f. DONE 2026-11-24: the version sensor reads config hash 0x5a2cb048 [M];
   g. DONE 2026-11-24: the five new ids are live [M] (Tail Window Mean Net, Tail
      Floor Net, Block Current Net, Last Session Tail Floor Net, Last Session Final
      Window Mean Net); annotated in entity_notes.yaml, ENTITIES.md regenerated
      (DoD 1b);
   h. DONE 2026-11-24 in IDLE: Block Current Net publishes on the 10 s block,
      -0.0052 to +0.0043 mA, no FW-13 FAULT [M, 107 rows]. S23 (count 18,
      2026-11-25) charged on V0.8, whose source holds the LED steady. DONE
      2026-11-25: Bill saw it steady (open_questions.yaml, 2026-11-25);
   i. DONE 2026-11-24: design doc rev 0.24 and the public firmware copy, in
      DIY-LiFePO4-UPS (T15(b) is now about 11 s from settle, and under 20 s for
      a current that starts mid-block). OPEN: the banner paste snippet (R19);
   j. ANSWERED 2026-11-25: S22 was the second, newer pack (Bill;
      open_questions.yaml, 2026-11-24). OPEN: S22's and S23's rows in design
      section 11's bench table wait on Bill's go for a doc revision. S23's
      pack: the same, Bill 2026-11-25 (open_questions.yaml, 2026-11-25);
   k. FAILED 2026-11-25: Time Remaining at Voltage read 9.752 s at S23's DONE,
      not 0 [M]. The session-end path publishes Time at Voltage but not Time
      Remaining [source read] (CHANGELOG [2026.11.25], S23 entry). Cosmetic.
      OPEN: a fix in the next firmware build, not written.
   l. CLOSED 2026-11-25 (Bill; open_questions.yaml, 2026-11-25): no L6 timer,
      because Bill attends each session, so T12 is withdrawn; the #2814 slide is
      lacquered, so T15(a) is closed unrun (T15(b), the test build, stays in the
      re-run list). OPEN: design sections 8 and 11 and FW-6's L6 clause wait on
      Bill's go for a doc revision.
7. V0.9, written 2026-11-25 at Bill's ask (CHANGELOG [2026.11.25], first entry):
   T_hold 43,200 s, T_max 54,000 s, v_start_max 14.45 V, bms_i_dead 0.010 mA, a new
   bms_cut_n (2), k's fix, and i_off_floor's PLACEHOLDER label dropped. In the
   sandbox (C:\sandbox\topoff_v09): host-tested and compiled on 2026.11.1, the
   add-on's version. Bill chose B, 2026-11-25: bms_i_dead stays 0.020 mA and
   bms_cut_n is 3 (CHANGELOG [2026.11.25], "V0.9 option B installed"). Installed
   to esphome/ (sha1 2b3773664dc8) and flashed 2026-11-25 23:13 EST; the config
   hash reads 0xcce30219 [M]. Open: k at the next DONE (ledger row 2026-11-25),
   T17, then the design doc revision and the public copy at Bill's go.
```

### P29 — battery bank `soc_offset_ma`: set it from the first all-Rev-2 bracket [LOW]
```
Opened 2026-11-13 at Bill's request ("how do we make this data actionable").
Figures and reasoning: CHANGELOG [2026.11.13]. Nothing deployed.

TRIGGER: the first clean full charge at or after 2026-11-27 16:31Z, seen as an
update of sensor.basement_battery_bank_monitor_suggested_offset_current. The
bracket that began 2026-11-13 16:31:22Z is the first wholly on Rev 2. A board,
shunt or sense-path change before then restarts the wait.

RULE - one knob, soc_offset_ma:
1. From history at the closure: i = suggested_offset_current (mA);
   b_in, b_out = ah_in/ah_out_since_anchor just before the reset (Ah);
   h = hours_since_anchor just before the reset.
2. s = sqrt((0.01 b_in)^2 + (0.01 b_out)^2 + (0.005 b_in)^2) / h x 1000 (mA).
   That is the firmware's sigma without its 2.67 mA datasheet term: for this
   knob the offset is what is being measured.
3. |i| > 2 s: propose soc_offset_ma = i to Bill (firmware substitution: R2,
   DoD step 6, Bill installs). Otherwise no change.
4. Leave self_discharge_pct_per_month at 0.0. It is the same constant current;
   setting both counts it twice.
5. Check at the closure after that: last_anchor_closure within 2 s x h / 1000
   Ah of 0.
6. Split, for the record only: unseen drain (self-discharge plus anything the
   shunt cannot see) = i + 3.090 mA [D: JP 2026-11-07], IF JP's offset is the
   in-service offset [I]. Below 0 by more than 2 s falsifies that: the path
   outside JP adds offset, so run P-2b on Rev 2 (design note, JP zero
   follow-ups) before quoting a self-discharge rate.
```

### P30 — battery-bank-monitor.yaml: delete INA228 Noise Gauge + Noise State at the next flash [LOW]
```
Opened 2026-11-17 at Bill's request ("make a note to replace the noise at
the next re-flash (when other updates are made)"). Evidence: CHANGELOG
[2026.11.17]; Lifepo4 repo design note, section "Results on Rev 2, twelve
days".

TRIGGER: the next esphome/battery-bank-monitor.yaml change made for another
reason. Not a reason to flash on its own.

WHY: the gauge is an EMA of the idle ENERGY rate, which is the idle draw in
watts, about 0.33 W [M, 11-14 to 11-17]. Its 0.25 / 0.40 W states were set
09-25; TB1 GND has been metered since 09-28, so the state reads "elevated"
for good. With JP it fell to 0.0099 W while sigma fell 0.015 mA [D, 11-07].
It follows the draw, not the noise.

DO (V1.32 line numbers; re-grep, they move):
1. Firmware, 8 hits on 11-17: the on_value lambda on the HW energy sensor
   that feeds only these two (comment "V1.28: idle ENERGY rate as a live
   noise gauge", ~2703-2735); the sensor "INA228 Noise Gauge" (~2870); the
   text sensor "INA228 Noise State" (~3227). Keep ENERGY itself.
2. Grep the whole tree for both ids again before deleting (R4). On 11-17 no
   dashboard, automation or package read them.
3. entity_notes.yaml: the two entries (~505-510); then gen_reference.py.
4. Gate: R2 sandbox, DoD step 6 (esp-firmware-validation); Bill installs.
   After the install, the recorder rows go too (Bill: delete means gone
   from every graph) - ask first, R12.

NO ON-DEVICE REPLACEMENT: two cheap sigma estimators were tested on 6,721
blocks on 11-17 and both follow the zero's position, not the board [D,
design note]. The noise measure that works is the pooled quantizer fit on
InfluxDB data, run from the host when wanted.
```

### P31 — inverter efficiency: the hair-dryer plug-meter test at the next bank discharge/charge test [LOW]
```
Opened 2026-11-22 on Bill's answer to the 2026-11-13 open question ("yes i
will do the hair dryer test at the next discharge/charge test. do not know
when this will happen."). Evidence: open_questions.yaml, the 2026-11-13
inverter-efficiency entry and the hold entry before it.

TRIGGER: the next battery-bank discharge/charge test. No date; Bill sets it.

DO (Bill; the same dryer on low speed, medium heat, through the plug meter):
a. 5 min in a wall outlet.
b. At least 10 min in an inverter outlet.
c. 5 min back in the wall.
   Note the clock time of each move and photograph the plug meter's W and V
   in each stage.
d. At the charge: 5 min of the charger through the plug meter during CC.

THEN (Claude): inverter efficiency = plug-meter W on the inverter x (SEM
step / plug-meter W at the wall) / INA228 DC step, each step read over 70 s
windows either side of the logged times, as on 11-13.

BLOCKS, unbuilt until it runs:
1. The inverter half of the 09-30 split, near 472.7 W DC [M: 11-13 hold,
   n=8 one-minute means, sd 1.25 W].
2. The 0.88 in packages/backup_sizing.yaml (amps_at_bank_v; its comment
   gives no source). It stays until 1 is measured.
3. The [I] that the plug meter read the charger 24.4 % low on 09-30;
   falsified if (d) reads within 5 % of the SEM step on the charger [I].
```

### P32 — yearly resets catch up only ON Jan 1: HA down all day carries the year's totals into the next [MEDIUM]
```
Opened 2026-11-29 from the year-end review Bill asked for ("check HA to
ensure year end transitions without a hiccup"); logged, not built, on his
"log it as a pending item for later". MEDIUM, not LOW: the failure is
silent, and the exposure comes back every Jan 1.

DEFECT: the three yearly resets share one condition, which opens
  {% if not (now().month == 1 and now().day == 1) %} false
so their startup-trigger catch-up works on Jan 1 only:
  reset_yearly_hdd                00:02  packages/hvac_performance.yaml:4337
      (condition :4353) hdd/cdd_cumulative_year_auto, ac_runtime/cycles_year_acc
  reset_yearly_dehumidifier_cost  00:04  packages/dehumidifier.yaml:2515 (:2531)
  reset_yearly_ac_cost            00:06  packages/hvac_performance.yaml:5791 (:5807)
HA down from before 00:02 on Jan 1 until after the next midnight: no reset
ever runs, and the old year's totals keep accumulating as the new year's.

EVIDENCE [M, POST /api/template 2026-11-29: the deployed conditions against
live values, now() replaced by a fixed local timestamp, 4 timestamps]: all
three render true at Jan 1 00:02 and Jan 1 10:00, false at Jan 2 00:02 and
Jan 15 09:00. Script: C:\sandbox\yearend_1129\reset_conditions.py (renders
only, writes nothing).

NO BACKSTOP CATCHES IT:
- HDD: validate_input_numbers_startup (automations.yaml:55, the >8000 test
  at :69) runs at startup only. On a Jan 2 startup the carried total is at
  most 4643.7 + 2015 = 6658.7 [D: 4643.7 M 11-29, plus 31 days at 65 HDD,
  i.e. a 0 degF daily mean every day], under 8000, so it cannot fire then.
  It fires at the first startup after the carried total passes 8000.
- CDD, AC runtime and cycles, AC cost, dehumidifier cost: no check at all.
- ha_audit.py: no rule for a missed yearly reset.

FIX (proposed, not built) - the pattern reset_season_gas_heat_cost already
uses (packages/gas_dhw.yaml:1165, its condition at :1179):
1. One input_datetime reset stamp per automation, not one shared: the
   startup trigger fires all three together, and a shared stamp written by
   the first would close the other two (read/write contention,
   docs/eod-timing.md).
2. The action writes its stamp FIRST, then resets.
3. Condition: roll on any day while the stamp's year < now().year. An unset
   stamp rolls on Jan 1 only, as today.
4. Seed each stamp with a 2026 date - a live helper write, so ask (R12) -
   or the first year keeps the gap.
5. entity_notes.yaml + gen_reference.py for the three new helpers.
Gate: R2 sandbox with the fault injected (a Jan 2 startup must reset, a
second startup must not), gate.py, 2c, check_config, then reload - with
Bill's go-ahead.

ALSO, LESSER (same file, no startup trigger on either):
- csv_yearly_rotation (:5359, 00:03): harmless if missed - cmd_append_daily
  writes hvac_daily_<year>.csv and creates it [M, C:\sandbox\yearend_1129\
  harness.py, faked clock, 21 of 21 checks PASS with a negative control].
- rotate_setback_log_yearly (:5567, 00:05): if missed, 2027 setback rows
  append to the file that holds 2026's. A later manual run archives only
  the old year's rows [M, same harness, a 2027-02-15 run]. Nothing live
  reads the setback CSVs. Its rewrite quotes every field (QUOTE_ALL) where
  setback_csv.py appends unquoted: cosmetic.
- The YTD template sensors show the old year's total from 00:00 until each
  reset runs at 00:02-00:06 on Jan 1 [reading, not measured]: cosmetic.

DEADLINE: before 2027-01-01 if it is to cover this year-end. Until then the
normal path (HA up at 00:02-00:06 on Jan 1) is correct: rendered true above
[M], and the CSV path PASSes in the sandbox [M].

BLOCKS: nothing else waits on it.
```

### Closed — full detail is in CHANGELOG.md, not here

```
P1    `default: []` on every choose:                             RESOLVED
P2    shoulder-season stall validation: the stall cut-out was
      retired instead (Bill, 2026-10-23); CHANGELOG [2026.10.23] RESOLVED
P4    phantom entity references                                  RESOLVED
P5    fabricated limit constants                                 RESOLVED
P6    statistics sampling_size                                   RESOLVED
P7    R900 leak sensors                                          RESOLVED
P8    hvac_ac_blower_* chain retired — it existed, was not
      "never created"; deliberately removed, see CHANGELOG      RESOLVED
P9    LeakNow alarm path built 2026-08-22, level 1 bell-only
      2026-10-04; the Leak-field backstop disabled by Bill on
      purpose ("too many warnings"); CHANGELOG [2026.10.23]     RESOLVED
P10   rtlamr2mqtt duty cycle                                     DEPLOYED
P12   InfluxDB CQs retired, Grafana SPC re-sourced               RESOLVED
P13   statistics-buffer check                                    RESOLVED
P15   backup essentials: coffee maker -> SEM Family Room,
      reload + card paste both confirmed live, see CHANGELOG      DEPLOYED
P20   gas heating season store: rollover catch-up, archive
      stamp, Jan-Jun 2025 fill, previous-month DHW pairing
      (Bill, 2026-09-23); CHANGELOG [2026.09.23]                DEPLOYED
P21   battery-bank SOC from the INA228 CHARGE register: V1.28
      flashed 09-25, anchored at a full charge 09-30; both close
      rows scored (FALSIFIED, VOID); CHANGELOG [2026.10.23]     RESOLVED
P22   battery-bank diag2 test run: 7 tests run, V1.27
      reinstalled, H: diag copy deleted; CHANGELOG [2026.09.25] RESOLVED
P25   office mmWave G0 move 70 made durable: firmware 0.4
      installed, sw 0.4, G0 70.0 at boot; CHANGELOG [2026.09.28] DEPLOYED
P28   SDR receiver to the HA Green: withdrawn by Bill
      2026-11-22 before Stage 0, nothing built; plan kept in
      docs/sdr-green-move.md; CHANGELOG [2026.11.22]             WITHDRAWN
```
