# ENTITIES — GENERATED, DO NOT EDIT

Written by `scripts/gen_reference.py` from `.storage/core.entity_registry`,
the YAML helper declarations, and `pipelines.yaml`. Hand edits are lost on
the next run and `ha_audit.py` FAILs when this file is stale.

To change an annotation, edit `entity_notes.yaml` and regenerate. An id that
disappears from the registry is dropped here automatically — which is the
whole point: the 2026-08-22 audit found 16 of 328 hand-listed ids did not
exist, two of them behind alerts that could never fire.

**Resolution order when you need an entity id: this file, then the registry.
Never from memory, and never inferred from a pattern.**

## AUDIT (packages/audit.yaml)

```
automation.nightly_ha_audit           00:30, guarded
binary_sensor.ha_audit_failing        problem; fail_count > 0
binary_sensor.ha_audit_stale          problem; no run in >2 days
binary_sensor.ha_eod_contention       problem; any eod-* FAIL. Two automations touching one entity at the same trigger second - last writer wins silently. Split from ha_audit_failing because this is the only failure class that corrupts DATA rather than reporting.
input_datetime.ha_audit_last_run
input_number.ha_audit_fail_count
input_number.ha_audit_warn_count
input_number.ha_eod_contention_count  count of eod-* FAILs from the last audit; drives binary_sensor.ha_eod_contention
script.ha_audit                       "Run HA Audit" — the one to call
```

## BACKUP SIZING (packages/backup_sizing.yaml)

```
input_button.reset_load_peaks            pressed 2026-09-21 as the heat-season reset (Bill, 2026-12-08); clears ALL peaks at once
sensor.backup_bank_runtime               ESTIMATE at the 24 h average load; 0.88 inverter efficiency is unmeasured (P31); blank while the SEM is silent
sensor.backup_essentials_avg_24h         THE runtime number; time-weighted, from the integral
sensor.backup_essentials_energy          integration of essentials; power*dt, every ~2 s
sensor.backup_essentials_energy_rate     change_second, kWh/s; precision 12 or it reads 0
sensor.backup_essentials_energy_sampled  1/min sample of a CUMULATIVE total - lossless
sensor.backup_essentials_load            fridge+furnace+Family Room (SEM)+hwh recirc+monitoring_load; attr amps_at_bank_v
sensor.backup_essentials_mean_24h        SUPERSEDED by backup_essentials_avg_24h; point-samples power
sensor.backup_essentials_peak_watts      THE inverter-sizing number; attr amps_at_bank_v (bank's present voltage, not at the peak)
sensor.backup_essentials_sampled         1/min sample so the 24h buffer is 1440 not 43200
sensor.basement_router_peak_watts        latching peak; counted via monitoring_load since P16
sensor.family_room_peak_watts            replaced Counter 2 (coffee maker) 2026-09-11; source is the SEM Family Room CT channel, per Bill (corrected from a single Kasa plug same day)
sensor.fridge_peak_watts                 inrush 18-21x running [D, 2277.4/111.9 = 20.4 on the one start recorded; the 18 is not traced], caught by luck
sensor.furnace_peak_watts                heat-season peak since the 2026-09-21 reset; the August value was the cooling blower
sensor.hwh_recirc_peak_watts             smart plug on the RECIRC PUMP, not a tank
sensor.kasa_fast_poll_interval           Constant 2. Its trigger refreshes the UPS outlet + HWH plugs every 2 s to catch peaks; if it stops, the 5 s tplink poll resumes by itself (2026-09-23)
sensor.monitoring_load                   HA host + UPS outlet + router; runs the WHOLE outage
sensor.monitoring_peak_watts             flat load, peak is near running
```

## BATTERY BANK MONITOR (esphome/battery-bank-monitor.yaml)

```
sensor.basement_battery_bank_monitor_ah_in_since_anchor             V1.28 - Ah in since the current SOC anchor, INA228 CHARGE register (no deadband); reset at every anchor; NAN until loaded
sensor.basement_battery_bank_monitor_ah_out_since_anchor            V1.28 - Ah out since the current SOC anchor, INA228 CHARGE register (no deadband); reset at every anchor; NAN until loaded
sensor.basement_battery_bank_monitor_hours_since_anchor             V1.28 - hours since the current SOC anchor; saved across reboots in 0.1 h steps; NAN until anchored
sensor.basement_battery_bank_monitor_ina228_config_readback         V1.28 - SHUNT_CAL and ADC_CONFIG as read back from the INA228 at boot; the reference the reset check compares against
sensor.basement_battery_bank_monitor_ina228_reset_check             V1.27 - this boot's INA228 reset verdict; intact / first boot / BRIDGED / INVALIDATED
sensor.basement_battery_bank_monitor_last_anchor_closure            V1.28 - CHARGE SOC error found at the last anchor, Ah; > 0 means SOC read high; after a provisional start, that start's error
sensor.basement_battery_bank_monitor_last_charge_session_ah_charge  V1.28 - Ah into the bank this charge session per the INA228 CHARGE register; set at the charger-stop full-charge event
sensor.basement_battery_bank_monitor_last_charge_session_wh_charge  V1.28 - Wh into the bank this charge session, from the CHARGE-register Wh bracket; set at the charger-stop full-charge event
sensor.basement_battery_bank_monitor_mean_net_current_since_anchor  V1.28 - (Ah in - Ah out) / hours since anchor, mA; over an idle bracket, the standing drain the shunt sees
sensor.basement_battery_bank_monitor_soc_source                     V1.28 - which SOC-ladder rung is live; anchored full / manual / provisional x3 / SW-ledger fallback x2
sensor.basement_battery_bank_monitor_soc_sw_ledger                  V1.28 - the V1.27 software-ledger SOC (50 mA deadband), kept for comparison and as the fallback when CHARGE is invalid
sensor.basement_battery_bank_monitor_suggested_offset_current       V1.28 - RECON drain that closes a clean full-to-full CHARGE bracket, mA; candidate for soc_offset_ma
sensor.basement_battery_bank_monitor_wh_in_since_anchor             V1.28 - Wh in since the current SOC anchor, CHARGE-register dQ x bus V per poll (not the ENERGY register); reset at every anchor; NAN until loaded
sensor.basement_battery_bank_monitor_wh_out_since_anchor            V1.28 - Wh out since the current SOC anchor, CHARGE-register dQ x bus V per poll (not the ENERGY register); reset at every anchor; NAN until loaded
sensor.basement_battery_bank_monitor_wifi_power_save_driver         V1.28 - WiFi power-save mode as the driver reports it (B1 check; NONE expected)
sensor.basement_battery_bank_monitor_wifi_tx_power_driver           V1.28 - WiFi TX power as the driver reports it, dBm; re-read every 300 s
```

## BEDROOM PANEL, CORES3 SE (esphome/bedroom-panel.yaml)

```
binary_sensor.bedroom_bedroom_panel_alarm_sounding       on while any of the three alarms (furnace, house power, family room) or a test plays
binary_sensor.bedroom_bedroom_panel_alarm_speaker_fault  only covers an amplifier that fails at boot; it cannot tell that the speaker is silent
binary_sensor.bedroom_bedroom_panel_battery_charging
binary_sensor.bedroom_bedroom_panel_node_status          while this is off, the panel cannot sound the furnace alarm (2026-12-26)
binary_sensor.bedroom_bedroom_panel_usb_power            off = running on its battery; with the SEM meter silent as well, the panel calls it a power cut
button.bedroom_bedroom_panel_node_restart                also ends the 1 h quiet that a tap starts
button.bedroom_bedroom_panel_test_alarm_sound            10 s at the set volume; never silences a real alarm
number.bedroom_bedroom_panel_alarm_volume                1-10, 4 dB a step from Rev 1.4 (2 before), never silent; a real alarm goes to full after 60 s without a tap
number.bedroom_bedroom_panel_touch_threshold             0 = the touch chip's own setting; not proven to change anything on this unit (2026-12-26)
sensor.bedroom_bedroom_panel_battery_level               the power chip's own estimate, 500 mAh base
sensor.bedroom_bedroom_panel_battery_voltage
sensor.bedroom_bedroom_panel_screen_step_time            longest of the nine drawing steps in the last minute; unknown while the screen is dark
sensor.bedroom_bedroom_panel_touch_chip                  touch chip settings at boot and now; this unit answers 0 for all of them, its ID too (2026-12-26)
sensor.bedroom_bedroom_panel_touch_count                 taps since boot; a rise with nobody near is a false touch, which would quiet a real alarm for 1 h
```

