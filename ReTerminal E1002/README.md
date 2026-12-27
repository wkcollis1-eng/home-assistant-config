# reTerminal E1002 status panel

ESPHome firmware that turns a [Seeed Studio reTerminal E1002](https://wiki.seeedstudio.com/getting_started_with_reterminal_e1002/)
(7.3-inch six-colour e-paper, ESP32-S3) into a six-page Home Assistant status panel. It runs locally with no cloud
service, and it only reads Home Assistant.

![The six pages: weather and indoor, energy and heating, battery bank and UPS, bedroom CO2, water filter and salt, house alerts](pages.png)

*Layout preview drawn on a PC with made-up values. Colours on the real panel are duller.*

**Firmware: [`esphome/reterminal-e1002.yaml`](../esphome/reterminal-e1002.yaml)** (Rev 1.7). It lives with the other
ESPHome nodes because Device Builder reads that folder, and there is only one copy. It includes two shared files from
the same folder: [`house-alerts-common.yaml`](../esphome/house-alerts-common.yaml) (the alarm list) and
[`co2-trend-common.yaml`](../esphome/co2-trend-common.yaml) (the CO2 history and trend).

## What it does

| Page | Shows |
|---|---|
| 1. Weather and indoor | Outdoor conditions, today and tomorrow, temperature and humidity by floor, bedroom CO2 |
| 2. Energy and heating | Electricity, gas and water used today, furnace hours and degree days against normal |
| 3. Battery bank and UPS | State of charge, voltage, power, pack temperatures, last outage |
| 4. Bedroom CO2 | The reading now, rising or falling and how fast, and a graph of the last 8 hours |
| 5. Water filter and salt | Share of the filter's gallons used, regenerations of salt left, and the dates to change the filter and add salt |
| 6. House alerts | Active alarms, alarms that can't be read, and the last nightly audit result |

- **Buttons:** left white goes back a page, right white goes forward, green goes to page 1. Quick presses skip pages
  with a single redraw.
- **Footer on every page:** green is all clear, red is an active alarm, yellow is an alarm that can't be read. It also
  shows when the page was last drawn. That time is not a clock.
- **Redraws:** every 30 minutes from 06:00 to 22:30, on a button press, on a page change from Home Assistant, when an
  alarm changes, and when someone walks into the room and the page is over 10 minutes old. The last one needs an
  occupancy sensor in Home Assistant.
- **In Home Assistant:** a Page dropdown that shows the page and changes it, a Redraw Screen button, and the panel's
  own temperature, humidity, battery and diagnostics.

## Why it is built this way

E-paper keeps its last image with no power at all. If Home Assistant goes down overnight, yesterday's numbers would
still look current in the morning.

- **Every data page shows the date and time it was drawn.** After 10 minutes without Home Assistant, the panel redraws once as
  NO DATA. It never draws a data page while the connection is down.
- **Alarms are imported as text, not as binary sensors.** ESPHome's `homeassistant` binary sensor ignores
  "unavailable" and keeps its last value, so a dead alarm would read as OK for ever.
- **"Connected" means Home Assistant itself is connected.** An open ESPHome log window is also an API client, so the
  firmware checks the client's name.

## Install

You need ESPHome 2026.12.0 or later.

1. **Back up the factory firmware** if you may want it back. The panel's USB port is a CH340 serial adapter:
   `esptool --port COM3 read-flash 0 0x2000000 factory-flash.bin`
2. **Copy the YAML and its two shared files** into your ESPHome folder and add these to its `secrets.yaml`: `wifi_ssid`, `wifi_password`,
   `ap_password`, `ota_password` and `api_key_reterminal_e1002`.
3. **Change what belongs to this house:** the `entity_id` of each imported sensor (in all three files), the alarm list, the page labels,
   the time zone and `use_address`. Delete `use_address` if you have not reserved an address for the panel.
4. **Flash it over USB the first time.** Later updates work over Wi-Fi.
5. **Accept the device** in Home Assistant under Settings, Devices & services.

## Known limits

- **A full redraw takes 28-30 s** [M, n=2, device log, 2026-12-25], and the screen flashes through colours while it
  works. ESPHome 2026.12.2 has no fast or partial refresh for this model.
- **The CO2 graph is kept in memory only.** A restart empties it, and it takes 8 hours to fill again.
- **It is set up for USB power all the time.** There is no deep sleep, so it isn't suited to running on its battery.
- **The temperature sensor is inside the case** and has not been compared with a reference thermometer.
- **The automatic change to NO DATA and the walk-in redraw** have passed in simulation but have not yet been seen on
  the real panel.

Revision history is in the [CHANGELOG](../CHANGELOG.md), from 2026.12.25 on.
