# Room-by-room radiator heating with an OpenTherm boiler (Home Assistant + ESPHome + Zigbee TRVs)

These are the configs from my Home Assistant forum post. They come straight from a working installation
(Viessmann Vitodens 100-W B1KA, 8 radiators, Sonoff TRV-ZBT heads + SNZB-02D sensors). I've only removed
personal data. **This is not a polished project.** It grew step by step and the comments are in Croatian.
Run them through a translator. Treat it as a reference, not a drop-in package.

## Files

| File | What it does |
|---|---|
| `esphome/boiler-opentherm.yaml` | ESP32 D1 Mini + DIYLESS Master OpenTherm Shield. OpenTherm master, 2× DS18B20 on flow/return pipes, two relays for fail-safe (see below), burner statistics, gas estimate, error history. |
| `esphome/greske.h` | Viessmann B1KA error code descriptions (from the service manual), included by the ESPHome config. |
| `esphome/secrets.example.yaml` | Secret names used by the ESPHome config. Copy to `secrets.yaml` and fill in. |
| `homeassistant/packages/boiler_ot.yaml` | Boiler control. Heating curve + room correction, HA acts as a flow thermostat on the pipe sensor (min burn / min pause / pump overrun), max modulation map by outdoor temperature, morning boost, DHW handling, sends setpoints to the ESP. |
| `homeassistant/packages/outdoor_temp.yaml` | Outdoor temperature from the boiler's own sensor, with met.no as a fallback. |
| `homeassistant/packages/rooms_curve.yaml` | Heating curve points (flow at +10 / −10 °C) and room helpers. |
| `homeassistant/packages/rooms_trv.yaml` | Per-room logic. Room thermostats (`climate.soba_<room>`), schedules, temporary setpoints, the TRV modes ("heads decide themselves" / on-off from HA), "last head stays open until the pump stops" (against valve noise), valve opening limit, window detection from the room sensor, which rooms "lead" the boiler. **Generated** by `tools/gen_rooms_trv.py`. |
| `homeassistant/packages/smart_heating_helpers.yaml` | Helpers for my custom Python integration (house model / optimal start). **The integration itself is not included.** Remove the `pametno_grijanje:` line or HA will refuse the config. |
| `tools/gen_rooms_trv.py` | Generator for `rooms_trv.yaml`. Edit the room list at the top and run it with Python, instead of editing 2000 lines of YAML by hand. |

## Things to adapt

- **Room names**: anonymised to `bedroom1..3`; other keys are Croatian (`kuhinja` kitchen, `boravak` living room,
  `hodnik` hall, `kupaona` bathroom). Entity IDs of the Zigbee devices follow `glava_<room>` (TRV) and `senzor_<room>` (sensor).
- **Permissions**: `rooms_trv.yaml` refers to `input_boolean.prava_<person>_<room>` (who may change which room) and to
  `YOUR_ADMIN_USER_ID`. That package isn't included. Simplest fix: remove those conditions in the generator.
- **Notifications** go to `notify.mobile_app_your_phone`.
- **DS18B20 addresses** in the ESPHome config are placeholders. Read yours from the log.
- **Wi-Fi**: the config has several networks and a "move back to the extender" routine (`YOUR_EXTENDER_SSID`). You probably need only one network.
- Some entities come from a second ESP (a portable room meter, `sensor.mjerac_cijevi_*`) and from my custom integration
  (`sensor.model_*`, `sensor.sjena_*`). You'll have to remove or replace those references.

## Boiler-specific findings (Viessmann B1KA, may differ on yours)

- When read, it answers only OT IDs 3, 5, 6, 17, 25, 26, 27, 48, 49, 56, 57, 125, 127. No return temperature, no counters, no reset over OT.
  **Check your boiler first.** The ESP web page has a scan button (`Sken: svi OT podaci`) that lists which IDs your boiler answers.
- It ignores the "DHW disable" flag, doesn't allow OT pump control, and stops the pump ~10 s after CH off.
  That's why HA keeps CH on with a 20 °C setpoint as a pump overrun.
- It does respect max relative modulation (ID 14), also for DHW, so DHW gets 100 % while it runs.
- With a low flow setpoint it switches off almost immediately after ignition. So the boiler gets a fixed high setpoint
  and HA decides on/off by the flow pipe sensor (hysteresis, min. 10 min burn, 10 min pause).

## Fail-safe (worth copying even if nothing else is)

Relay 1 (NC) is in series with the old on/off room thermostat on the boiler's 230 V input. Relay 2 (NO) is in the OpenTherm line.
Unpowered / crashed ESP = both relays released = the boiler works exactly as before (old thermostat + its own curve).
The ESP switches back to the thermostat itself when the boiler stops answering (2 min) or HA is gone (15 min, if the switch `Fail-safe: zahtijevaj vezu s Home Assistantom` is on. Turn it on once HA is in control).

## Disclaimer

Mains voltage and gas boiler, so do this at your own risk and follow your boiler's manual. No warranty.