## BILLING OVERVIEW (packages/billing_overview.yaml)

```
automation.billing_period_start_meter_lookup  read-date change or Save Bill; zeroes the start first; failure-only notice
input_datetime.electricity_meter_read_date    the bill's service-period END (meter read) - NOT the statement date
input_datetime.gas_meter_read_date            the bill's service-period END (meter read) - NOT the statement date
input_number.electric_period_start_kwh        SDR kWh at 12:00 on the read date; 0 = no valid start
input_number.gas_period_start_ft3             SDR ft3 at 12:00 on the read date; 0 = no valid start
input_text.electric_archive_days              bill days each electric_archive_<mon> slot holds, Jan..Dec; source of electricity_bill_days_previous
input_text.electric_archive_years             year each electric_archive_<mon> slot holds, Jan..Dec; gates the _ly_ roll
input_text.gas_archive_days                   bill days each gas_archive_<mon> slot holds, Jan..Dec; source of gas_bill_days_previous
input_text.gas_archive_years                  year each gas_archive_<mon> slot holds, Jan..Dec; gates the _ly_ roll
sensor.electric_billing_period_kwh            since the meter read; unavailable if no start, SDR stale, or read date older than the latest bill
sensor.electric_bills_ytd                     THE YTD definition - state $; attrs kwh, cost/kwh_last_year, missing_months[_last_year]
sensor.gas_billing_period_ccf                 since the meter read; unavailable if no start, SDR stale, or read date older than the latest bill
sensor.gas_bills_ytd                          THE YTD definition - state $; attrs ccf, cost/ccf_last_year, missing_months[_last_year]
```

## CAPTURE HEALTH (packages/hvac_performance.yaml)

```
binary_sensor.ac_mpc_capture_idle  AC min/cycle skip stamp AND 0 h AC in 7 d; HVAC Pipeline Status reads ac_mpc_capture 'idle', not stale
```

## CLIMATE NORMS

```
binary_sensor.climate_adjusted_efficiency_alert
binary_sensor.climate_cold_snap_today
sensor.climate_norms_status
sensor.climate_norms_today                       State ok/error. Attributes: NCEI 1991-2020 BDL daily normals from climate_daily_norms_bdl.csv, incl. month/mtd/annual HDD normals (2026-09-23)
sensor.efficiency_deviation_index
sensor.expected_cdd_today
sensor.expected_hdd_today
sensor.expected_runtime_today
sensor.expected_temperature_today
sensor.hdd_deviation_today
```

## DAILY COST

```
sensor.hvac_daily_electric_cost_estimate
sensor.hvac_daily_gas_cost_estimate
sensor.hvac_daily_total_cost_estimate
```

## DEHUMIDIFIER

```
binary_sensor.dehumidifier_should_run
counter.dehumidifier_cycles_today                [pipeline: capture_daily_dehumidifier_watts]
input_datetime.dehumidifier_cycle_start_time
input_datetime.dehumidifier_last_cycle_end_time
input_number.dehumidifier_cycle_start_dp
input_number.dehumidifier_last_cycle_minutes
input_number.dehumidifier_last_hold_hours
input_number.dehumidifier_last_pull_down_rate
input_number.dehumidifier_rh_off_threshold       default 46%
input_number.dehumidifier_rh_on_threshold        default 49%
input_select.dehumidifier_last_stop_reason       conditions_cleared|max_runtime
sensor.basement_dew_point
sensor.dehumidifier_avg_cycle_minutes
sensor.dehumidifier_current
sensor.dehumidifier_dew_point_margin
sensor.dehumidifier_duty_cycle_24h
sensor.dehumidifier_energy_daily                 utility_meter on sensor.dehumidifier_energy, daily cycle
sensor.dehumidifier_energy_monthly               utility_meter on sensor.dehumidifier_energy, monthly cycle
sensor.dehumidifier_hold_time                    only valid for conditions_cleared stops
sensor.dehumidifier_pull_down_rate
sensor.dehumidifier_runtime_today
sensor.dehumidifier_runtime_week
sensor.shelly_temperature_humidity_humidity
sensor.shelly_temperature_humidity_temperature
switch.dehumidifier
```

## DHW ARCHIVES

```
input_number.dhw_bill_thm  entry field (Therms → auto CCF)
```

## EFFICIENCY MONITORING

```
binary_sensor.hvac_runtime_per_hdd_high_alert  >mean+2σ
binary_sensor.hvac_runtime_per_hdd_low_alert   <mean-2σ
sensor.hvac_1f_runtime_per_hdd_today
sensor.hvac_2f_runtime_per_hdd_today
sensor.hvac_runtime_per_hdd_7_day              [_2 FRAGILE] primary operational metric
sensor.hvac_total_runtime_per_hdd_today
```

## ENERGY METRICS

```
sensor.dhw_gas_12m
sensor.gas_dhw_usage_month
sensor.gas_heating_usage_month
sensor.hvac_building_load_ua_12m       Rolling 12M UA on BDL HDD65 (ACIS trailing_12); unavailable unless 12 months present (2026-09-23)
sensor.hvac_building_load_ua_estimate
sensor.hvac_heating_efficiency_12m     CCF/1k HDD, rolling 12M, BDL HDD65 (ACIS trailing_12); unavailable unless 12 months present. _bdl twin is an alias (2026-09-23)
sensor.hvac_heating_efficiency_mtd
sensor.site_eui_estimate
```

## FILTER

```
binary_sensor.hvac_filter_blower_running  sem_furnace_power > 100 W, blower at ANY speed incl. fan-only (2026-12-06); unavailable with the SEM; also counts about 24 s of ignition (141-192 W) per heat cycle (R13, 2026-12-06)
binary_sensor.hvac_filter_change_alert    on from sensor.hvac_filter_change_by onward, one year after the last change (Bill, 2026-12-31); was >= 1000 hrs
input_datetime.hvac_filter_last_changed
input_number.hvac_filter_runtime_hours    23:58 adds max(blower any-speed today, heat union + AC today); was 1F+2F summed + AC until 2026-12-06
sensor.hvac_filter_blower_runtime_today   history_stats of hvac_filter_blower_running since midnight; read at 23:58 by accumulate_filter_runtime
sensor.hvac_filter_change_by              last changed + 365 days; the one place the interval is set
sensor.hvac_filter_days_remaining         days until hvac_filter_change_by, stops at 0
sensor.hvac_filter_days_used              days since input_datetime.hvac_filter_last_changed
sensor.hvac_filter_hours_remaining        SUPERSEDED 2026-12-31 (filter is changed by date); delete when no live card reads it
```

## FLOOR-PLAN POWER VIEW (packages/floorplan_power.yaml)

