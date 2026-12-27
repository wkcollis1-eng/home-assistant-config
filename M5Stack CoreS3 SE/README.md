# M5Stack CoreS3 SE alarm and status panel

ESPHome firmware that turns an [M5Stack CoreS3 SE](https://docs.m5stack.com/en/core/CoreS3-SE) (2-inch 320x240 touch
screen, speaker, ESP32-S3) into a small Home Assistant panel that makes noise when the furnace stops heating. It runs
locally with no cloud service, and it only reads Home Assistant.

![Nine screens: home, bedroom CO2, heating, power, battery bank, alerts, furnace alarm, house power alarm, no data](pages.png)

*Drawn on a PC by the panel's own drawing code, with test values.*

**Firmware: [`esphome/bedroom-panel.yaml`](../esphome/bedroom-panel.yaml)** (Rev 1.6) and
[`esphome/house-alerts-common.yaml`](../esphome/house-alerts-common.yaml), the alert list it includes. They live with the
other ESPHome nodes because Device Builder reads that folder, and there is only one copy.

## What it does

| Page (tap for the next) | Shows |
|---|---|
| Home | Time, date, bedroom CO2, temperature upstairs, on the main floor and outside |
| Bedroom CO2 | The reading, how fast it is rising or falling, and a graph of the last 8 hours |
| Heating | Furnace state, hours run today, temperature by floor |
| Power | UPS state and battery, battery bank, house load over the last hour |
| Battery bank | Essential load now and over 24 hours, charge, how long the bank would last |
| Alerts | Active alerts, and alerts that can't be read |

Three alarms make noise, each with its own tune. After the tune a voice says which one it is, and the two repeat. If two
alarms are on at once, the first in this list wins:

1. **Furnace not heating.** A tap is quiet for an hour. With no tap it stops after 10 minutes and sounds again an hour
   after it began, for as long as the furnace is not heating.
2. **House power out.** Needs both signs: the panel's own USB power is gone, and the house electricity meter has stopped
   reporting.
3. **Family room motion.** Follows an existing mmWave alarm in Home Assistant.

Every other alert is silent: a red or yellow strip at the bottom of each page.

- **Volume:** a slider in Home Assistant, 1 to 10, 4 dB a step. It can't reach silent, and a real alarm goes to full
  volume after a minute without a tap.
- **CO2 arrow:** up or down, from the last hour of readings. It appears at 40 ppm an hour and goes away below 20, so the
  sensor's own wobble doesn't show. It makes no sound and doesn't say what is too high.
- **Night:** the screen is dark, and the first tap only lights it.
- **Test Alarm Sound:** a button in Home Assistant that plays each alarm once with its words, about 17 seconds.
- **Also in Home Assistant:** USB power, battery level, touch count, loop time and other
  diagnostics.

## Why it is built this way

- **It says when it can't work.** After 2 minutes without Home Assistant the numbers are replaced by NO DATA. An alarm
  that is already sounding keeps sounding, because no news is not good news.
- **Alarms are imported as text, not as binary sensors.** ESPHome's `homeassistant` binary sensor ignores
  "unavailable" and keeps its last value, so a dead alarm would read as OK for ever.
- **The sound comes from the device.** The tunes are generated and the three voice clips are part of the firmware, so an
  alarm needs neither the network nor Home Assistant's voice services. The microphones are not used.
- **The tune always comes first.** A clip that is damaged or gets stuck is given up, and the tune plays on.
- **Never mute it, and never set the volume to 0.** The speaker amplifier's driver sets a hardware mute that it never
  clears, so the panel would stay silent until a restart.
- **The screen is drawn in nine strips,** one per pass of the main loop, so touch and sound get their turn in between.
  That took the loop time from about 80 ms to 32-34 ms [M, n=3, 2026-12-26].

## Hardware

Pins and addresses are from [M5Stack's page](https://docs.m5stack.com/en/core/CoreS3-SE).

| Function | Pins |
|---|---|
| Internal I2C | SDA 12, SCL 11 |
| Screen, ILI9342C | MOSI 37, SCK 36, CS 3, DC 35, reset on the AW9523B |
| Touch, FT6336U | internal I2C, reset on the AW9523B |
| Speaker, AW88298 | BCK 34, WCK 33, data 13, reset on the AW9523B |

I2C addresses: AXP2101 power 0x34, AW88298 speaker 0x36, FT6336U touch 0x38, AW9523B expander 0x58.

The power chip, the expander and the amplifier need
[M5Stack's ESPHome components](https://github.com/m5stack/esphome-yaml). The YAML pins them to one commit, so a rebuild
gets the code that was tested.

The SE has no battery of its own. This one has an M5GO Battery Bottom3 (500 mAh) plugged in, which the power alarm
depends on: without a battery the panel goes dark with the house.

## Install

You need ESPHome 2026.12.0 or later.

1. **Back up the factory firmware** if you may want it back. The USB port is the ESP32-S3's own:
   `esptool --port COM5 read-flash 0 0x1000000 factory-flash.bin`. Keep that file private, because it can hold Wi-Fi
   credentials.
2. **Copy both YAML files and the `bedroom-panel-sounds` folder** into your ESPHome folder and add these to its
   `secrets.yaml`: `wifi_ssid`, `wifi_password`, `ap_password`, `ota_password` and `api_key_bedroom_panel`.
3. **Change what belongs to this house:** the `entity_id` of each imported sensor, the alert list, the page labels, the
   time zone and the hours when the screen is dark.
4. **Flash it over USB the first time.** Later updates work over Wi-Fi.
5. **Accept the device** in Home Assistant under Settings, Devices & services.
6. **Press Test Alarm Sound** and set the volume from where you sleep.

To change the words, edit and run `bedroom-panel-sounds/make_clips.py`. It uses [Piper](https://github.com/OHF-Voice/piper1-gpl)
with the public domain voice `en_US-ljspeech-high`, on a PC and offline.

## Known limits

- **The voice is clear, but has not been tried from bed yet.**
- **The CO2 graph starts empty after a restart of the panel.** It is kept in memory only. The arrow needs half an hour of
  readings. If the CO2 node goes offline, the reading becomes `--` and the graph gets a gap.
- **The house power and family room alarms** have passed in simulation but have not yet gone off for real. The furnace
  alarm was tested end to end on Rev 1.0.
- **The battery has not been run flat yet.** It went from 100 % to 47 % in 2 h 8 min with the screen in use [M, n=1 run].
  Whether the panel starts by itself after the battery ran flat is not tested.
- **A power cut that starts while the panel is already unplugged is missed.** If Home Assistant or the meter is down when
  the cable is pulled, the panel sounds once for nothing.
- **A quick tap is sometimes missed.** During an alarm the sound goes on until a tap registers.

Revision history is in the [CHANGELOG](../CHANGELOG.md), from 2026.12.26 on.
