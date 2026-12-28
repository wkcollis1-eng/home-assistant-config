# Home Assistant HVAC Monitoring Configuration

> Professional-grade HVAC performance tracking with statistical process control for residential heating systems

![Build Status](https://github.com/wkcollis1-eng/home-assistant-config/workflows/Validate%20Home%20Assistant%20Config/badge.svg)
![License](https://img.shields.io/github/license/wkcollis1-eng/home-assistant-config)
[![Baseline Analysis](https://img.shields.io/badge/Baseline-v1.7.0-blue)](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-)

> **📊 Real-time implementation of:** [Residential HVAC Performance Baseline](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-) - Four-year statistical analysis establishing monitoring thresholds

## Overview

This Home Assistant configuration implements **real-time monitoring** of HVAC performance against rigorously-established baselines derived from four years of operational analysis (2022–2025). The system applies statistical process control methodology typically used in manufacturing to residential heating systems.

All target values, statistical thresholds, and alert logic are derived from the companion [Residential HVAC Performance Baseline](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-) repository, which documents the comprehensive energy analysis that established these diagnostic thresholds.

**Key Features:**

- **HDD/CDD Tracking** - Heating/cooling degree days with 7-day rolling averages
- **Efficiency Monitoring** - Runtime per HDD with auto-calculated statistical bounds (±2σ)
- **Recovery Rate Analysis** - Setback recovery tracking with weather adjustment
- **Climate Norms Comparison** - NCEI 1991–2020 daily normals (Bradley Airport) for performance context
- **Filter Tracking** - Runtime-based filter change alerts
- **Furnace Cycle Analysis** - Zone overlap detection and chaining index
- **Daily/Monthly Reporting** - CSV exports for long-term analysis

## 📊 Dashboard Gallery

*Screenshots from early February 2026. Baselines and control limits have changed since; see [Performance Baselines](#performance-baselines) for current values.*

### Real-time Performance Monitoring

<table>
  <tr>
    <td><img src="docs/images/dashboard-runtime-today.png" alt="Today's Runtime" width="400"/></td>
    <td><img src="docs/images/dashboard-cycle-analysis.png" alt="Cycle Analysis" width="400"/></td>
  </tr>
  <tr>
    <td align="center"><b>Today's Runtime Analysis</b><br/>Zone balance: 55.6% | Runtime per HDD: 7.4 min</td>
    <td align="center"><b>Cycle Length Analysis</b><br/>Average cycle: 6.0 min (1F), 6.6 min (2F)</td>
  </tr>
</table>

### Statistical Efficiency Tracking

<table>
  <tr>
    <td><img src="docs/images/dashboard-efficiency-tracking.png" alt="Efficiency Tracking" width="400"/></td>
    <td><img src="docs/images/dashboard-daily-runtime.png" alt="Daily Runtime" width="400"/></td>
  </tr>
  <tr>
    <td align="center"><b>7-Day Rolling Efficiency</b><br/>Current: 9.1 min/HDD | 7-Day Mean: 9.2 min/HDD</td>
    <td align="center"><b>Daily Runtime per HDD</b><br/>Today: 7.5 min/HDD | 7-Day Mean: 9.2 min/HDD</td>
  </tr>
</table>

### System Health & Performance Gauges

<table>
  <tr>
    <td><img src="docs/images/dashboard-system-alerts.png" alt="System Alerts" width="400"/></td>
    <td><img src="docs/images/dashboard-performance-gauges.png" alt="Performance Gauges" width="400"/></td>
  </tr>
  <tr>
    <td align="center"><b>System Health Dashboard</b><br/>Real-time alerts for efficiency degradation & data integrity</td>
    <td align="center"><b>Performance Metrics</b><br/>Month to date: 92.0 CCF/1k HDD | Building UA: 378 BTU/hr-°F</td>
  </tr>
</table>

### Zone Balance Analysis

<p align="center">
  <img src="docs/images/dashboard-floor-comparison.png" alt="Floor Comparison" width="420"/>
  <br/>
  <b>Floor Runtime Comparison</b><br/>
  1F: 3.9 min/HDD | 2F: 4.9 min/HDD
</p>

## Use Cases

This configuration is designed for homeowners and DIY enthusiasts who want to:

✅ **Track HVAC efficiency over time** - Monitor if your furnace is running more than expected based on weather conditions  
✅ **Detect performance anomalies early** - Statistical alerts when runtime drifts outside normal operating bounds  
✅ **Compare against climate normals** - Understand if you're using more heat than typical for your local weather patterns  
✅ **Optimize thermostat setback schedules** - Data-driven analysis of recovery times from overnight setbacks  
✅ **Predict filter maintenance needs** - Runtime-based alerts for filter changes instead of arbitrary time intervals  
✅ **Balance multi-zone heating** - Ensure even heat distribution between floors or zones  
✅ **Validate HVAC contractor work** - Objective performance data before and after service calls  
✅ **Support energy-related decisions** - Quantify the impact of insulation, air sealing, or equipment upgrades

## Building Details

| Attribute | Value |
| --- | --- |
| **Square Footage** | 2,440 ft² |
| **Location** | Central Connecticut |
| **Heating** | Gas furnace, 100,000 BTU/hr nameplate input (81,300 measured, October 2026) |
| **Zones** | 1F and 2F (Ecobee; Honeywell T6 Pro until June 2026) |
| **Annual HDD** | 5,629 (65°F base, Bradley Airport, 2025) |
| **Balance Point** | 59.0°F |
| **Site EUI** | 41.7 kBTU/ft²-yr |

## Performance Baseline Reference

This monitoring system implements the analysis from the companion [**Residential HVAC Performance Baseline**](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-) repository.

**Repository Relationship:**
```
┌────────────────────────────────────────────────────┐
│  Residential-HVAC-Performance-Baseline (Analysis)  │
│  • 4-year utility billing analysis (2022-2025)     │
│  • Statistical baseline calculations               │
│  • Target values & diagnostic thresholds           │
│  • Methodology documentation                       │
└──────────────────┬─────────────────────────────────┘
                   │ Defines targets & thresholds
                   ▼
┌────────────────────────────────────────────────────┐
│  home-assistant-config (Real-time Implementation)  │
│  • Live HVAC runtime telemetry                     │
│  • Statistical Process Control monitoring          │
│  • Automated anomaly detection & alerts            │
│  • Operational dashboards                          │
└────────────────────────────────────────────────────┘
```

**What Each Repository Provides:**

| Aspect | Baseline Repo | This Repo (HA Config) |
|--------|--------------|----------------------|
| **Purpose** | Establish diagnostic thresholds | Monitor against thresholds |
| **Timeframe** | 4-year retrospective (2022-2025) | Real-time, continuous |
| **Data Source** | Utility bills, weather data | HVAC telemetry, sensors |
| **Output** | Target values (102.0 CCF/1k HDD, 593 BTU/hr-°F UA) | Performance vs targets |
| **Methodology** | Billing-aligned statistical analysis | Statistical process control |

**📊 See the baseline analysis for:**
- Complete methodology and calculation procedures
- Four years of validated utility data
- Dashboard screenshots showing this implementation in action
- Statistical validation of monitoring thresholds

## What This Tracks

### Example Readings

From the early February 2026 screenshots above:

- **Zone Balance**: 55.6% of runtime on the 2nd floor (45-65% counts as balanced)
- **Efficiency**: 9.1 min/HDD over 7 days vs a 7-day mean of 9.2 min/HDD
- **Cycle Performance**: 6.0 min average cycle (1F), 6.6 min (2F)
- **Statistical Bounds**: Control limits auto-calculated as the 7-day mean ±2σ
- **Recovery Tracking**: Monitors setback recovery with weather adjustment
- **Zone Overlap**: 19% concurrent operation, chaining index 1.38

### Performance Baselines

These are the targets my system is measured against, derived from the [Residential HVAC Performance Baseline](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-) analysis:

| Metric | Target | Alert Threshold | Source Document |
|--------|--------|-----------------|-----------------|
| **Heating Intensity** | 102.0 CCF/1k HDD | None (fixed alert retired February 2026 for ±2σ runtime limits) | [DATA_SUMMARY.md](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-/blob/main/DATA_SUMMARY.md) |
| **Building UA** | 593 BTU/hr-°F | Flagged above +10% | [METHODOLOGY.md](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-/blob/main/METHODOLOGY.md) |
| **Site EUI** | 41.7 kBTU/ft²-yr | Flagged above +5% | [DATA_SUMMARY.md](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-/blob/main/DATA_SUMMARY.md) |
| **Balance Point** | 59.0°F | Fixed | Baseline HDD optimization |
| **Runtime/HDD Limits** | 7-day mean | ±2σ, recalculated from the last 7 days | Statistical process control |

**How Baselines Drive This Implementation:**
- Template sensors use baseline-derived constants (UA, balance point, equipment capacity)
- Alert automations trigger when metrics drift beyond baseline thresholds
- Dashboard gauges display current performance against baseline targets
- Statistical bounds (±2σ) auto-calculate from rolling windows using baseline methodology

*Your system will be different—these values are specific to my 2,440 ft² colonial in Connecticut. See the [baseline methodology](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-/blob/main/METHODOLOGY.md) for how to establish your own thresholds.*

## Why This Configuration Stands Out

| Feature | This Repo | Typical HA Setup |
|---------|-----------|------------------|
| **Statistical Rigor** | ±2σ control limits, 7-day rolling | Manual thresholds |
| **Climate Context** | NCEI 1991–2020 daily normals | Current weather only |
| **Zone Analysis** | Balance tracking, overlap detection | Basic on/off |
| **Long-term Data** | CSV exports, monthly aggregation | Lost on restart |
| **Validation** | CI on every push: yamllint + HA config check | Manual only |
| **Documentation** | Engineering methodology documented | Config files only |

## System Architecture

```
┌─────────────────────────────────────────────┐
│         Home Assistant Server               │
├─────────────────────────────────────────────┤
│  ┌─────────────┐      ┌─────────────┐      │
│  │ Thermostat  │      │  Weather    │      │
│  │ Integration │      │  Integration│      │
│  │ (2 zones)   │      │ (Pirate)    │      │
│  └──────┬──────┘      └──────┬──────┘      │
│         │                    │              │
│         ▼                    ▼              │
│  ┌─────────────────────────────────┐       │
│  │   Template Sensors              │       │
│  │   • HDD/CDD calculation         │       │
│  │   • Runtime tracking            │       │
│  │   • Efficiency metrics          │       │
│  │   • Statistical bounds          │       │
│  └────────────┬────────────────────┘       │
│               │                             │
│               ▼                             │
│  ┌─────────────────────────────────┐       │
│  │   Dashboards + Alerts           │       │
│  └─────────────────────────────────┘       │
│               │                             │
│               ▼                             │
│  ┌─────────────────────────────────┐       │
│  │   CSV Reports (Long-term)       │       │
│  └─────────────────────────────────┘       │
└─────────────────────────────────────────────┘
```

## File Structure

```
├── configuration.yaml      # Core: recorder, includes, shell commands, maintenance helpers
├── packages/               # One file per subsystem: helpers, sensors, automations
│   ├── hvac_performance.yaml   # Baselines, runtime, cycles, HVAC control limits
│   ├── spc.yaml                # Statistical process control for other loads
│   ├── weather.yaml            # Outdoor temperature, HDD/CDD, climate normals
│   └── ...                     # Full list in PACKAGES.md
├── automations.yaml        # Housekeeping automations only
├── scripts.yaml            # Weather update script
├── scenes.yaml             # Light scenes
├── secrets.yaml            # API keys, passwords (not in repo)
├── climate_daily_norms_bdl.csv # NCEI 1991-2020 daily normals, Bradley Airport
├── PACKAGES.md             # Generated: package summary
├── ENTITIES.md             # Generated: entity reference
├── AUTOMATIONS.md          # Generated: every automation and its trigger
├── CHANGELOG.md            # Dated record of changes
├── CLAUDE.md               # Working rules for AI-assisted sessions
├── docs/                   # Baselines, dashboards, data capture timing, screenshots
├── dashboards/             # Source copies of dashboards, plus reusable cards/
├── esphome/                # Firmware for ESP32 nodes
├── grafana/                # Grafana dashboards and provisioning
├── scripts/                # Validation, audit, CSV and data-fetch scripts
├── reports/
│   ├── hvac_daily_YYYY.csv # Daily HVAC data
│   └── hvac_monthly.csv    # Monthly summary
├── custom_components/
│   ├── haghs/              # Home Assistant Global Health Score
│   └── pirateweather/      # Pirate Weather integration
├── licenses/               # License texts for bundled third-party code
├── www/community/          # Dashboard cards (third-party)
└── themes/                 # UI themes
```

## Sample Output

**Daily HVAC Report** (`reports/hvac_daily_2026.csv`, first 13 of 21 columns):

```csv
date,outdoor_high,outdoor_low,outdoor_mean,hdd65,cdd65,furnace_runtime_min,furnace_cycles,avg_min_per_cycle,zone_calls_total,chaining_index,runtime_1f_min,runtime_2f_min
2026-12-05,61.6,42.4,52.0,11.0,0.0,32.5,2,16.2,3,1.5,13.1,32.5
2026-12-06,43.2,32.2,37.7,26.5,0.0,172.6,17,10.2,18,1.1,60.8,119.9
2026-12-07,65.0,38.2,51.6,9.4,0.0,58.9,4,14.7,5,1.2,19.8,57.0
```

## Validation

### Local Validation

**YAML Syntax Check:**

```bash
yamllint configuration.yaml automations.yaml scripts.yaml scenes.yaml
```

**Home Assistant Config Check (requires Docker):**

```bash
docker run --rm -v "$(pwd)":/config homeassistant/home-assistant:stable \
  python -m homeassistant --script check_config --config /config --fail-on-warnings
```

### Automated CI

This repository uses GitHub Actions to automatically validate on every push:

* **yamllint** - YAML syntax validation
* **HA Config Check** - Home Assistant configuration validation

Check the [Actions tab](https://github.com/wkcollis1-eng/home-assistant-config/actions) for build status.

## Deployment Workflow

### How This Repo Connects to Home Assistant

```
┌─────────────────────────────────────────────┐
│              /config directory              │
│   Live Home Assistant config and git clone  │
│         (mapped as H:\ on Windows)          │
└──────────────────────┬──────────────────────┘
                       │  1. Edit, validate, commit, push
                       ▼
┌─────────────────────────────────────────────┐
│              This Repo (GitHub)             │
└──────────────────────┬──────────────────────┘
                       │  2. On every push
                       ▼
┌─────────────────────────────────────────────┐
│          GitHub Actions (validates)         │
└─────────────────────────────────────────────┘
```

### Making Changes

1. **Edit files** via SMB share (H:), then run `python3 scripts/gate.py <edited files>`
2. **Commit and push:**

   ```bash
   git add -A
   git commit -m "Description of changes"
   git push
   ```
3. **GitHub Actions validates** - check the Actions tab for results
4. **Reload in HA:**
   * YAML changes: Developer Tools → YAML → Reload appropriate section
   * Major changes: Settings → System → Restart

### Reload Commands by File

| File Changed | Reload Method |
| --- | --- |
| `automations.yaml` | Reload Automations |
| `scripts.yaml` | Reload Scripts |
| `scenes.yaml` | Reload Scenes |
| `packages/*.yaml` (templates) | Reload Template Entities |
| `packages/*.yaml` (automations, scripts) | Reload Automations / Scripts |
| `packages/*.yaml` (input_*) | Restart |
| Any file (shell_command, statistics sensors) | Restart |
| `configuration.yaml` (major changes) | Full restart |

## Getting Started

1. **Clone or fork this repository**
2. **Create `secrets.yaml`** - Add a value for each `!secret` name used in the config
3. **Adjust baseline values** in `packages/hvac_performance.yaml` to match your system
4. **Replace `climate_daily_norms_bdl.csv`** with normals for your station (`scripts/build_bdl_daily_norms.py` shows how mine was built)
5. **Configure thermostats** - Update entity IDs in `packages/` to match your devices
6. **Install custom components** via HACS: Pirate Weather
7. **Import dashboards** from `dashboards/cards/`

## Related Documentation

### Baseline Analysis
For the complete four-year energy analysis that established the targets used in this configuration, see:  
📂 [**Residential-HVAC-Performance-Baseline**](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-)

This baseline repository provides the scientific foundation; this Home Assistant configuration provides the operational implementation.

## Documentation

* [ENTITIES.md](ENTITIES.md) - Entity ID reference
* [AUTOMATIONS.md](AUTOMATIONS.md) - Automations and triggers
* [PACKAGES.md](PACKAGES.md) - Package summary
* [docs/baselines.md](docs/baselines.md) - Baseline values and how they were derived
* [docs/dashboards.md](docs/dashboards.md) - Dashboard architecture
* [docs/influx-grafana.md](docs/influx-grafana.md) - InfluxDB and Grafana
* [CHANGELOG.md](CHANGELOG.md) - Changes and the reasons for them

## Excluded from Version Control

The following are excluded via `.gitignore` for security/size:

* `secrets.yaml` - API keys, passwords
* `.storage/` - Auth tokens, user data, registry
* `home-assistant_v2.db` - Database
* `.cloud/` - Nabu Casa connection
* `deps/` - Python dependencies
* `tts/` - Text-to-speech cache

## Discussion & Contributing

Questions or suggestions? Feel free to [open an issue](https://github.com/wkcollis1-eng/home-assistant-config/issues).

This is a personal configuration, but ideas for improvements are always welcome. If you implement this for your own system, I'd love to hear about your results!

## How This Compares

**To Other Home Assistant HVAC Configurations:**

Most Home Assistant HVAC configurations focus on basic automation (turn on heat at X°). This configuration treats HVAC like an industrial process:

- **Statistical Process Control** - Not just "is it on?", but "is performance within expected bounds?"
- **Climate Normalization** - Compare apples-to-apples across weather variations
- **Long-term Data Retention** - Track trends over months/years
- **Professional Documentation** - Engineering-grade analysis methodology
- **Baseline Validation** - Metrics derived from actual utility bills and steady-state analysis

**To Traditional Energy Monitoring:**

Standard home energy monitors show you *what* you're using. This configuration tells you *whether that's normal* by:
- Comparing current performance to statistically-derived baselines
- Accounting for weather variations using HDD normalization
- Alerting when efficiency degrades beyond acceptable bounds
- Providing context through NCEI 1991–2020 climate normals

**Companion Repository:**

For the complete methodology behind the baseline targets used in this configuration, see the [Residential HVAC Performance Baseline](https://github.com/wkcollis1-eng/Residential-HVAC-Performance-Baseline-) repository, which documents the 4-year analysis that established these diagnostic thresholds.


## License

Unless otherwise noted, this project is licensed under the **MIT License** (see [LICENSE](LICENSE)).

This repository vendors third-party components under `custom_components/` and `www/community/`, which remain under their respective upstream licenses:

- `custom_components/haghs` — Apache-2.0 (Home Assistant Global Health Score)  
  - Upstream: https://github.com/HA-Pulse/home-assistant-global-health-score  
  - License: [licenses/haghs/LICENSE](licenses/haghs/LICENSE)
- `custom_components/pirateweather` — Apache-2.0 (Pirate Weather)  
  - Upstream: https://github.com/Pirate-Weather/pirate-weather-ha  
  - License/Notice: [licenses/pirateweather/LICENSE](licenses/pirateweather/LICENSE), [licenses/pirateweather/NOTICE](licenses/pirateweather/NOTICE)
- `www/community/lovelace-mushroom` — Apache-2.0 (Mushroom)  
  - Upstream: https://github.com/piitaya/lovelace-mushroom  
  - License: [licenses/lovelace-mushroom/LICENSE](licenses/lovelace-mushroom/LICENSE)
- `www/community/mini-graph-card` — MIT  
  - Upstream: https://github.com/kalkih/mini-graph-card  
  - License: [licenses/mini-graph-card/LICENSE](licenses/mini-graph-card/LICENSE)
- `www/community/apexcharts-card` — MIT, except the ApexCharts.js it includes, which has [its own license](https://apexcharts.com/license/)  
  - Upstream: https://github.com/RomRider/apexcharts-card  
  - License: [licenses/apexcharts-card/LICENSE](licenses/apexcharts-card/LICENSE)

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for details.



## About

Developed and maintained by Bill Collis, a retired engineer applying professional engineering methodologies to residential energy optimization. For more detailed analysis and findings, see my [technical reports on GitHub](https://github.com/wkcollis1-eng) and [Substack articles](https://substack.com/@billcollis).

---

*Last Updated: December 2026*