```
binary_sensor.floorplan_basement_lights     basement TH node display_on, delay_off 10 s; witness for unmetered panel 19 (Bill); daylight can trip it (2026-12-14)
binary_sensor.floorplan_fireplace_burning   INFERRED from gas steps no electric load explains (>=3 in a run); ~15-20 min lag on and off; unavailable if gas meter or SEM stale (2026-12-14)
binary_sensor.floorplan_furnace_firing      furnace_blower_running on AND ac_compressor_running off (fan-only 126-134 W stays under 300 W); unavailable if SEM stale (2026-12-14)
binary_sensor.floorplan_navien_firing       Kasa HWH plug > 20 W (navien_xcheck --fire-w; change both); unavailable if the plug is (2026-12-14)
binary_sensor.floorplan_oven_on             SEM Counter 1 (Island/Range/Hood) > 300 W (navien_xcheck --oven-w); cooktop NOT seen; >300 W on island outlets reads as oven (2026-12-14)
sensor.floorplan_ac_level                   idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_ac_power                   zone W = SEM AC; drawn as a tile, not a room; unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_ac_power_10s               10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_basement_level             idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_basement_power             zone W = SEM furnace + Kasa HWH + Kasa dehumidifier; lights witness lifts idle to low; unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_basement_power_10s         10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_bedroom_2_level            idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_bedroom_2_power            zone W = SEM laundry & bedroom circuit (shared with laundry); unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_bedroom_2_power_10s        10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_bedroom_4_level            idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_bedroom_4_power            zone W = SEM ch4 Bedroom/office, shared with the office (Bill 2026-12-14; was Kasa TV Room + UPS Outlet plugs); unavailable if ch4 is, or SEM stale (2026-12-14)
sensor.floorplan_bedroom_4_power_10s        10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_dining_room_level          idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_dining_room_power          zone W = SEM dining/kitchen lights (shared with kitchen); unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_dining_room_power_10s      10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_fireplace_gas_run          trigger entity; count of gas-meter steps with furnace/Navien/oven quiet >=300 s, joined within 20 min; attr last_none_step (2026-12-14)
sensor.floorplan_garage_level               idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_garage_power               zone W = SEM garage circuit; unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_garage_power_10s           10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_kitchen_level              idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_kitchen_power              zone W = SEM counters 1+2, microwave, fridge, DW/disposal, dining/kitchen lights; unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_kitchen_power_10s          10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_laundry_level              idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_laundry_power              zone W = SEM washer + dryer + laundry & bedroom circuit; unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_laundry_power_10s          10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_living_room_level          idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_living_room_power          zone W = SEM family room circuit (= model Living room); unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_living_room_power_10s      10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_office_level               idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_office_power               zone W = SEM bedroom/office circuit (model Bedroom 3); unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_office_power_10s           10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
sensor.floorplan_primary_bedroom_level      idle/low/medium/high = W over the zone's idle floor, bands 150/600 W; unavailable = view draws NO DATA (2026-12-14)
sensor.floorplan_primary_bedroom_power      zone W = SEM master suite (bedroom + WICs + primary bath and WC, same circuit - Bill 2026-12-14); unavailable if any member is, or SEM stale (sem zones) (2026-12-14)
sensor.floorplan_primary_bedroom_power_10s  10 s time-weighted average (statistics average_linear, keep_last_sample) of the zone's _power; the zone _level and the view's watt label read it; unavailable when _power is (2026-12-14)
```

## FURNACE CYCLE TRACKING

```
binary_sensor.furnace_no_heat                   ALARM - furnace_start_failed, or heat called and no gas-meter step for 8 min; pushes to the phone hourly (2026-12-25)
binary_sensor.furnace_start_failed              heat called and furnace under 400 W (blower not started) for 4 min 30 s (three failed ignition tries); needs fresh SEM power (2026-12-25)
binary_sensor.hvac_furnace_running
binary_sensor.hvac_furnace_short_cycling_alert  suppressed during recovery
input_datetime.furnace_no_heat_last_push        last REAL no-heat push; limits repeats to one an hour, a test never sets it (2026-12-25)
input_number.furnace_runtime_last_month         last month's furnace_runtime_month_acc, copied by reset_monthly_hdd before it zeroes; 0 with 0 MTD lets archive_monthly_gas_heat_cost archive $0 heating
sensor.hvac_chaining_index
sensor.hvac_chaining_index_month
sensor.hvac_chaining_index_week
sensor.hvac_furnace_cycle_data_count
sensor.hvac_furnace_cycle_lower_bound
sensor.hvac_furnace_cycle_mean_7d
sensor.hvac_furnace_cycle_sigma_7d
sensor.hvac_furnace_cycle_upper_bound
sensor.hvac_furnace_cycles_month_2              [_2 FRAGILE]
sensor.hvac_furnace_cycles_per_day_month
sensor.hvac_furnace_cycles_per_day_week
sensor.hvac_furnace_cycles_today
sensor.hvac_furnace_cycles_week
sensor.hvac_furnace_min_per_cycle
sensor.hvac_furnace_min_per_cycle_month
sensor.hvac_furnace_min_per_cycle_week
sensor.hvac_furnace_runtime_month_2             [_2 FRAGILE]
sensor.hvac_furnace_runtime_today
sensor.hvac_furnace_runtime_week
sensor.hvac_total_cycles_month
sensor.hvac_total_cycles_week
sensor.hvac_zone_overlap_month
sensor.hvac_zone_overlap_percent
sensor.hvac_zone_overlap_today
sensor.hvac_zone_overlap_week
```

## FURNACE MIN/CYCLE

```
input_datetime.furnace_cycle_capture_last_run  every run of the min/cycle capture, skip or success - liveness, not success
```

## GAS BILL ENTRY (packages/gas_dhw.yaml)

```
input_datetime.gas_bill_date  the bill's METER-READ date (service-period end), NOT the statement date; its month keys the gas_archive slot
```

## GUARDS / MODES

```
input_boolean.ha_maintenance_mode  gate for all shell_command calls
```

## HDD/CDD

```
input_number.hdd_cumulative_month_auto  [pipeline: capture_daily_monthly_tracking]
input_number.hdd_cumulative_year_auto   [pipeline: capture_daily_monthly_tracking]
sensor.hdd_rolling_7_day_auto_2         [_2 FRAGILE]
sensor.hvac_cdd65_today                 Trailing 24 h CDD65; KBDL obs, proxy 24 h mean fallback; attribute basis names which (2026-09-23)  [pipeline: capture_daily_cooling_kwh_cdd]
sensor.hvac_hdd65_today                 Trailing 24 h HDD65; KBDL obs, proxy 24 h mean fallback; attribute basis names which (2026-09-23)
sensor.kbdl_degree_days_24h             State ok/insufficient/error. Trailing 24 h HDD65/CDD65 = 65 - (max+min)/2 of KBDL METARs (api.weather.gov); primary basis of hvac_hdd65/cdd65_today (2026-09-23)
```

## KASA PLUGS

```
sensor.basement_router_today_s_consumption
sensor.computer_outlet_today_s_consumption
sensor.dehumidifier_energy
sensor.hwh_current_consumption                            Hot Water Heater (Basement); read every 2 s by sensor.kasa_fast_poll_interval since 2026-09-23, 5 s tplink poll is the fallback
sensor.hwh_today_s_consumption                            Hot Water Heater (Basement)
sensor.living_room_tv_sonos_homatics_today_s_consumption
sensor.tv_room_today_s_consumption                        TV Room plug: powers a Roku Ultra, an Alexa and an old 50-inch Panasonic plasma TV (Bill, 2026-12-09); about 7 W in standby [M, 2026-12-09]
sensor.ups_outlet_current_consumption                     UPS Outlet plug, part of monitoring_load; read every 2 s by sensor.kasa_fast_poll_interval since 2026-09-23, 5 s tplink poll is the fallback
```

## KNOWN ISSUES

```
sensor.furnace_running_watts_daily  was unavailable — fixed 2026-07-20 (threshold + capture stamp)
```

## MMWAVE FAMILY LAMP (packages/mmwave_presence.yaml)

```
binary_sensor.mmw_family_kitchen_lights_in_use  kitchen witness, 2026-10-16; on at each rise of SEM Dining/Kitchen Lights Energy, off 10 min after the last (auto_off). With mmw_family_seen_recently on, holds the family lamps
binary_sensor.mmw_family_seen_recently          kitchen witness cap, 2026-10-16; family radar or Ecobee motion on, and 15 min after (delay_off). Lights left on cannot hold the lamps past it
binary_sensor.mmw_family_tv_on                  TV witness, 2026-10-23; Living Rm TV/Sonos/Homatics plug at or above 50 W, off 60 s after it drops below (delay_off). Holds the family lamps while on, with no seen_recently cap; the morning lux-off still turns them off
```

## MMWAVE HALLWAY LAMP (packages/mmwave_presence.yaml)

