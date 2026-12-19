# Room-by-room radiator heating with an OpenTherm boiler (Home Assistant + ESPHome + Zigbee TRVs)

These are the configs from [my Home Assistant forum post](https://community.home-assistant.io/t/room-by-room-radiator-heating-on-a-sonoff-dongle-pmg24-zigbee-trvs-decide-an-opentherm-boiler-follows-and-the-valves-stopped-whistling/1039892).
They come from a working installation: Viessmann Vitodens 100-W B1KA, 8 radiators (6 with Sonoff TRV-ZBT heads so far, 2 still manual)
and a SNZB-02D sensor in each of the 7 rooms. Personal data is removed and the bedrooms are renamed.

**This is not a polished project.** It grew step by step and the comments and entity names are in Croatian.
Treat it as a reference, not a drop-in package.

**What was checked:** the ESPHome config compiles with ESPHome 2026.10.0. The Home Assistant packages run in my house,
but this cleaned copy has **not** been tested on a fresh Home Assistant install.

## Files

| File | What it does |
|---|---|
| `esphome/boiler-opentherm.yaml` | ESP32 D1 Mini + DIYLESS Master OpenTherm Shield. OpenTherm master, 2× DS18B20 on flow/return pipes, two relays for fail-safe (see below), burner statistics, gas estimate, error history. |
| `esphome/greske.h` | Viessmann B1KA error code descriptions (in Croatian), included by the ESPHome config. |
| `esphome/secrets.example.yaml` | Secret names used by the ESPHome config. Copy to `secrets.yaml` and fill in. `api_key` must be a 32-byte base64 key. |
| `homeassistant/packages/boiler_ot.yaml` | Boiler control. Heating curve + room correction, HA acts as a flow thermostat on the pipe sensor (min burn / min pause / pump overrun), max modulation by outdoor temperature, morning boost, DHW handling, sends setpoints to the ESP. |
| `homeassistant/packages/outdoor_temp.yaml` | Outdoor temperature from the boiler's own sensor, with met.no (`weather.forecast_home`) as a fallback. |
| `homeassistant/packages/rooms_curve.yaml` | Heating curve points (flow at +10 / −10 °C). The rest is an old simulation with manual room values and controls nothing. |
| `homeassistant/packages/rooms_trv.yaml` | Per-room logic. Room thermostats (`climate.soba_<room>`), schedules, temporary setpoints, the TRV modes ("heads decide themselves" / on-off from HA), "last head stays open until the pump stops" (against valve noise), valve opening limit, window detection from the room sensor, which rooms "lead" the boiler. **Generated** by `tools/gen_rooms_trv.py`. |
| `homeassistant/packages/smart_heating_helpers.yaml` | Helpers for my custom Python integration (house model / optimal start). **The integration itself is not included**, so leave this file out. It is here only to show what the other files refer to. |
| `tools/gen_rooms_trv.py` | Generator for `rooms_trv.yaml`: `python gen_rooms_trv.py ../homeassistant/packages/rooms_trv.yaml`. The room list is at the top. |

The YAML files go into `/config/packages/`, with this in `configuration.yaml`:

```yaml
homeassistant:
  packages: !include_dir_named packages
```

## Set the helpers before you switch anything on

The helpers have no `initial:` value, so on a new install **every number starts at its minimum and every time at a useless default**.
Nothing works sensibly until you set them. My values, for my house and my boiler:

| Helper | My value |
|---|---|
| `krivulja_polaz_pri_plus10` / `krivulja_polaz_pri_minus10` (flow at +10 / −10 °C outside) | 45 / 66 °C |
| `ot_polaz_max` (highest flow setpoint) | 65 °C |
| `ot_tset_kotlu` (fixed setpoint sent to the boiler, keep it above `ot_polaz_max`) | 70 °C |
| `ot_pomak_krivulje` (curve offset, the minimum is −10!) | 0 |
| `ot_hist_ukljuci` / `ot_hist_iskljuci` (on below / off above the curve) | 3 / 2 K |
| `ot_min_gorenje` / `ot_min_pauza` / `ot_naknadni_rad_min` (min burn / min pause / pump overrun) | 10 / 10 / 5 min |
| `ot_pumpa_prvo_min` (pump runs before ignition) | 3 min |
| `ot_proba_razmak_min` / `_max`, and `_min_noc` / `_max_noc` (pump test interval, day and night) | 10 / 30, 30 / 90 min |
| `ot_mod_hladno_temp` → `ot_mod_hladno`, `ot_mod_toplo_temp` → `ot_mod_toplo` (max modulation) | −10 °C → 100 %, 12 °C → 0 % |
| `ot_jutarnji_start_min` (morning boost) | 60 min |
| `ot_sobna_faktor`, `ot_pomak_po_k_sobe` (K of flow per K of room) | 2, 2 |
| `ot_ljetna_granica` (no heating above this outdoor temperature) | 18 °C |
| `ot_dan_od` / `ot_dan_do` (day from / to) | 05:00 / 21:00 |
| `ot_zadana_<room>` / `ot_zadana_<room>_noc` (day / night setpoint) | 21 / 18 °C |
| `soba_<room>_korekcija` (sensor correction, the minimum is −3!) | 0 |
| `sobe_otvorenost_min` (smallest valve opening that is still quiet) | 45 % |

Main switches, all off by default:

- `input_boolean.ot_upravljanje_ha`: HA controls the boiler. Off = the old thermostat does.
- `input_boolean.sobe_vode_kotao` + `soba_<room>_vodi`: the rooms decide whether the boiler runs. Without them it follows only the schedule and the curve.
- `input_select.sobe_glave_nacin`: how HA uses the heads. I use `Glave same (zadana)` = the head decides by itself, HA only sends the setpoint and the room temperature.

In that mode my heads are set in Zigbee2MQTT to `temperature_sensor_select: remote_temperature`, `smart_temperature_control: off`
and `temperature_accuracy: -0.4`.

## Things to adapt

- **Room names**: bedrooms are `bedroom1..3`, other keys are Croatian (`kuhinja` kitchen, `boravak` living room,
  `hodnik` hall, `kupaona` bathroom). The heads are named `glava_<room>` and the sensors `senzor_<room>` in Zigbee2MQTT;
  the living room has two heads, `glava_boravak_jji` and `glava_boravak_zjz`. The generator covers only `rooms_trv.yaml`:
  room names are also written into `boiler_ot.yaml`, so change them there too.
- **Permissions**: `rooms_trv.yaml` refers to `input_boolean.prava_<person>_<room>` (who may change which room) and to
  `YOUR_ADMIN_USER_ID`. That package isn't included. Put in your own user ID, or remove those conditions in the generator.
- **Notifications** go to `notify.mobile_app_your_phone`.
- **DS18B20 addresses** in the ESPHome config are placeholders. Read yours from the log.
- **Wi-Fi**: the config has several networks and a "move back to the extender" routine (`YOUR_EXTENDER_SSID`). You probably need only one network.
- **Time zone** is `Europe/Zagreb`. The power and gas estimates are calibrated with a gas meter on my boiler, so they will be wrong on yours.
- Some entities come from a second ESP (a portable room meter, `mjerac_cijevi_*`) and from my custom integration
  (`sensor.model_*`, `sensor.pametno_grijanje_*`). Neither is included. Without them set `input_select.ot_mjerac_soba` to
  `Nije u upotrebi`. The house model code is used only when `input_boolean.model_upravlja` is on.

## Boiler-specific findings (Viessmann B1KA, may differ on yours)

- In my scan it returned data only for OT IDs 3, 5, 6, 17, 25, 26, 27, 48, 49, 56, 57, 125 and 127. No return temperature, no counters, and it rejects the remote reset.
  **Check your boiler first.** The ESP web page has a scan button (`Sken: svi OT podaci (1–127)`) that lists which IDs your boiler answers.
- It ignores the "DHW disable" flag, says it does not allow pump control by the master, and stops the pump ~10 s after CH off.
  That's why HA keeps CH on with a 20 °C setpoint as a pump overrun.
- It does respect max relative modulation (ID 14), also for DHW, so DHW gets 100 % while it runs. With a very low limit it
  did not ignite, so the limit is sent only once the flame is on.
- With a low flow setpoint (around 45 °C) it switched off again within a minute of ignition. So the boiler gets a fixed high setpoint
  and HA decides on/off by the flow pipe sensor (hysteresis, min. 10 min burn, 10 min pause).

## Fail-safe (worth copying even if nothing else is)

Relay 1 (NC) is in series with the old on/off room thermostat on the boiler's 230 V input. Relay 2 (NO) is in the OpenTherm line.
If the ESP loses power or restarts, both relays release and the boiler is back on the old thermostat and its own curve.
The ESP also switches back by itself when the boiler stops answering (2 min) or when HA is gone (15 min, only if the switch
`Fail-safe: zahtijevaj vezu s Home Assistantom` is on; turning on `ot_upravljanje_ha` switches it on).

What it does **not** cover: the ESP only checks that an API client is connected. If HA is running but the automations are broken
or disabled, the boiler keeps the last command. The boiler's own safety functions are separate and stay active.

## Disclaimer

Mains voltage and a gas boiler, so do this at your own risk, follow your boiler's manual and local rules, and get a qualified person
where they are required. No warranty.
