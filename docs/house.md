# house and active projects

_Moved verbatim from CLAUDE.md (Home + Active Projects) on 2026-10-25; the pointer left there names this file. That pointer ("Home and active
projects") was removed on 2026-11-29, CLAUDE.md tier C; its REFERENCE DOCS row names this file._

## Home
- 2021 colonial, 2,440 sq ft, Zone 5A
- Annual electricity: 6,730 kWh (baseline 200W, efficient)
- Gas: 787 CCF/year (72.9% heating, 27.1% DHW [D: 212.9 CCF Navien]; was 71.9/28.1% [D]
  until 2026-10-15, which read the Navien therms as CCF)
- Navien NPE-240A2 NG DHW (Bill, 2026-10-21; warranty registration, installed 2021-11-17;
  was "NPE-240S2" here until then), gas range, 120V washer
- Heat & Glo SL-7X-IFT-TG 36" direct-vent NG fireplace, great room, automatic blower (Bill,
  2026-10-23; order S3004842 of 2021-04-19, rating plate not read). Burns: `open_questions.yaml`
- Dehumidifier and computer on Kasa plugs
- 16-CT SEM (Fusion Energy/Sense) whole-home monitor installed June 2026
- Whole-house surge protector: ABB THQLSURGE7, Type 1 SPD, plug-in in the electrical panel, installed
  2026-12-09 (Bill; label "Date Installed" hand-written 12/09). UL 1449 5th Edition, 120/240 VAC
  50/60 Hz; In 20 kA, Imax 75 kA, SCCR 22 kA; MCOV 150 V L-N / 300 V L-L; VPR 600 V L-N / 1000 V L-L
  at 6 kV, 3 kA [S: rating label on the device, model THQLSURGE7]. Status is its front LED only: green
  = protected, no light = replace unit [S: device front label]; green at install [M: Bill's photo,
  2026-12-09]. No HA entity reads it, so a spent unit shows only as a dark LED at the panel.
- Ecobee thermostats (replaced Honeywell T6 Pro, June 2026)
  - HA paired both Ecobees on 2026-05-23 at 19:17-19:20 EDT [M: device registry, homekit_controller
    config entries]; Bill (2026-12-06) takes HA's date. His 2026-10-02 answer was "june 2026".
  - Main-floor Fan Min On Time was 15 min/hr from the initial setup (Bill, 2026-12-06) until
    2026-09-21 08:45, then 0 [M: `number.main_floor_fan_minimum_on_time` 15 -> 0; `sem_furnace_power`
    low-speed band 0.00 h on 09-22/23 with no gaps]. That recirc ran the blower at low speed (110-139 W)
    about 6 h/day on no-call days [M, 07-13..09-21]. Upstairs was 0. The T6 Pro's fan was never on
    Circ or On (Bill, 2026-12-06).