```
input_number.mmw_hallway_lux_on         lamp-on line (lx), 2026-10-29; compared with sensor.mmw_hallway_lux_before_presence, not lux now, when presence starts. Seed 18 is the office's provisional value, not measured for the hallway
input_number.mmw_hallway_on_minutes     lamp hold (min), Bill 2026-10-29 "10 minutes"; counted from the radar's last presence, the module's own hold subtracted. 0 = uncommissioned (never lit, never switched off)
sensor.mmw_hallway_lux_before_presence  statistics value_min of sensor.mmw_hallway_lux_sampled over 5 min (max_age, no sample cap); the hallway darkness test, 2026-10-29. Unavailable while the VEML7700 is; fills over its first 5 min after a restart
sensor.mmw_hallway_lux_sampled          the hallway lux re-written every 30 s (state + time_pattern trigger), 2026-10-29. HA's esphome integration drops unchanged states, so without it the 5 min window empties in a dark, still hallway (R13 note at the statistics sensor). Recorder-excluded; the node's own sensor is the record
```

## MMWAVE HALLWAY NODE (esphome/mmwave-hallway-node.yaml)

```
sensor.hallway_mmwave_ambient_light  VEML7700, node 3 (top of the stairs, 2026-10-29). At the presence edge it already includes the stair light, so the lamp decision reads sensor.mmw_hallway_lux_before_presence
```

## MMWAVE OFFICE LAMP (packages/mmwave_presence.yaml)

```
binary_sensor.mmw_office_occupied  P24 bathroom filter, 2026-09-27; the lamp-on trigger. Starts only on a target inside 82 in (70 until 2026-10-16) while radar presence is on, holds while it is on; fails open to raw presence
```

## MMWAVE OFFICE NODE (esphome/mmwave-office-node.yaml)

```
sensor.office_mmwave_ambient_light         VEML7700 on PH1 (office node Rev 0.2; torch PASS 2026-09-25 on bench 0.1.1, same block); packages/mmwave_presence.yaml reads it for the lamp decision (package deployed 2026-09-26)
sensor.office_mmwave_lux_age               s since the last lux reading; readings every 10 s, this sampled every 60 s
sensor.office_mmwave_lux_gain              auto-ranged 0.125/0.25/1/2; covered settles at 2
sensor.office_mmwave_lux_integration_time  auto-ranged 25-800 ms; covered settles at 800
```

## MONTHLY REPORT

```
sensor.efficiency_deviation_month
sensor.expected_runtime_month
sensor.hvac_runtime_per_hdd_month
sensor.outdoor_temp_mean_month
```

## OFFICE PC (packages/office_pc.yaml)

```
button.office_pc_wake            Wake on LAN entry made in the HA UI; pressed on office entry. State = time of the last press
switch.office_computer_speakers  Kasa plug on the PC strip, on/off only; follows the PC, off 2 min after it sleeps
```

## RETERMINAL E1002 PANEL, OFFICE (esphome/reterminal-e1002.yaml)

```
binary_sensor.office_reterminal_e1002_node_status  display only - nothing in HA depends on it (2026-12-25)
button.office_reterminal_e1002_redraw_screen       redraws the page now showing; about 30 s
select.office_reterminal_e1002_page                the page showing; picking one redraws the panel, about 30 s (2026-12-27)
sensor.office_reterminal_e1002_battery_level       the panel's own backup battery; USB powered all the time
sensor.office_reterminal_e1002_humidity            SHT4x inside the case; not compared with a reference
sensor.office_reterminal_e1002_temperature         SHT4x inside the case; not compared with a reference
```

## RUNTIME/HDD STATISTICS

```
sensor.hvac_runtime_per_hdd_7_day_mean      [_2 FRAGILE]
sensor.hvac_runtime_per_hdd_7_day_std_dev   [_2 FRAGILE]
sensor.hvac_runtime_per_hdd_data_count      alerts suppressed if <4
sensor.hvac_runtime_per_hdd_lower_bound_1s
sensor.hvac_runtime_per_hdd_upper_bound_1s
```

## SDR ELECTRIC — SEM CROSS-CHECK (packages/utility_meters.yaml)

```
sensor.utility_electric_power_avg   60 min mean W from the COUNTER; use this for the SEM check
sensor.utility_electric_power_rate  statistics change_second, kWh/s; precision 9 or it reads 0.0
```

## SDR READING GUARD (packages/utility_meters.yaml)

```
automation.sdr_meter_reading_refused_alert  bell id sdr_reading_refused; a reading held or refused for 10 min unbroken (2026-12-27)
binary_sensor.sdr_reading_refused           any of the three guards holding or refusing a reading right now; a single bad packet clears within a reading
script.sdr_guard_reanchor                   accepts one meter's raw reading as it is; only after a real change (new meter, scale edited)
sensor.electric_meter_energy                reading x electric_meter_scale, kWh, past the reading guard; keeps its last good value; refused_count in attributes
sensor.gas_meter_volume                     reading x gas_meter_scale, ft3, past the reading guard; keeps its last good value; refused_count in attributes
```

## SDR WATER METER — R900 (packages/utility_meters.yaml)

```
automation.sdr_water_meter_leak_flag_set     Leak day-bins; OUTAGE BACKSTOP
automation.sdr_water_meter_leak_now          LeakNow >= 1; bell only since 2026-10-04 (level 1 is on ~half the time)
automation.sdr_water_meter_leak_now_cleared  silent; removes both bell entries after 6 h at 0 (2026-10-04)
automation.sdr_water_meter_leak_now_high     LeakNow >= 2; the phone path, at most one push per 24 h
binary_sensor.water_meter_stale              no decode in > sdr_water_stale_minutes
input_datetime.sdr_leak_now_high_last_push   rate-limit stamp for leak NOW high; written only when a push goes
input_number.sdr_leak_now_hold_minutes       default 10 (~5 frames at 112 s)
sensor.electric_meter_ert_type
sensor.electric_meter_tamper_enc
sensor.electric_meter_tamper_phy
sensor.gas_meter_ert_type
sensor.gas_meter_tamper_enc
sensor.gas_meter_tamper_phy                  SCM; watch for a CHANGE, never the value
sensor.water_meter_age                       minutes since last decode
sensor.water_meter_backflow                  BackFlow, 2 bits, past 35 d 0-3
sensor.water_meter_leak                      Leak, 4 bits, day bins / 35 d
sensor.water_meter_leak_now                  LeakNow, 2 bits, past 24 h 0-3
sensor.water_meter_no_use                    NoUse, 6 bits — ENCODING UNCONFIRMED,
sensor.water_meter_reading                   rtlamr2mqtt; carries the whole
sensor.water_meter_volume                    reading x water_meter_scale, gal, past the reading guard; keeps its last good value  [pipeline: capture_daily_water_overnight]
```

## SDR WATER — OVERNIGHT MINIMUM FLOW (packages/utility_meters.yaml)

```
automation.capture_daily_water_overnight_min    00/01/02/03/04/05 :00:45
binary_sensor.water_overnight_capture_stale     problem; no capture in > 2 days  [pipeline: capture_daily_water_overnight]
binary_sensor.water_overnight_leak_suspected    problem; min > threshold
binary_sensor.water_softener_regen_last_night   max > threshold
input_datetime.water_overnight_capture_last_ok  [pipeline: capture_daily_water_overnight]
input_number.water_overnight_leak_threshold     default 0.25 (above today's 0.10)
input_number.water_overnight_min_bins           default 3
input_number.water_regen_threshold_gal          default 15
sensor.water_overnight_bins                     valid bins last night (need 3 of 5)
sensor.water_overnight_max_flow                 busiest bin = the softener regen
sensor.water_overnight_min_flow                 last night's minimum hourly bin  [pipeline: capture_daily_water_overnight]
sensor.water_overnight_min_mean_7d              the TREND - this is the instrument  [pipeline: capture_daily_water_overnight]
```

## SEM METER (packages/sem_meter.yaml)

```
sensor.sem_ac_current
sensor.sem_family_room_power       Family Room circuit; carries the fireplace blower, ~34 W on low [D], on 3 min after ignition and off 12 min after flame-out, plus 6-8 W [D] while lit (2026-10-23, open_questions.yaml); the ~110 W [M] base is other loads, unidentified
sensor.sem_line_voltage
sensor.sem_main_a_current          leg A RMS amps, sense[16][1] x0.01 (2026-12-15); PF = main_a_power / (line_voltage x this) read 0.86-0.87 at ~290 W [M, n=6]; bank charger is on leg A; CTs above the main breaker, so ~0 on the generator
sensor.sem_main_b_current          leg B RMS amps, sense[17][1] x0.01 (2026-12-15); PF = main_b_power / (line_voltage x this) read 0.92-0.95 at ~210 W [M, n=6]; CTs above the main breaker, so ~0 on the generator
sensor.sem_other_power             whole_home minus branch sum
sensor.sem_whole_home_power_10min  matched partner for utility_electric_power_clean
```

## SETBACK RECOVERY (state machine: IDLE→SETBACK_ACTIVE→RECOVERING→IDLE)

```
sensor.recommended_setback_depth
```

## SPC — AC (packages/spc.yaml)

```
binary_sensor.ac_watts_out_of_control
binary_sensor.hvac_ac_running
input_datetime.ac_spc_last_capture     measured captures only  [pipeline: capture_daily_ac_watts]
input_datetime.ac_spc_last_seed        startup seed, never a capture  [pipeline: capture_daily_ac_watts]
input_number.ac_power_threshold        default 300W
sensor.ac_running_watts_24h            statistics; unavailable while AC is off  [pipeline: capture_daily_ac_watts]
sensor.ac_running_watts_daily
sensor.ac_running_watts_latched        last numeric 24h mean; what the capture guard reads  [pipeline: capture_daily_ac_watts]
sensor.ac_running_watts_lower          [pipeline: capture_daily_ac_watts]
sensor.ac_running_watts_mean_7d        [pipeline: capture_daily_ac_watts]
sensor.ac_running_watts_sigma_7d       [pipeline: capture_daily_ac_watts]
sensor.ac_running_watts_upper          [pipeline: capture_daily_ac_watts]
sensor.ac_runtime_today                [pipeline: capture_daily_ac_watts]
```

## SPC — CAPTURE WATCHDOG (packages/spc.yaml)

```
automation.notify_spc_capture_stale              persistent_notification, 2h debounce
binary_sensor.ac_spc_capture_stale               season-aware via runtime_today  [pipeline: capture_daily_ac_watts]
binary_sensor.cooling_kwh_cdd_spc_capture_stale  gated on sensor.hvac_cdd65_today and sensor.sem_ac_daily (2026-11-07)  [pipeline: capture_daily_cooling_kwh_cdd]
binary_sensor.dehumidifier_spc_capture_stale     gated on counter.dehumidifier_cycles_today  [pipeline: capture_daily_dehumidifier_watts]
binary_sensor.fridge_spc_capture_stale           on = ran today, no capture in >2 days  [pipeline: capture_daily_fridge_watts]
binary_sensor.furnace_spc_capture_stale          season-aware via runtime_today  [pipeline: capture_daily_furnace_watts]
binary_sensor.hwh_recirc_spc_capture_stale       [pipeline: capture_daily_hwh_recirc_watts]
binary_sensor.spc_capture_stale_any              roll-up; attr stale_populations
```

## SPC — COOLING EFFICIENCY (packages/spc.yaml)

```
binary_sensor.cooling_kwh_cdd_out_of_control
input_datetime.cooling_kwh_cdd_spc_last_capture  [pipeline: capture_daily_cooling_kwh_cdd]
sensor.cooling_kwh_cdd_daily
sensor.cooling_kwh_cdd_lower                     [pipeline: capture_daily_cooling_kwh_cdd]
sensor.cooling_kwh_cdd_mean_7d                   [pipeline: capture_daily_cooling_kwh_cdd]
sensor.cooling_kwh_cdd_sigma_7d                  [pipeline: capture_daily_cooling_kwh_cdd]
sensor.cooling_kwh_cdd_upper                     [pipeline: capture_daily_cooling_kwh_cdd]
```

## SPC — DEHUMIDIFIER (packages/spc.yaml)

```
binary_sensor.dehumidifier_watts_out_of_control
input_datetime.dehumidifier_spc_last_capture     measured captures only  [pipeline: capture_daily_dehumidifier_watts]
input_datetime.dehumidifier_spc_last_excused     idle or one-cycle in-band night, or reset; stale grace counts from it, never a capture
input_datetime.dehumidifier_spc_last_seed        startup seed, never a capture  [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_power_when_on                raw watts, gated on > power_threshold
sensor.dehumidifier_power_when_on_steady         raw watts, gated to minutes 10-14 of a run
sensor.dehumidifier_power_when_on_steady_68f     steady watts normalised to a 68 degF inlet (quadratic, P3); unavailable outside the fit
sensor.dehumidifier_run_elapsed                  minutes into current run; 0 when compressor off
sensor.dehumidifier_running_watts_24h            statistics, full-run (diagnostic only)
sensor.dehumidifier_running_watts_68f_24h        statistics, 24 h mean of the 68F steady sensor (in-fit samples only); feeds the 68F latch  [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_running_watts_68f_latched    last numeric 68F 24 h mean; capture guard, OOC sensor and slots use this  [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_running_watts_daily
sensor.dehumidifier_running_watts_latched        last numeric RAW steady-window mean; since 2026-10-23 (P3) only the excused-skip watts check reads it
sensor.dehumidifier_running_watts_lower          [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_running_watts_mean_7d        [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_running_watts_sigma_7d       [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_running_watts_steady_24h     statistics on the steady gate (raw); feeds the raw latch and startup_deficit
sensor.dehumidifier_running_watts_upper          [pipeline: capture_daily_dehumidifier_watts]
sensor.dehumidifier_startup_deficit              steady_24h minus 24h; control-mode signature, not a fault
sensor.dehumidifier_steady_inlet_temperature     SHT45 minus the window offset, steady window only; the re-fit series
sensor.dehumidifier_steady_outside_fit           1 if the steady sample's inlet is outside the fit, 0 inside, unknown between windows
sensor.dehumidifier_steady_outside_fit_24h       statistics, 24 h max of the outside-fit flag; capture needs 0, 1 is an excused skip
sensor.dehumidifier_steady_sample_count_24h      samples behind the steady mean
```

## SPC — FRIDGE (packages/spc.yaml)

```
binary_sensor.fridge_compressor_running
binary_sensor.fridge_watts_out_of_control
input_datetime.fridge_spc_last_capture     measured captures only  [pipeline: capture_daily_fridge_watts]
input_datetime.fridge_spc_last_seed        startup seed, never a capture  [pipeline: capture_daily_fridge_watts]
input_number.fridge_power_threshold        default 50W
sensor.fridge_running_watts_24h            statistics; unavailable while fridge is off  [pipeline: capture_daily_fridge_watts]
sensor.fridge_running_watts_daily
sensor.fridge_running_watts_latched        last numeric 24h mean; what the capture guard reads  [pipeline: capture_daily_fridge_watts]
sensor.fridge_running_watts_lower          [pipeline: capture_daily_fridge_watts]
sensor.fridge_running_watts_mean_7d        [pipeline: capture_daily_fridge_watts]
sensor.fridge_running_watts_sigma_7d       [pipeline: capture_daily_fridge_watts]
sensor.fridge_running_watts_upper          [pipeline: capture_daily_fridge_watts]
sensor.fridge_runtime_today                [pipeline: capture_daily_fridge_watts]
```

## SPC — FURNACE (packages/spc.yaml)

```
binary_sensor.furnace_watts_out_of_control
input_datetime.furnace_spc_last_capture     measured captures only  [pipeline: capture_daily_furnace_watts]
input_datetime.furnace_spc_last_excused     idle night (blower never ran) or seasonal reset; stale grace counts from it, never a capture
input_datetime.furnace_spc_last_seed        startup seed, never a capture  [pipeline: capture_daily_furnace_watts]
input_number.furnace_power_threshold        default 300W
script.spc_reset_furnace                    Seasonal reset, run each fall and spring - zeroes the 7 running-watts slots, capture 1970, excused today
sensor.furnace_running_watts_24h            statistics; unavailable while blower is off  [pipeline: capture_daily_furnace_watts]
sensor.furnace_running_watts_latched        last numeric 24h mean; what the capture guard reads  [pipeline: capture_daily_furnace_watts]
sensor.furnace_running_watts_lower          [pipeline: capture_daily_furnace_watts]
sensor.furnace_running_watts_mean_7d        [pipeline: capture_daily_furnace_watts]
sensor.furnace_running_watts_sigma_7d       [pipeline: capture_daily_furnace_watts]
sensor.furnace_running_watts_upper          [pipeline: capture_daily_furnace_watts]
sensor.furnace_runtime_today                [pipeline: capture_daily_furnace_watts]
```