- Air cleaner: GeneralAire MAC 2000 media cabinet (Bill, 2026-12-06), 20x25 media, rated 2000 CFM
  [S: GeneralAire "MAC Air Cleaners" brochure, GFI LIT# MAC, Last Updated 11-23]
  - Filter: GeneralAire RESERVEPro 6FM2025 (GFI #4551), 20x25x5 pleated, MERV 11 (Bill, 2026-12-06).
    Maker's interval "Replace Every 6-12 Months" [S: same brochure, back page, Replacement Filter].
    Clean-media pressure drop 0.11 / 0.14 / 0.17 in. w.c. at 1200 / 1400 / 1600 CFM [S: same
    brochure, MAC 2000 table]; this blower's CFM has not been measured.
  - Last changed 2026-04-03 [M: `input_datetime.hvac_filter_last_changed`]. Runtime is
    counted by `accumulate_filter_runtime` (`packages/hvac_performance.yaml`), blower at any speed
    since 2026-12-06.
  - Counter set 2026-12-06 to 1,105.15 h, blower hours at any speed since 04-03, unweighted, part
    modelled [D: CHANGELOG 2026.12.06]. Since 2026-12-31 the filter is changed once a year, by date
    (Bill); the hours are a record only. The 1,000 h limit is retired.
- Water: Connecticut Water, Baker Hill System (PWSID CT0429011), groundwater wells, chlorinated
  [S: 2025 Annual Water Quality Report pp.3,5,7]. All main-meter water passes through a 10" Big
  Blue filter, Pentek NCP-BB, just ahead of the softener, for chlorine and softener resin
  protection (Bill, 2026-11-01). Count: `packages/water_softener.yaml`
- Water fixtures (Bill, 2026-12-14; no rating plate or model number read): toilets ~1.2 gpf;
  washer is a Samsung front loader (the "120V washer" above). Sewer is billed by the town twice a
  year at a fixed cost per house, not on water use, so it adds nothing to the marginal $/gal in
  `packages/water_cost.yaml`.
- Softener: quoted as "Lantis Pro 10x54 Metered Softener with 16x16 brine tank", to treat iron,
  hardness and manganese, with a separate 4x10 pre carbon filter for chlorine (dealer quote,
  undated, file stamp 2022-04-20; rating plate not read). Lantis is a Blake Water Solutions line
  [S: BWS Lantis City Softener sheet p.1, a different variant]; no BWS page read lists a "Lantis
  Pro". Resin NOT on file, and Bill has no invoice or post-install test (2026-11-01): the quote
  names none and BWS offers "choices of premium grade resins"
  [S: same p.1], with no crosslink figure, so any resin-life figure is [I] for this unit (R16). The
  utility report's data tables give no iron, manganese or hardness [S: 2025 report pp.7-9]. The
  company said the chlorine filter would take resin life from 10-12 years to 25 (Bill, 2026-11-01;
  verbal, no document, so [I]; falsified by this resin failing near 12 years with the filter in).

## Active Projects (reference only — details in respective repos)
- **HA Energy Stack**: InfluxDB 1.x + Grafana, SEM-Meter MQTT pipeline, SPC monitoring
- **Battery Bank Monitor**: 12V/500Ah LiFePO4 emergency backup, INA228 monitoring.
  Five 100 Ah packs, numbered in the 2026-11-13 clamp-photo order: 1, 3 and 5
  LiTime, 2 and 4 Cyclenbatt, each on a 6" 2 AWG lead to the busbar; the
  inverter's ~18" 2 AWG cables land at opposite ends of the busbar (Bill,
  2026-11-22). Models and purchase dates not recorded.
  CORRECTED (Bill, 2026-12-15; R13): the inverter cables are **2/0 AWG**, not
  2 AWG; the battery-to-busbar leads are 2 AWG, all five 5.9". Each battery has
  a **100 A MRBF**; the inverter cable has a **250 A MEGA/AMG** fuse. Inverter
  AC reaches the house through the generator inlet on its own leg-bridged cord.
- **DIY LiFePO4 UPS**: powers the N100DC host via an 18 V U3V70A boost (fitted
  2026-08-29, EN/FET not installed). V1.20 firmware on ESPHome 2026.9.0
  (2026-09-16). 53.3 Wh; ~128 min [D] at 2.089 A / 26.80 W [M, 2026-08-29].
  Monitor board: UPS-Monitor Rev 3 since 2026-11-04, same XIAO ESP32-C3 and
  INA260 (Bill); INA260 ALERT reaches GPIO3 there (P26).
  XB7 (Xfinity gateway): NOT on the UPS; a dedicated XB7 UPS is being built, and
  a mains cut takes the network down (Bill, 2026-12-09; this line said "normally
  on the UPS bus"). 12 V DC, safe zone +/-10 %,
  so 13.2 V max (Bill, 2026-11-04); the design set calls +/-10 % inferred.
  UPS wiring since the 10-31 to 11-04 swap: DigiKey 16 AWG, solid PSU to ideal
  diode, stranded for the rest, replacing Amazon stranded 16 AWG; the XB7 and
  ASRock PC leads were not replaced (Bill, 2026-11-04).
- **HVAC Performance Baseline**: Longitudinal SPC study since 2021, 102.0 CCF/1k HDD65 efficiency
  (ACIS BDL 2025, rebased 2026-10-10, Navien therms->CCF 2026-10-15; was 100.6, and 90.3 on
  NOAA 6,270 HDD - see `docs/baselines.md`)
- **Dehumidifier Control**: Aprilaire E080; RH band, max-runtime cap, stall detection. Setpoints
  live in the `packages/dehumidifier.yaml` helpers, not here (R10; this line said 49/46 %, 150 min)
  - In service 2026-08-01; filter never cleaned as of 2026-11-07. Sits ~3 ft from the furnace;
    the basement TH node (SHT45) is on the opposite side of the room (Bill, 2026-11-07).
  - The Shelly H&T (`sensor.shelly_temperature_humidity_*`) moves to the E080's air intake on
    2026-11-08 for P3; until then it sat next to the node (Bill, 2026-11-07). From then it is
    not room ambient: the Grafana battery_bank panel and `Lifepo4 Export/lifepo4_export.py`
    read it as ambient.
- **Basement Sensor Node**: XIAO ESP32-C3 + SHT45 + OLED + VEML7700