## SPC — HWH RECIRC (packages/spc.yaml)

```
binary_sensor.hwh_recirc_pump_running
binary_sensor.hwh_recirc_watts_out_of_control
input_datetime.hwh_recirc_spc_last_capture     measured captures only  [pipeline: capture_daily_hwh_recirc_watts]
input_datetime.hwh_recirc_spc_last_seed        startup seed, never a capture  [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_power_threshold        default 70W
sensor.hwh_recirc_running_watts_24h            statistics; unavailable while pump is off  [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_running_watts_daily
sensor.hwh_recirc_running_watts_latched        last numeric 24h mean; what the capture guard reads  [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_running_watts_lower          [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_running_watts_mean_7d        [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_running_watts_sigma_7d       [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_running_watts_upper          [pipeline: capture_daily_hwh_recirc_watts]
sensor.hwh_recirc_runtime_today                [pipeline: capture_daily_hwh_recirc_watts]
```

## SYSTEM

```
automation.nightly_rolling_buffer_backup  00:20, guarded
```

## THERMOSTATS (Ecobee — replaced Honeywell T6 Pro June 2026)

```
climate.main_floor                     1F Ecobee
climate.upstairs                       2F Ecobee
sensor.main_floor_current_temperature  1F current temp (watchdog monitored)
sensor.upstairs_current_temperature    2F current temp (watchdog monitored)
```

## TOP-OFF CHARGER (esphome/top-off-charger.yaml; design in DIY-LiFePO4-UPS)

```
binary_sensor.top_off_charger_charge_switch                         commanded state of U4, read-only; GPIO4 reaches ON by the pad 1 to pad 8 rework (design §7.2)
binary_sensor.top_off_charger_start_permitted                       FW-3 start check, as the firmware evaluates it
button.top_off_charger_acknowledge                                  clears a latched DONE or FAULT; the charger stays latched until pressed
button.top_off_charger_start                                        requests a session; only the control tick turns the switch on (FW-1)
button.top_off_charger_stop                                         ends a session as stopped: user (proven 2026-10-28, design §11.1)
sensor.basement_top_off_charger_block_current_net                   V0.8: each 10 s CHARGE block mean, net. Charging: the FW-5 block less the Start offset. Switch OFF: the FW-13 block less the last session's offset. NaN with no offset to subtract. In 1.907 uA steps; HA drops a repeated value (no force_update), so a 20-50 s gap in history is a repeat, not a missed block
sensor.basement_top_off_charger_charge_after_settle_net             V0.7: Charge After Settle less the Start idle offset x the time since the settle, net in the firmware; restored at boot (FW-9). Unknown before the settle, with no Start snapshot, and for a V0.6 record
sensor.basement_top_off_charger_charge_current_net                  V0.6: I less the idle offset in force (the Start snapshot while charging, the live EWMA otherwise); unknown until 300 s of idle after boot. V0.7 adds Charge Power Net, Session Charge Net and Charge After Settle Net; Charge Power, Session Charge and the other FW-14 figures stay raw
sensor.basement_top_off_charger_charge_power_net                    V0.7: VBUS x Charge Current Net; unknown whenever that is, so for 300 s after boot
sensor.basement_top_off_charger_last_session_final_window_mean_net  V0.8: session record, restored at boot (FW-9); Tail Window Mean Net at the end. Unknown for a V0.7 record
sensor.basement_top_off_charger_last_session_tail_floor_net         V0.8: session record, restored at boot (FW-9); Tail Floor Net at the end. Unknown for a V0.7 record
sensor.basement_top_off_charger_session_charge_net                  V0.7: Session Charge less the Start idle offset x elapsed, net in the firmware; restored at boot (FW-9). Unknown with no Start snapshot, and for a V0.6 record
sensor.basement_top_off_charger_tail_floor_net                      V0.8: the lowest Tail Window Mean Net after settle (FW-14, report-only); restored at boot (FW-9). Unknown for a V0.7 record
sensor.basement_top_off_charger_tail_window_mean_net                V0.8: the FW-14 window's CHARGE delta less the Start offset, net in the firmware (report-only); restored at boot (FW-9). Unknown for a V0.7 record
sensor.top_off_charger_bms_trip_pre_step_current                    FW-5; NaN unless the last session ended in a BMS trip
sensor.top_off_charger_bms_trip_pre_step_vbus                       FW-5; NaN unless the last session ended in a BMS trip
sensor.top_off_charger_charge_after_settle                          FW-14, this session's charge after the settle, raw; net twin Charge After Settle Net (V0.7)
sensor.top_off_charger_charge_current                               INA228, signed, raw (idle offset about -0.1 mA); 1 Hz copy of the 500 ms tick
sensor.top_off_charger_charge_power                                 signed V x raw I (idle offset included), not the INA228's unsigned POWER register; net twin Charge Power Net (V0.7)
sensor.top_off_charger_charger_state                                the state machine's state (design, States)
sensor.top_off_charger_edge_off_current_after                       FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_off_current_before                      FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_off_vbus_after                          FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_off_vbus_before                         FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_on_current_after                        FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_on_current_before                       FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_on_vbus_after                           FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_edge_on_vbus_before                          FW-12 edge pair, raw; R_edge = dV/dI is computed downstream
sensor.top_off_charger_fault_reason                                 text, e.g. done: time at voltage reached
sensor.top_off_charger_idle_current_offset                          current read with the switch off, raw
sensor.top_off_charger_ina228_die_temperature                       enclosure proxy, report-only (FW-10)
sensor.top_off_charger_last_session_charge                          session record, restored at boot (FW-9); raw, as Session Charge
sensor.top_off_charger_last_session_charge_after_settle             session record, restored at boot (FW-9)
sensor.top_off_charger_last_session_elapsed                         session record, restored at boot (FW-9)
sensor.top_off_charger_last_session_end                             session record, restored at boot (FW-9); how the last session ended
sensor.top_off_charger_last_session_final_window_mean               session record, restored at boot (FW-9); FW-14, raw
sensor.top_off_charger_last_session_idle_offset                     session record, restored at boot (FW-9)
sensor.top_off_charger_last_session_tail_floor                      session record, restored at boot (FW-9); FW-14, raw
sensor.top_off_charger_last_session_time_at_voltage                 session record, restored at boot (FW-9)
sensor.top_off_charger_led_mode                                     FW-11 LED mode, so a test can check the LED against the state
sensor.top_off_charger_reset_reason                                 ESPHome debug reset reason (V0.4)
sensor.top_off_charger_session_charge                               this session's charge, Ah: the INA228 CHARGE register, raw (idle offset included); net twin Session Charge Net (V0.7)
sensor.top_off_charger_session_elapsed                              time since Start
sensor.top_off_charger_session_idle_offset                          idle offset taken for this session
sensor.top_off_charger_tail_floor                                   FW-14 tail floor, raw (subtract the idle offset), report-only
sensor.top_off_charger_tail_window_mean                             FW-14 tail window mean, raw, report-only
sensor.top_off_charger_time_at_voltage                              FW-6; counts whenever VBUS >= V_hold, even at 0 A (design O18)
sensor.top_off_charger_time_remaining_at_voltage                    FW-6, T_hold less time at voltage
sensor.top_off_charger_uptime                                       s since boot, every 60 s; with Reset Reason, tells a reset from a Wi-Fi gap
sensor.top_off_charger_vbus                                         INA228 VBUS = VIN+, after U4 and U5 (pack side), raw
```

## WATCHDOG (packages/watchdog.yaml)

```
automation.bedroom_co2_node_offline               bell id bedroom_co2_node_offline; node status off/unavailable 10 min (2026-12-09)
automation.bedroom_co2_node_sensor_fault          bell id bedroom_co2_node_fault; fault on 30 min unbroken = the node's 3 reboots failed (2026-12-09)
automation.watchdog_basement_router_plug_back_on  turns switch.basement_router on after 1 min off or at an HA start; bell id watchdog_basement_router only if still off after 3 tries (2026-11-25)
automation.watchdog_reset_failed                  failure-only notice; still stale 10 min after onset
binary_sensor.watchdog_battery_bank_stale         Battery Bank monitor stale detection
binary_sensor.watchdog_ecobee_stale               Ecobee temperature unavailable or unknown (either sensor); no age test since 2026-10-04
binary_sensor.watchdog_main_floor_frozen          HomeKit temperature frozen while available - |sensor - climate.main_floor current_temperature| > 1.0 F for 15 min; reloads the main floor thermostat only; since 2026-10-23
binary_sensor.watchdog_sem_stale                  SEM Meter stale detection
binary_sensor.watchdog_ups_stale                  UPS monitor stale detection
binary_sensor.watchdog_upstairs_frozen            HomeKit temperature frozen while available - |sensor - climate.upstairs current_temperature| > 1.0 F for 15 min; reloads the upstairs thermostat only; since 2026-10-23
input_boolean.watchdog_auto_reload_battery_bank   Enable auto-reload
input_boolean.watchdog_auto_reload_ecobee
input_boolean.watchdog_auto_reload_sem
input_boolean.watchdog_auto_reload_ups
input_number.watchdog_reload_backoff              Reload backoff period (minutes)
input_number.watchdog_threshold_battery_bank      Stale threshold (minutes)
input_number.watchdog_threshold_ecobee            UNUSED since 2026-10-04 (age test removed); kept declared so its registry row is not orphaned
input_number.watchdog_threshold_sem
input_number.watchdog_threshold_ups
script.spc_force_seed_all                         Force seed all SPC day slots from 24h stats
script.watchdog_reload_all_stale                  Manual reload all stale integrations
sensor.watchdog_stale_sensor_count                Count of stale systems; Ecobee also counts while either thermostat reads frozen (since 2026-10-23)
```

## WATCHDOG — INFLUXDB (packages/influx_watchdog.yaml)

```
automation.watchdog_influxdb_writes_stale     bell notice (no push), id watchdog_influxdb; binary on 15 min, or still on 15 min after an HA start
binary_sensor.watchdog_influxdb_writes_stale  on unless the points count is a positive number; no availability guard, by design
sensor.influxdb_points_last_15_min            rest, 5 min; numeric points Influx holds from the last 15 min; text = Influx error body, unavailable = no answer
```

## WATER COST (packages/water_cost.yaml)

```
input_datetime.water_meter_read_date    CWC bill's meter-read date (service-period end), Bill enters; no initial value
input_number.water_basic_daily_usd      CWC basic service charge $/day, initial from invoice 11-11-2026; tariff change edits YAML AND live helper
input_number.water_last_read_kgal       CWC billed register at the last read, thousands of gal (truncated); no initial value
input_number.water_volume_usd_per_kgal  CWC volume charge $/1000 gal, initial from invoice 11-11-2026
input_number.water_wica_pct             CWC WICA rider %, on basic+volume
input_number.water_wqta_pct             CWC WQTA rider %, on basic+volume
input_number.water_wra_pct              CWC WRA rider %, on basic+volume
sensor.water_cost_this_month            $ month-to-date, sensor.water_monthly x tariff + basic x day, riders; attr projected_month_usd
sensor.water_cost_today                 $ today, sensor.water_daily x tariff + basic, riders; excludes sewer
sensor.water_next_bill_estimate         $ next CWC bill, truncated kgal since last read; unavailable if no read, read > 45 d old, or SDR deaf
```

## WATER SOFTENER (packages/water_softener.yaml)

```
automation.water_filter_changed           restarts the filter count at the current register; only reset
binary_sensor.softener_add_salt           the reminder; unavailable until the salt level is set (R8)
binary_sensor.softener_regen_overdue      no regen seen past softener_regen_overdue_gal; a missed detection or a softener that stopped
binary_sensor.water_filter_change_due     gallons at the limit; unavailable until the count is started
input_button.softener_added_1_bag         press after adding a bag; softener_salt_added adds to what is left
input_button.softener_added_2_bags        press after adding two bags
input_button.water_filter_changed         press with the new cartridge in; the card asks first
input_datetime.softener_last_regen        morning softener_regen_count counted the regen; seeded by hand once
input_datetime.water_filter_last_change   written by water_filter_changed; seeded by hand once
input_number.softener_cycles_per_bag      default 3 (Bill, 2026-11-01)
input_number.softener_gal_at_last_regen   working state: meter gallons after the last regen; -1 = not set
input_number.softener_last_cycle_days     working state: the last whole cycle, days
input_number.softener_last_cycle_gal      working state: the last whole cycle on the main meter, not the softener's own count
input_number.softener_regen_overdue_gal   default 3300; re-check against the next few cycles
input_number.softener_salt_cycles_left    working state: type here to correct the count; -1 = not set
input_number.softener_salt_remind_cycles  default 1
input_number.water_filter_gal_at_change   register at the last change; -1 = never set
input_number.water_filter_limit_gal       4-month habit in gallons, not a rating; see package header
sensor.softener_add_salt_by               next regen plus every regen of salt left
sensor.softener_gallons_since_regen       main meter, since the last regen ended
sensor.softener_next_regen                straight-line on the last whole cycle; reads today once past it
sensor.water_filter_change_by             straight-line on this cartridge's own rate; needs a day on it
sensor.water_filter_gallons               gallons on this cartridge, regen water included
```

## WEATHER

```
sensor.hvac_outdoor_temp_hartford_proxy            combined source (Live>Pirate>NWS>Open-Meteo)
sensor.outdoor_temp_live                           Open-Meteo 10-min — authoritative CDD65 source
sensor.pirate_weather_cdd_forecast_today
sensor.pirate_weather_cloud_cover
sensor.pirate_weather_condition
sensor.pirate_weather_data_age
sensor.pirate_weather_dew_point
sensor.pirate_weather_feels_like
sensor.pirate_weather_hdd_forecast_7_day
sensor.pirate_weather_hdd_forecast_today
sensor.pirate_weather_hdd_forecast_tomorrow
sensor.pirate_weather_humidity
sensor.pirate_weather_ozone
sensor.pirate_weather_pressure
sensor.pirate_weather_temperature
sensor.pirate_weather_today_condition
sensor.pirate_weather_today_high
sensor.pirate_weather_today_low
sensor.pirate_weather_today_precip_probability
sensor.pirate_weather_tomorrow_condition
sensor.pirate_weather_tomorrow_high
sensor.pirate_weather_tomorrow_low
sensor.pirate_weather_tomorrow_precip_probability
sensor.pirate_weather_uv_index
sensor.pirate_weather_visibility
sensor.pirate_weather_wind_bearing
sensor.pirate_weather_wind_direction
sensor.pirate_weather_wind_speed
```

## YEARLY RESET STAMPS (P32)

```
input_datetime.ac_cost_yearly_reset_last_ok            written FIRST by reset_yearly_ac_cost; it rolls any day while this year < now().year
input_datetime.dehumidifier_cost_yearly_reset_last_ok  written FIRST by reset_yearly_dehumidifier_cost; it rolls any day while this year < now().year
input_datetime.hdd_yearly_reset_last_ok                written FIRST by reset_yearly_hdd; it rolls any day while this year < now().year
```

## UNDOCUMENTED — in pipelines.yaml, no note in entity_notes.yaml

```
binary_sensor.ac_cost_capture_stale                  [pipeline: capture_daily_ac_cost]
binary_sensor.ac_min_cycle_capture_stale             [pipeline: capture_daily_ac_min_per_cycle]
binary_sensor.cdd_capture_stale                      [pipeline: capture_daily_cdd]
binary_sensor.dehumidifier_cost_capture_stale        [pipeline: capture_daily_dehumidifier_cost]
binary_sensor.dehumidifier_duty_kwh_capture_stale    [pipeline: capture_daily_dehumidifier_duty_kwh]
binary_sensor.furnace_cycle_capture_stale            [pipeline: capture_daily_furnace_min_per_cycle]
binary_sensor.gas_heat_cost_archive_stale            [pipeline: archive_monthly_gas_heat_cost]
binary_sensor.hdd_capture_stale                      [pipeline: capture_daily_hdd]
binary_sensor.monthly_report_stale                   [pipeline: capture_daily_monthly_tracking]
binary_sensor.runtime_per_cdd_capture_stale          [pipeline: capture_daily_runtime_per_cdd]
binary_sensor.runtime_per_hdd_capture_stale          [pipeline: capture_daily_runtime_per_hdd]
input_datetime.ac_cost_capture_last_ok               [pipeline: capture_daily_ac_cost]
input_datetime.ac_min_per_cycle_capture_last_ok      [pipeline: capture_daily_ac_min_per_cycle]
input_datetime.cdd_capture_last_ok                   [pipeline: capture_daily_cdd]
input_datetime.dehumidifier_cost_capture_last_ok     [pipeline: capture_daily_dehumidifier_cost]
input_datetime.dehumidifier_duty_kwh_capture_last_ok [pipeline: capture_daily_dehumidifier_duty_kwh]
input_datetime.furnace_cycle_capture_last_ok         [pipeline: capture_daily_furnace_min_per_cycle]
input_datetime.gas_heat_cost_archive_last_ok         [pipeline: archive_monthly_gas_heat_cost]
input_datetime.hdd_capture_last_ok                   [pipeline: capture_daily_hdd]
input_datetime.monthly_tracking_capture_last_ok      [pipeline: capture_daily_monthly_tracking]
input_datetime.runtime_per_cdd_capture_last_ok       [pipeline: capture_daily_runtime_per_cdd]
input_datetime.runtime_per_hdd_capture_last_ok       [pipeline: capture_daily_runtime_per_hdd]
input_number.ac_cost_year_acc                        [pipeline: capture_daily_ac_cost]
input_number.ac_cycles_month_acc                     [pipeline: capture_daily_monthly_tracking]
input_number.ac_cycles_year_acc                      [pipeline: capture_daily_monthly_tracking]
input_number.ac_min_per_cycle_day_1                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_2                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_3                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_4                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_5                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_6                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_min_per_cycle_day_7                  [pipeline: capture_daily_ac_min_per_cycle]
input_number.ac_running_watts_day_1                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_2                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_3                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_4                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_5                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_6                  [pipeline: capture_daily_ac_watts]
input_number.ac_running_watts_day_7                  [pipeline: capture_daily_ac_watts]
input_number.ac_runtime_month_acc                    [pipeline: capture_daily_monthly_tracking]
input_number.ac_runtime_year_acc                     [pipeline: capture_daily_monthly_tracking]
input_number.cdd_cumulative_month_auto               [pipeline: capture_daily_monthly_tracking]
input_number.cdd_cumulative_year_auto                [pipeline: capture_daily_monthly_tracking]
input_number.cdd_day_1                               [pipeline: capture_daily_cdd]
input_number.cdd_day_2                               [pipeline: capture_daily_cdd]
input_number.cdd_day_3                               [pipeline: capture_daily_cdd]
input_number.cdd_day_4                               [pipeline: capture_daily_cdd]
input_number.cdd_day_5                               [pipeline: capture_daily_cdd]
input_number.cdd_day_6                               [pipeline: capture_daily_cdd]
input_number.cdd_day_7                               [pipeline: capture_daily_cdd]
input_number.cooling_kwh_cdd_day_1                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_2                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_3                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_4                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_5                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_6                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.cooling_kwh_cdd_day_7                   [pipeline: capture_daily_cooling_kwh_cdd]
input_number.dehumidifier_cost_year_acc              [pipeline: capture_daily_dehumidifier_cost]
input_number.dehumidifier_duty_day_1                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_2                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_3                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_4                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_5                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_6                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_duty_day_7                 [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_1                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_2                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_3                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_4                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_5                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_6                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_kwh_day_7                  [pipeline: capture_daily_dehumidifier_duty_kwh]
input_number.dehumidifier_running_watts_day_1        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_2        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_3        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_4        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_5        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_6        [pipeline: capture_daily_dehumidifier_watts]
input_number.dehumidifier_running_watts_day_7        [pipeline: capture_daily_dehumidifier_watts]
input_number.expected_runtime_sum_month              [pipeline: capture_daily_monthly_tracking]
input_number.fridge_running_watts_day_1              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_2              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_3              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_4              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_5              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_6              [pipeline: capture_daily_fridge_watts]
input_number.fridge_running_watts_day_7              [pipeline: capture_daily_fridge_watts]
input_number.furnace_cycles_month_acc                [pipeline: capture_daily_monthly_tracking]
input_number.furnace_min_per_cycle_day_1             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_2             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_3             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_4             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_5             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_6             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_min_per_cycle_day_7             [pipeline: capture_daily_furnace_min_per_cycle]
input_number.furnace_running_watts_day_1             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_2             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_3             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_4             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_5             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_6             [pipeline: capture_daily_furnace_watts]
input_number.furnace_running_watts_day_7             [pipeline: capture_daily_furnace_watts]
input_number.furnace_runtime_month_acc               [pipeline: capture_daily_monthly_tracking]
input_number.hdd_day_1                               [pipeline: capture_daily_hdd]
input_number.hdd_day_2                               [pipeline: capture_daily_hdd]
input_number.hdd_day_3                               [pipeline: capture_daily_hdd]
input_number.hdd_day_4                               [pipeline: capture_daily_hdd]
input_number.hdd_day_5                               [pipeline: capture_daily_hdd]
input_number.hdd_day_6                               [pipeline: capture_daily_hdd]
input_number.hdd_day_7                               [pipeline: capture_daily_hdd]
input_number.hwh_recirc_running_watts_day_1          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_2          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_3          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_4          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_5          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_6          [pipeline: capture_daily_hwh_recirc_watts]
input_number.hwh_recirc_running_watts_day_7          [pipeline: capture_daily_hwh_recirc_watts]
input_number.outdoor_temp_days_month                 [pipeline: capture_daily_monthly_tracking]
input_number.outdoor_temp_sum_month                  [pipeline: capture_daily_monthly_tracking]
input_number.runtime_per_cdd_day_1                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_2                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_3                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_4                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_5                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_6                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_cdd_day_7                   [pipeline: capture_daily_runtime_per_cdd]
input_number.runtime_per_hdd_day_1                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_2                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_3                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_4                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_5                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_6                   [pipeline: capture_daily_runtime_per_hdd]
input_number.runtime_per_hdd_day_7                   [pipeline: capture_daily_runtime_per_hdd]
input_number.water_night_bins                        [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_1               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_2               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_3               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_4               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_5               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_6               [pipeline: capture_daily_water_overnight]
input_number.water_overnight_min_day_7               [pipeline: capture_daily_water_overnight]
input_number.zone_1f_cool_cycles_month_acc           [pipeline: capture_daily_monthly_tracking]
input_number.zone_1f_cool_runtime_month_acc          [pipeline: capture_daily_monthly_tracking]
input_number.zone_1f_cycles_month_acc                [pipeline: capture_daily_monthly_tracking]
input_number.zone_1f_runtime_month_acc               [pipeline: capture_daily_monthly_tracking]
input_number.zone_2f_cool_cycles_month_acc           [pipeline: capture_daily_monthly_tracking]
input_number.zone_2f_cool_runtime_month_acc          [pipeline: capture_daily_monthly_tracking]
input_number.zone_2f_cycles_month_acc                [pipeline: capture_daily_monthly_tracking]
input_number.zone_2f_runtime_month_acc               [pipeline: capture_daily_monthly_tracking]
sensor.sem_ac_daily                                  [pipeline: capture_daily_cooling_kwh_cdd]
```
