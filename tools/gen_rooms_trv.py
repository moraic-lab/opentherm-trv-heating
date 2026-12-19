# Izrađuje ha/sobe-glave.yaml (logika po sobama: Sonoff glave TRV-ZBT + senzori SNZB-02D + termostat sobe za aplikaciju).
# Pokretanje: python -I gen_sobe_glave.py ..\ha\sobe-glave.yaml
# Imena uređaja u Zigbee2MQTT MORAJU biti kao u zigbee-priprema.md (glava_<soba>, senzor_<soba>).
import sys

ADMIN = "YOUR_ADMIN_USER_ID"   # admin
# ključ sobe, naziv, glave (climate.*), senzor (sensor.<ime>_temperature), utječe na kotao (početno),
# opcije input_select.ot_mjerac_soba kad je mjerač u toj sobi
SOBE = [
    ("kuhinja",   "Kuhinja",   ["glava_kuhinja"],                         "senzor_kuhinja",   True,  ["Kuhinja"]),
    ("boravak",   "Boravak",   ["glava_boravak_jji", "glava_boravak_zjz"], "senzor_boravak",   True,
     ["Dnevni boravak (termostat)", "Dnevni boravak – radijator JJI", "Dnevni boravak – radijator ZJZ"]),
    ("hodnik",    "Hodnik",    ["glava_hodnik"],                          "senzor_hodnik",    False, ["Hodnik 1b"]),
    ("kupaona",   "Kupaona",   ["glava_kupaona"],                         "senzor_kupaona",   True,  ["Kupaona"]),
    ("bedroom1",     "bedroom1",     ["glava_bedroom1"],                           "senzor_bedroom1",     True,  ["bedroom1"]),
    ("bedroom2",       "bedroom2",       ["glava_bedroom2"],                             "senzor_bedroom2",       True,  ["bedroom2"]),
    ("bedroom3", "bedroom3", ["glava_bedroom3"],                       "senzor_bedroom3", True,  ["bedroom3"]),
]
OTVORI, ZATVORI = 30, 5      # zadana glave za "potpuno otvoreno" / "zatvoreno" (on/off način)
DALEKO = "2000-01-01 00:00:00"   # soba_<k>_privremena_do = DALEKO → privremena traje do promjene rasporeda

# Smije li korisnik iz konteksta `ctx` mijenjati sobu `k` (admin ili ukućanin s pravom; bez korisnika = uređaj/automatika)
def smije(ctx, k="k"):
    return (f"({ctx}.user_id is none or {ctx}.user_id in ['{ADMIN}'] or is_state('input_boolean.prava_' ~ "
            f"(states.person | selectattr('attributes.user_id', 'eq', {ctx}.user_id) | map(attribute='object_id') "
            f"| first | default('x')) ~ '_' ~ {k}, 'on'))")

o = []
w = o.append
w("""# LOGIKA PO SOBAMA + APLIKACIJA – Sonoff glave TRV-ZBT Gen2 + senzori SNZB-02D (27.11.2026., prije opreme).
# NE MIJENJATI RUČNO – izrađuje alati/gen_sobe_glave.py. Na serveru: /config/packages/sobe_glave.yaml.
#
# Termostat sobe (climate.soba_<k>, generic_thermostat) = ono što ukućani vide i okreću u aplikaciji. Zadana koju
# netko postavi na termostatu ili okretanjem glave postaje PRIVREMENA zadana sobe (do promjene rasporeda ili 1 h / 3 h).
# Termostat „Isključeno” = soba ne traži toplinu, glava zatvorena (osim minimalnog protoka kupaone).
# Prioritet zadane: privremena > način kuće (Odmor / Nitko doma) > raspored sobe (dan / noć / kupaona večer).
# Raspored: zajednički (ot_dan_od / ot_dan_do, kao mjerač) ili vlastiti po sobi (radni dan / vikend jutro, noć od).
# Temperatura sobe: senzor_<soba> (+ korekcija), inače prosjek glava, inače Wemos mjerač ako je u toj sobi.
#
# Dva izbora za admina:
#  1) input_select.sobe_glave_nacin – "HA ne dira glave" / "Glave same (zadana)" / "On/off (HA)" (30 °C / 5 °C).
#  2) input_boolean.sobe_vode_kotao – sobe (umjesto jednog mjerača) odlučuju grije li kotao. Uključuje korisnik.
""")

# ---------- pomoćnici ----------
w("input_select:\n  sobe_glave_nacin:\n    name: \"Glave: način rada\"\n    icon: mdi:radiator\n    options:\n"
  "      - \"HA ne dira glave\"\n      - \"Glave same (zadana)\"\n      - \"On/off (HA)\"\n")
w("  kuca_nacin:\n    name: \"Kuća: način\"\n    icon: mdi:home-account\n    options:\n"
  "      - \"Doma\"\n      - \"Nitko doma\"\n      - \"Odmor\"\n")
w("input_boolean:\n  sobe_vode_kotao:\n    name: \"Sobe (glave) vode kotao umjesto mjerača\"\n    icon: mdi:home-thermometer\n")
w("  kuca_auto_nitko_doma:\n    name: \"Kuća: sama prebaci na Nitko doma (mobiteli)\"\n    icon: mdi:map-marker-radius\n")
for k, n, g, s, vodi, mj in SOBE:
    w(f"  soba_{k}_vodi:\n    name: \"{n}: utječe na kotao\"\n    icon: mdi:fire\n")
    w(f"  soba_{k}_privremena_aktivna:\n    name: \"{n}: privremena zadana aktivna\"\n    icon: mdi:timer-sand\n")
    w(f"  soba_{k}_vlastiti_raspored:\n    name: \"{n}: vlastiti raspored\"\n    icon: mdi:calendar-clock\n")
    w(f"  soba_{k}_grijac:\n    name: \"{n}: termostat traži (prikaz)\"\n    icon: mdi:radiator\n")
    # 3.12.: zadnja glava drži otvoreno (30 °C) dok pumpa ne stane – automatika sobe_zadnja_glava
    w(f"  soba_{k}_zadrzi:\n    name: \"{n}: zadnja glava drži otvoreno\"\n    icon: mdi:valve-open\n")
w("  sobe_otvorenost_auto:\n    name: \"Glave: otvorenost protiv šuma (auto)\"\n    icon: mdi:valve\n")
w("input_number:\n")
w("  sobe_otvorenost_min:\n    name: \"Glave: najmanja tiha otvorenost dok grije\"\n    min: 0\n    max: 100\n    step: 5\n"
  "    unit_of_measurement: \"%\"\n    mode: box\n    icon: mdi:valve\n")
w("  kuca_nitko_doma_temp:\n    name: \"Kuća: najviše kad nitko nije doma\"\n    min: 12\n    max: 21\n    step: 0.5\n"
  "    unit_of_measurement: \"°C\"\n    mode: box\n    icon: mdi:home-export-outline\n")
w("  kuca_odmor_temp:\n    name: \"Kuća: temperatura na odmoru\"\n    min: 7\n    max: 18\n    step: 0.5\n"
  "    unit_of_measurement: \"°C\"\n    mode: box\n    icon: mdi:airplane\n")
for k, n, g, s, vodi, mj in SOBE:
    w(f"  soba_{k}_privremena:\n    name: \"{n}: privremena zadana\"\n    min: 5\n    max: 28\n    step: 0.5\n"
      f"    unit_of_measurement: \"°C\"\n    mode: box\n    icon: mdi:thermostat\n")
    w(f"  soba_{k}_korekcija:\n    name: \"{n}: korekcija senzora\"\n    min: -3\n    max: 3\n    step: 0.1\n"
      f"    unit_of_measurement: K\n    mode: box\n    icon: mdi:tune-vertical\n")
w("input_datetime:\n")
for k, n, g, s, vodi, mj in SOBE:
    w(f"  soba_{k}_privremena_do:\n    name: \"{n}: privremena do\"\n    has_date: true\n    has_time: true\n    icon: mdi:timer-outline\n")
    w(f"  soba_{k}_dan_od:\n    name: \"{n}: dan od (radni dan)\"\n    has_time: true\n    icon: mdi:weather-sunset-up\n")
    w(f"  soba_{k}_dan_od_vikend:\n    name: \"{n}: dan od (vikend)\"\n    has_time: true\n    icon: mdi:weather-sunset-up\n")
    w(f"  soba_{k}_noc_od:\n    name: \"{n}: noć od\"\n    has_time: true\n    icon: mdi:weather-night\n")

# ---------- termostati soba (aplikacija) ----------
w("climate:\n")
for k, n, g, s, vodi, mj in SOBE:
    w(f"""  - platform: generic_thermostat
    name: "Soba {n}"
    unique_id: soba_{k}_termostat
    heater: input_boolean.soba_{k}_grijac
    target_sensor: sensor.soba_{k}_temperatura
    min_temp: 5
    max_temp: 28
    target_temp: 21
    target_temp_step: 0.5
    precision: 0.1
    # 3.12.: termostat sam NE odlučuje (velike tolerancije) – grijač (= prikaz plamena/sata) prati
    # binary_sensor.soba_<k>_trazi_toplinu (automatika sobe_termostat_prikaz), isto što i glava i „Grije zbog”.
    cold_tolerance: 5
    hot_tolerance: 5
""")

# ---------- skripte ----------
w(f"""script:
  # Privremena zadana sobe: minuta > 0 → vrijedi toliko; minuta = 0 → do promjene rasporeda; minuta < 0 → vrati na raspored.
  # temp (neobavezno) → nova privremena zadana; bez temp ostaje trenutna zadana sobe.
  soba_privremena:
    alias: "Soba: privremena zadana"
    icon: mdi:timer-sand
    mode: queued
    fields:
      soba: {{description: "ključ sobe (bedroom3, bedroom2, …)", example: "bedroom3"}}
      minuta: {{description: "trajanje u minutama (0 = do rasporeda, -1 = vrati na raspored)", example: 60}}
      temp: {{description: "zadana °C (neobavezno)", example: 22}}
      pomak: {{description: "umjesto temp: trenutna zadana sobe + pomak (npr. 2 = toplije)", example: 2}}
    sequence:
      - if: "{{{{ minuta | int(0) < 0 }}}}"
        then:
          - action: input_boolean.turn_off
            target: {{entity_id: "input_boolean.soba_{{{{ soba }}}}_privremena_aktivna"}}
          - action: input_datetime.set_datetime
            target: {{entity_id: "input_datetime.soba_{{{{ soba }}}}_privremena_do"}}
            data: {{datetime: "{DALEKO}"}}
        else:
          - action: input_number.set_value
            target: {{entity_id: "input_number.soba_{{{{ soba }}}}_privremena"}}
            data:
              value: >-
                {{% set z = states('sensor.soba_' ~ soba ~ '_zadana') | float(21) %}}
                {{{{ temp if temp is defined and temp | is_number else ([z + pomak | float, 28] | min) if pomak is defined and pomak | is_number else z }}}}
          - action: input_datetime.set_datetime
            target: {{entity_id: "input_datetime.soba_{{{{ soba }}}}_privremena_do"}}
            data:
              datetime: >-
                {{{{ (now() + timedelta(minutes=minuta | int)).strftime('%Y-%m-%d %H:%M:%S') if minuta | int(0) > 0 else '{DALEKO}' }}}}
          - action: input_boolean.turn_on
            target: {{entity_id: "input_boolean.soba_{{{{ soba }}}}_privremena_aktivna"}}
  # 3.12.: glava sama prepozna otvoren prozor (nagli pad) i zatvori ventil; ponekad ne pusti ni sat nakon zatvaranja.
  # Isključi pa uključi detekciju prozora na glavama sobe → glava odmah nastavi normalno (detekcija ostaje uključena).
  soba_ponisti_prozor:
    alias: "Soba: poništi otvoren prozor na glavi"
    icon: mdi:window-closed-variant
    mode: queued
    fields:
      soba: {{description: "ključ sobe (bedroom3, bedroom2, …)", example: "bedroom3"}}
      razlog: {{description: "za zapis (neobavezno)", example: "ručno"}}
    sequence:
      - variables:
          sklopke: >-
            {{{{ states.switch | selectattr('entity_id', 'match', 'switch\\\\.glava_' ~ soba ~ '(_.*)?_open_window$')
               | map(attribute='entity_id') | list }}}}
      # 7.12.: poništi i HA detekciju prozora iz senzora (binary_sensor.soba_<k>_prozor_senzor)
      - event: sobe_prozor_ponisti
        event_data: {{soba: "{{{{ soba }}}}"}}
      - action: logbook.log
        data:
          name: "Sobe"
          message: "{{{{ soba }}}}: poništen otvoren prozor ({{{{ razlog | default('ručno') }}}})"
      - condition: "{{{{ sklopke | length > 0 }}}}"
      - action: switch.turn_off
        target: {{entity_id: "{{{{ sklopke }}}}"}}
      - delay: "00:00:05"
      - action: switch.turn_on
        target: {{entity_id: "{{{{ sklopke }}}}"}}
""")

# ---------- predlošci ----------
w("template:\n  - sensor:\n")
for k, n, g, s, vodi, mj in SOBE:
    glave = "[" + ", ".join(f"'climate.{x}'" for x in g) + "]"
    mjo = repr(mj).replace('"', "'")
    mjerac = (f"states('input_select.ot_mjerac_soba') in {mjo} and states('sensor.mjerac_cijevi_soba') | is_number "
              f"and (now() - (states('input_datetime.ot_mjerac_soba_promijenjena') | as_datetime(now()) | as_local)).total_seconds() > 300")
    w(f"""      - name: "Soba {n} temperatura"
        unique_id: soba_{k}_temperatura
        unit_of_measurement: "°C"
        device_class: temperature
        state_class: measurement
        state: >-
          {{% set s = states('sensor.{s}_temperature') | float(none) %}}
          {{% set g = namespace(v=[]) %}}
          {{% for e in {glave} %}}{{% set x = state_attr(e, 'current_temperature') %}}{{% if x is number %}}{{% set g.v = g.v + [x] %}}{{% endif %}}{{% endfor %}}
          {{% if s is not none %}}{{{{ (s + states('input_number.soba_{k}_korekcija') | float(0)) | round(2) }}}}
          {{% elif g.v | length > 0 %}}{{{{ (g.v | sum / g.v | length) | round(2) }}}}
          {{% elif {mjerac} %}}{{{{ states('sensor.mjerac_cijevi_soba') | float | round(2) }}}}{{% endif %}}
        availability: >-
          {{% set g = namespace(v=[]) %}}
          {{% for e in {glave} %}}{{% if state_attr(e, 'current_temperature') is number %}}{{% set g.v = g.v + [1] %}}{{% endif %}}{{% endfor %}}
          {{{{ states('sensor.{s}_temperature') | is_number or g.v | length > 0 or ({mjerac}) }}}}
        attributes:
          izvor: >-
            {{% set g = namespace(v=[]) %}}
            {{% for e in {glave} %}}{{% if state_attr(e, 'current_temperature') is number %}}{{% set g.v = g.v + [1] %}}{{% endif %}}{{% endfor %}}
            {{{{ 'senzor' if states('sensor.{s}_temperature') | is_number else 'glava' if g.v | length > 0 else 'mjerač' }}}}
""")
    vecer = (" {% set n = '_vecer' if n == '' and now() >= today_at(states('input_datetime.ot_kupaona_vecer_od')) else n %}"
             if k == "kupaona" else "")
    w(f"""      - name: "Soba {n} zadana"
        unique_id: soba_{k}_zadana
        unit_of_measurement: "°C"
        device_class: temperature
        state: >-
          {{% set n = '' if is_state('binary_sensor.soba_{k}_dan', 'on') else '_noc' %}}{vecer}
          {{% set r = states('input_number.ot_zadana_{k}' ~ n) | float(18 if n == '_noc' else 21) %}}
          {{# 14.12.: model kuće – jutarnji cilj (npr. 20) do ciljnog vremena (06:00 / vikend 07:00) #}}
          {{% set zj = state_attr('sensor.model_soba_{k}', 'zadana_jutro') %}}
          {{% set r = [r, zj] | min if n == '' and zj is number and is_state('input_boolean.model_upravlja', 'on') else r %}}
          {{% set m = states('input_select.kuca_nacin') %}}
          {{% if is_state('input_boolean.soba_{k}_privremena_aktivna', 'on') %}}{{{{ states('input_number.soba_{k}_privremena') | float(21) }}}}
          {{% elif m == 'Odmor' %}}{{{{ states('input_number.kuca_odmor_temp') | float(12) }}}}
          {{% elif m == 'Nitko doma' %}}{{{{ [r, states('input_number.kuca_nitko_doma_temp') | float(17)] | min }}}}
          {{% else %}}{{{{ r }}}}{{% endif %}}
        attributes:
          privremena: "{{{{ is_state('input_boolean.soba_{k}_privremena_aktivna', 'on') }}}}"
          izvor: >-
            {{% set n = 'dan' if is_state('binary_sensor.soba_{k}_dan', 'on') else 'noć' %}}{{% set m = states('input_select.kuca_nacin') %}}
            {{% if is_state('input_boolean.soba_{k}_privremena_aktivna', 'on') %}}privremena
            {{% elif m == 'Odmor' %}}odmor{{% elif m == 'Nitko doma' %}}nitko doma{{% else %}}{{{{ n }}}}{{% endif %}}
          do: >-
            {{% set d = states('input_datetime.soba_{k}_privremena_do') | as_datetime(none) %}}
            {{% if is_state('input_boolean.soba_{k}_privremena_aktivna', 'on') and d is not none and d.year > 2001 %}}{{{{ d.strftime('%H:%M') }}}}{{% elif is_state('input_boolean.soba_{k}_privremena_aktivna', 'on') %}}promjene rasporeda{{% endif %}}
          raspored: >-
            {{% set v = is_state('input_boolean.soba_{k}_vlastiti_raspored', 'on') %}}
            {{% set od = states('input_datetime.soba_{k}_dan_od' if v else 'input_datetime.ot_dan_od')[:5] %}}
            {{% set ov = states('input_datetime.soba_{k}_dan_od_vikend')[:5] %}}
            {{% set no = states('input_datetime.soba_{k}_noc_od' if v else 'input_datetime.ot_dan_do')[:5] %}}
            dan {{{{ states('input_number.ot_zadana_{k}') | float(21) }}}}° od {{{{ od }}}}{{{{ ' (vikend ' ~ ov ~ ')' if v and ov != od else '' }}}} · noć {{{{ states('input_number.ot_zadana_{k}_noc') | float(18) }}}}° od {{{{ no }}}}{"{{ ' · od ' ~ states('input_datetime.ot_kupaona_vecer_od')[:5] ~ ' ' ~ states('input_number.ot_zadana_kupaona_vecer') ~ '°' }}" if k == "kupaona" else ""}
""")

# najhladnija soba (od onih koje utječu na kotao) -> korekcija polaza
def uvjet_sobe(k):
    return (f"is_state('input_boolean.soba_{k}_vodi', 'on') and not is_state('climate.soba_{k}', 'off') "
            f"and not is_state('binary_sensor.soba_{k}_prozor_senzor', 'on') "
            f"and states('sensor.soba_{k}_temperatura') | is_number and states('sensor.soba_{k}_zadana') | is_number")
w("""      # Manjak = zadana − soba najhladnije sobe (od onih koje utječu na kotao). Pozitivno = netko je ispod zadane.
      - name: "Sobe najveći manjak"
        unique_id: sobe_najveci_manjak
        unit_of_measurement: K
        icon: mdi:thermometer-alert
        state: >-
          {% set r = namespace(m=none, s='', z=21) %}
""")
for k, n, *_ in SOBE:
    w(f"""          {{% if {uvjet_sobe(k)} %}}{{% set d = states('sensor.soba_{k}_zadana') | float - states('sensor.soba_{k}_temperatura') | float %}}{{% if r.m is none or d > r.m %}}{{% set r.m = d %}}{{% set r.s = '{n}' %}}{{% set r.z = states('sensor.soba_{k}_zadana') | float %}}{{% endif %}}{{% endif %}}
""")
w("""          {{ r.m | round(2) if r.m is not none else none }}
        availability: "{{ (""" + "BROJ" + """) > 0 }}"
        attributes:
          soba: >-
            {% set r = namespace(m=none, s='') %}
""")
for k, n, *_ in SOBE:
    w(f"""            {{% if {uvjet_sobe(k)} %}}{{% set d = states('sensor.soba_{k}_zadana') | float - states('sensor.soba_{k}_temperatura') | float %}}{{% if r.m is none or d > r.m %}}{{% set r.m = d %}}{{% set r.s = '{n}' %}}{{% endif %}}{{% endif %}}
""")
w("""            {{ r.s }}
          zadana: >-
            {% set r = namespace(m=none, z=21) %}
""")
for k, n, *_ in SOBE:
    w(f"""            {{% if {uvjet_sobe(k)} %}}{{% set d = states('sensor.soba_{k}_zadana') | float - states('sensor.soba_{k}_temperatura') | float %}}{{% if r.m is none or d > r.m %}}{{% set r.m = d %}}{{% set r.z = states('sensor.soba_{k}_zadana') | float %}}{{% endif %}}{{% endif %}}
""")
w("            {{ r.z }}\n")

w("  - binary_sensor:\n")
for k, n, g, *_ in SOBE:
    gl = "[" + ", ".join(f"'climate.{x}'" for x in g) + "]"
    w(f"""      # {n}: dan po svom rasporedu (ako je uključen vlastiti raspored), inače zajednički dan/noć.
      - name: "Soba {n} dan"
        unique_id: soba_{k}_dan
        icon: mdi:weather-sunny
        # 13.12.: model kuće upravlja → dan počinje optimalnim startom (sensor.model_soba_<k>, atribut dan)
        state: >-
          {{% set md = state_attr('sensor.model_soba_{k}', 'dan') %}}
          {{% if is_state('input_boolean.model_upravlja', 'on') and md is boolean %}}{{{{ md }}}}
          {{% elif is_state('input_boolean.soba_{k}_vlastiti_raspored', 'on') %}}
          {{% set od = states('input_datetime.soba_{k}_dan_od_vikend' if now().weekday() >= 5 else 'input_datetime.soba_{k}_dan_od') %}}
          {{{{ today_at(od) <= now() < today_at(states('input_datetime.soba_{k}_noc_od')) }}}}
          {{% else %}}{{{{ is_state('binary_sensor.ot_dnevni_period', 'on') }}}}{{% endif %}}
      # {n} traži toplinu: soba < zadana − histereza_otvori → da; > zadana + histereza_zatvori → ne; između zadrži.
      # 3.12.: u načinu „Glave same” (i glava dostupna) traži = glava javlja da grije (glava i kotao misle isto),
      # osim dok zadnja glava drži otvoreno do kraja naknadnog rada pumpe (soba_{k}_zadrzi).
      - name: "Soba {n} traži toplinu"
        unique_id: soba_{k}_trazi
        device_class: heat
        state: >-
          {{% set t = states('sensor.soba_{k}_temperatura') | float(none) %}}
          {{% set z = states('sensor.soba_{k}_zadana') | float(none) %}}
          {{% set gl = expand({gl}) | rejectattr('state', 'in', ['unavailable', 'unknown']) | list %}}
          {{% if t is none or z is none or is_state('climate.soba_{k}', 'off') or is_state('binary_sensor.soba_{k}_prozor_senzor', 'on') %}}false
          {{% elif gl and is_state('input_select.sobe_glave_nacin', 'Glave same (zadana)') %}}{{{{ (gl | selectattr('attributes.hvac_action', 'eq', 'heating') | list | count > 0) and not is_state('input_boolean.soba_{k}_zadrzi', 'on') }}}}
          {{% elif t < z - states('input_number.glave_histereza_otvori') | float(0.3) %}}true
          {{% elif t > z + states('input_number.glave_histereza_zatvori') | float(0.2) %}}false
          {{% else %}}{{{{ is_state('binary_sensor.soba_{k}_trazi_toplinu', 'on') }}}}{{% endif %}}
      # 3.12.: glava u sobi javlja otvoren prozor (ventil zatvoren dok traje); 7.12. ili HA iz senzora sobe
      - name: "Soba {n} prozor otvoren"
        unique_id: soba_{k}_prozor
        device_class: window
        state: "{{{{ {' or '.join([f"is_state('binary_sensor.{x}_open_window_detected', 'on')" for x in g] + [f"is_state('binary_sensor.soba_{k}_prozor_senzor', 'on')"])} }}}}"
""")
cond = " or ".join(f"(is_state('input_boolean.soba_{k}_vodi', 'on') and is_state('binary_sensor.soba_{k}_trazi_toplinu', 'on')"
                   f" and not is_state('binary_sensor.soba_{k}_prozor_senzor', 'on'))"
                   for k, *_ in SOBE)
broj = " + ".join(f"(1 if is_state('input_boolean.soba_{k}_vodi', 'on') and states('sensor.soba_{k}_temperatura') | is_number else 0)"
                  for k, *_ in SOBE)
w(f"""      - name: "Sobe traže toplinu"
        unique_id: sobe_trazi_toplinu
        device_class: heat
        # 3.12. (korisnik, protiv šuma): kad HA upravlja glavama, kotao (pumpa, plamen) kreće tek 90 s nakon što soba
        # zatraži – glava se prvo otvori do kraja. Kad druge sobe već griju, stanje je već „on” pa nema čekanja.
        # 14.12.: bez čekanja i kad plamen gori ili pumpa već vrti krug grijanja (ESP stanja preživljavaju restart HA /
        # reload predložaka; voda već teče, čekanje ne pomaže protiv šuma) – inače restart usred gorenja ugasi plamen
        # (90 s „nitko ne traži” → naknadni rad + 10 min pauze).
        delay_on: "{{{{ '00:00:00' if is_state('input_select.sobe_glave_nacin', 'HA ne dira glave') or is_state('binary_sensor.grijanje_kotao_plamen', 'on') or is_state('binary_sensor.grijanje_kotao_grijanje_radi', 'on') else '00:01:30' }}}}"
        state: "{{{{ {cond} }}}}"
      # Sobe vode kotao: prekidač ON i bar jedna soba (koja utječe na kotao) ima temperaturu. Inače vodi mjerač / krivulja.
      - name: "Sobe vode kotao"
        unique_id: sobe_vode
        icon: mdi:home-thermometer
        state: "{{{{ is_state('input_boolean.sobe_vode_kotao', 'on') and ({broj}) > 0 }}}}"
""")

# 7.12.: HA sam prepoznaje otvoren prozor iz senzora sobe (bedroom2 18,9 → 12,9 za 50 min, glava NIJE javila).
# Pad ≥ 0,6 K u ≤ 10 min → otvoren: soba ne vodi kotao, glava zatvori (5 °C). Najmanje 20 min, dalje dok soba pada
# (≥ 0,1 K u 5 min), najviše 60 min. Poništava script.soba_ponisti_prozor (događaj sobe_prozor_ponisti).
PROZOR_SENZOR = """  - trigger:
      - trigger: state
        entity_id: sensor.soba_@K@_temperatura
      - trigger: time_pattern
        minutes: "/1"
      - trigger: event
        event_type: sobe_prozor_ponisti
        event_data: {soba: "@K@"}
    action:
      - variables:
          ts: "{{ now().timestamp() | round(0) }}"
          t: "{{ states('sensor.soba_@K@_temperatura') | float(none) }}"
          ponisti: "{{ trigger.platform == 'event' }}"
          stari: >-
            {{ this.attributes.povijest if this is defined and this.attributes is defined
               and this.attributes.povijest is defined and this.attributes.povijest is list else [] }}
          novi: >-
            {% set n = namespace(v=[]) %}
            {% if not ponisti %}{% for p in stari %}{% if ts - p[0] <= 900 %}{% set n.v = n.v + [p] %}{% endif %}{% endfor %}
            {% if t is not none and trigger.platform == 'state' %}{% set n.v = n.v + [[ts, t]] %}{% endif %}{% endif %}
            {{ n.v }}
          mx10: >-
            {% set m = namespace(v=t) %}
            {% for p in novi %}{% if ts - p[0] <= 600 and (m.v is none or p[1] > m.v) %}{% set m.v = p[1] %}{% endif %}{% endfor %}
            {{ m.v }}
          mx5: >-
            {% set m = namespace(v=t) %}
            {% for p in novi %}{% if ts - p[0] <= 300 and (m.v is none or p[1] > m.v) %}{% set m.v = p[1] %}{% endif %}{% endfor %}
            {{ m.v }}
          bilo: "{{ this is defined and this.state == 'on' }}"
          od: "{{ this.attributes.od | float(0) if bilo and this.attributes.od is defined else 0 }}"
          otvoren: >-
            {% if ponisti or t is none %}false
            {% elif not bilo %}{{ (mx10 is not none and mx10 - t >= 0.6) or (@MODEL@ and is_state('input_boolean.model_upravlja', 'on')
                                  and state_attr('sensor.model_soba_@K@', 'prozor') == true) }}
            {% elif ts - od > 3600 %}false
            {% elif ts - od < 1200 %}true
            {% else %}{{ mx5 is not none and mx5 - t >= 0.1 }}{% endif %}
    binary_sensor:
      - name: "Soba @N@ prozor (senzor)"
        unique_id: soba_@K@_prozor_senzor
        device_class: window
        state: "{{ otvoren }}"
        attributes:
          povijest: "{{ novi }}"
          od: "{{ (od if bilo else ts) if otvoren else none }}"
          pad_10min: "{{ (mx10 - t) | round(2) if mx10 is not none and t is not none else none }}"
"""
for k, n, *_ in SOBE:
    # 13.12.: prozor iz modela samo u sobama s glavom (kuhinja/kupaona bez glave: replay 4.–13.12. previše lažnih)
    w(PROZOR_SENZOR.replace("@K@", k).replace("@N@", n).replace("@MODEL@", "false" if k in ("kuhinja", "kupaona") else "true"))

# ---------- automatike ----------
w("automation:\n")
w("""  # 7.12.: zapis HA detekcije prozora iz senzora sobe
  - id: sobe_prozor_senzor_zapis
    alias: "Sobe: zapis otvorenog prozora (senzor sobe)"
    mode: queued
    trigger:
      - trigger: state
        entity_id:
""" + "".join(f"          - binary_sensor.soba_{k}_prozor_senzor\n" for k, *_ in SOBE) + """        from: ["on", "off"]
        to: ["on", "off"]
    action:
      - action: logbook.log
        data:
          name: "Sobe"
          message: >-
            {% set k = trigger.entity_id.split('.')[1] | replace('soba_', '') | replace('_prozor_senzor', '') %}
            {{ k }}: {{ 'otvoren prozor (senzor, pad ' ~ state_attr(trigger.entity_id, 'pad_10min') ~ ' K / 10 min) → soba ne vodi kotao, glava zatvorena'
               if trigger.to_state.state == 'on' else 'prozor (senzor) gotovo – soba ' ~ states('sensor.soba_' ~ k ~ '_temperatura') ~ ' °C' }}
""")
# glave postavi
trig_e = [f"binary_sensor.soba_{k}_trazi_toplinu" for k, *_ in SOBE] + [f"sensor.soba_{k}_zadana" for k, *_ in SOBE] + \
         [f"climate.soba_{k}" for k, *_ in SOBE] + [f"input_boolean.soba_{k}_zadrzi" for k, *_ in SOBE] + \
         [f"binary_sensor.soba_{k}_prozor_senzor" for k, *_ in SOBE]
w("""  # Postavlja zadanu svake glave prema načinu rada. Šalje samo kad se razlikuje (baterija).
  - id: sobe_glave_postavi
    alias: "Sobe: postavi glave"
    mode: queued
    max: 3
    trigger:
      - trigger: state
        entity_id:
""")
for e in trig_e + ["input_select.sobe_glave_nacin", "binary_sensor.pumpa_radi"]:
    w(f"          - {e}\n")
w("""      - trigger: time_pattern
        minutes: "/10"
      - trigger: homeassistant
        event: start
    condition:
      - condition: not
        conditions:
          - condition: state
            entity_id: input_select.sobe_glave_nacin
            state: "HA ne dira glave"
    action:
      - variables:
          onoff: "{{ is_state('input_select.sobe_glave_nacin', 'On/off (HA)') }}"
          pumpa: "{{ is_state('binary_sensor.pumpa_radi', 'on') }}"
          trazi_ikoja: >-
""")
w("            {{ " + " or ".join(f"is_state('binary_sensor.soba_{k}_trazi_toplinu', 'on')" for k, *_ in SOBE) + " }}\n")
w("      - variables:\n          glave: >-\n            {% set L = namespace(v=[]) %}\n")
for k, n, g, *_ in SOBE:
    for x in g:
        w(f"            {{% set L.v = L.v + [{{'e': 'climate.{x}', 'k': '{k}'}}] %}}\n")
w("""            {{ L.v }}
      - repeat:
          for_each: "{{ glave }}"
          sequence:
            - variables:
                e: "{{ repeat.item.e }}"
                k: "{{ repeat.item.k }}"
                trazi: "{{ is_state('binary_sensor.soba_' ~ k ~ '_trazi_toplinu', 'on') }}"
                iskljucena: "{{ is_state('climate.soba_' ~ k, 'off') }}"
                cilj: >-
                  {% if pumpa and not trazi_ikoja and k == 'kupaona' and onoff %}""" + str(OTVORI) + """
                  {% elif iskljucena %}""" + str(ZATVORI) + """
                  {# 7.12.: HA iz senzora vidi otvoren prozor → glava zatvori #}
                  {% elif is_state('binary_sensor.soba_' ~ k ~ '_prozor_senzor', 'on') %}""" + str(ZATVORI) + """
                  {# zadržavanje zadnje glave: dok pumpa vrti 30 (otvoreno); kad stane 5 (zatvori) – 1 min kasnije zadrži = off
                     i glava dobije zadanu; ostaje zatvorena jer je soba unutar njene histereze #}
                  {% elif not onoff and is_state('input_boolean.soba_' ~ k ~ '_zadrzi', 'on') %}{{ """ + str(OTVORI) + """ if pumpa else """ + str(ZATVORI) + """ }}
                  {% elif not onoff %}{{ states('sensor.soba_' ~ k ~ '_zadana') | float(21) }}
                  {% elif trazi %}""" + str(OTVORI) + """
                  {# 3.12. (korisnik, protiv šuma): kad je zadnja soba sita, glava ostaje otvorena dok pumpa vrti
                     (plamen se gasi, pa naknadni rad) – zatvara se tek kad pumpa stane. Ako druge sobe još griju,
                     sita glava se zatvara odmah (voda teče kroz ostale otvorene radijatore). #}
                  {% elif pumpa and not trazi_ikoja and state_attr(e, 'temperature') | float(0) >= """ + str(OTVORI) + """ %}""" + str(OTVORI) + """
                  {% else %}""" + str(ZATVORI) + """{% endif %}
            - if:
                - condition: template
                  value_template: >-
                    {{ states(e) not in ['unavailable', 'unknown']
                       and (state_attr(e, 'temperature') | float(-1) - cilj | float) | abs > 0.05 }}
              then:
                - action: climate.set_temperature
                  target:
                    entity_id: "{{ e }}"
                  data:
                    temperature: "{{ cilj }}"
                - delay: "00:00:02"
""")

# 3.12. (korisnik, protiv šuma): zadnja glava drži otvoreno dok pumpa ne stane
sobe_lista = "[" + ", ".join("{'k': '%s', 'g': [%s]}" % (k, ", ".join(f"'climate.{x}'" for x in g)) for k, n, g, *_ in SOBE) + "]"
w("""  # Način „Glave same”: glava sama zatvara na zadanoj. Kad je to ZADNJA soba koja grije (nijedna druga ne traži), HA je
  # na zadana − 0,1 °C prebaci na 30 °C (ostaje otvorena), soba prestaje tražiti → plamen se gasi → naknadni rad pumpe →
  # kad pumpa stane, zadrži = off → glava natrag na zadanu → sama zatvori (pumpa stoji, nema šuma).
  # Prekid zadržavanja: pumpa stala, druga soba traži, soba pala ispod zadana − 0,4, način/sobe_vode_kotao promijenjeni, > 30 min.
  - id: sobe_zadnja_glava
    alias: "Sobe: zadnja glava otvorena do kraja naknadnog rada"
    mode: queued
    max: 5
    trigger:
      - trigger: state
        entity_id:
""" + "".join(f"          - sensor.soba_{k}_temperatura\n          - binary_sensor.soba_{k}_trazi_toplinu\n" for k, *_ in SOBE) + """          - binary_sensor.pumpa_radi
          - input_select.sobe_glave_nacin
          - binary_sensor.sobe_vode_kotao
      - trigger: time_pattern
        minutes: "/1"
      - trigger: homeassistant
        event: start
    action:
      - variables:
          gs: "{{ is_state('input_select.sobe_glave_nacin', 'Glave same (zadana)') and is_state('binary_sensor.sobe_vode_kotao', 'on') }}"
          pumpa: "{{ is_state('binary_sensor.pumpa_radi', 'on') }}"
          pumpa_stoji_1min: >-
            {% set p = states.binary_sensor.pumpa_radi %}
            {{ p is not none and p.state == 'off' and (now() - p.last_changed).total_seconds() >= 60 }}
          sobe: "{{ """ + sobe_lista + """ }}"
      - repeat:
          for_each: "{{ sobe }}"
          sequence:
            - variables:
                k: "{{ repeat.item.k }}"
                z: "{{ states('sensor.soba_' ~ repeat.item.k ~ '_zadana') | float(none) }}"
                t: "{{ states('sensor.soba_' ~ repeat.item.k ~ '_temperatura') | float(none) }}"
                drzi: "{{ is_state('input_boolean.soba_' ~ repeat.item.k ~ '_zadrzi', 'on') }}"
                drzi_min: >-
                  {% set s = states['input_boolean.soba_' ~ repeat.item.k ~ '_zadrzi'] %}
                  {{ ((now() - s.last_changed).total_seconds() / 60) | round(1) if s is not none else 0 }}
                trazi_min: >-
                  {% set s = states['binary_sensor.soba_' ~ repeat.item.k ~ '_trazi_toplinu'] %}
                  {{ ((now() - s.last_changed).total_seconds() / 60) | round(1) if s is not none and s.state == 'on' else 0 }}
                moja_grije: "{{ expand(repeat.item.g) | selectattr('attributes.hvac_action', 'eq', 'heating') | list | count > 0 }}"
                druge: >-
                  {{ sobe | rejectattr('k', 'eq', repeat.item.k) | map(attribute='k')
                     | map('regex_replace', '^(.*)$', 'binary_sensor.soba_\\\\1_trazi_toplinu') | select('is_state', 'on') | list | count > 0 }}
            - choose:
                - conditions:
                    - condition: template
                      value_template: >-
                        {{ drzi and (not gs or pumpa_stoji_1min or druge or drzi_min > 30
                           or (t is not none and z is not none and t < z - 0.4)) }}
                  sequence:
                    - action: input_boolean.turn_off
                      target:
                        entity_id: "input_boolean.soba_{{ k }}_zadrzi"
                    - action: logbook.log
                      data:
                        name: "Sobe"
                        message: >-
                          {{ k }}: kraj zadržavanja glave ({{ 'pumpa stala' if not pumpa else 'druga soba traži' if druge
                          else 'soba pala' if (t is not none and z is not none and t < z - 0.4) else 'isteklo / način' }}) → glava na zadanu
                - conditions:
                    - condition: template
                      value_template: >-
                        {# 7.12.: bez uvjeta trazi ≥ 10 min i razmaka 20 min bedroom2 (17,9 / 18) se vrtio u krug svake 2–3 min:
                           glava heating → traži → pumpa → odmah zadrži → pumpa stane → glava heating … #}
                        {{ not drzi and gs and pumpa and not druge and moja_grije
                           and trazi_min >= 10 and drzi_min >= 20
                           and t is not none and z is not none and t >= z - 0.1 }}
                  sequence:
                    - action: input_boolean.turn_on
                      target:
                        entity_id: "input_boolean.soba_{{ k }}_zadrzi"
                    - action: logbook.log
                      data:
                        name: "Sobe"
                        message: "{{ k }}: zadnja glava – drži otvoreno (30 °C) dok pumpa ne stane (soba {{ t }} / zadana {{ z }})"

""")

# 13.12. (korisnik, test šuma): glava ne ide ispod tihe otvorenosti, a blizu zadane pritvara (umjesto samo 100 / 0 %)
glave_otv = "[" + ", ".join("{'g': '%s', 'k': '%s'}" % (x, k) for k, n, g, *_ in SOBE for x in g) + "]"
w("""  # Test 13.12.: samo bedroom1 otvoren → tiho 40 %, šumi 35 %; bedroom1 + kupaona → tiho 30 %, šumi 25 %.
  # Dok glava grije: otvorenost = najmanja tiha (sobe_otvorenost_min, 45) + (100 − min) × manjak / 0,5 K, zaokruženo na 10 naviše
  # (manjak ≥ 0,5 K → 100 %). Glava novu otvorenost izvrši tek kad joj se PROMIJENI zadana → HA je na 10 s stavi na 30 °C
  # (30 je izuzet iz „glava okrenuta rukom”, glava i dalje grije), pa natrag. Najviše 1× / 10 min po glavi i samo za pomak ≥ 20 %
  # (baterija). Glava koja ne grije dobije 100 % (bez pomaka motora) → idući start uvijek kreće otvorena do kraja.
  - id: sobe_glave_otvorenost
    alias: "Sobe: otvorenost glava (protiv šuma)"
    mode: single
    max_exceeded: silent
    trigger:
      - trigger: time_pattern
        minutes: "/5"
    condition:
      - condition: state
        entity_id: input_boolean.sobe_otvorenost_auto
        state: "on"
      - condition: state
        entity_id: input_select.sobe_glave_nacin
        state: "Glave same (zadana)"
    action:
      - variables:
          mn: "{{ states('input_number.sobe_otvorenost_min') | float(45) }}"
          glave: "{{ """ + glave_otv + """ }}"
      - repeat:
          for_each: "{{ glave }}"
          sequence:
            - variables:
                e: "{{ 'climate.' ~ repeat.item.g }}"
                n: "{{ 'number.' ~ repeat.item.g ~ '_heating_valve_position' }}"
                k: "{{ repeat.item.k }}"
                ima: "{{ states(e) not in ['unavailable', 'unknown'] and states(n) not in ['unavailable', 'unknown'] }}"
                grije: "{{ state_attr(e, 'hvac_action') == 'heating' }}"
                cur: "{{ states(n) | float(100) }}"
                z: "{{ states('sensor.soba_' ~ k ~ '_zadana') | float(none) }}"
                t: "{{ states('sensor.soba_' ~ k ~ '_temperatura') | float(none) }}"
                min_od: >-
                  {% set s = states[n] %}{{ ((now() - s.last_changed).total_seconds() / 60) | round(1) if s is not none else 999 }}
                cilj: >-
                  {% if z is none or t is none %}100
                  {% else %}{% set d = [[(z - t) / 0.5, 0] | max, 1] | min %}
                  {{ [((mn + (100 - mn) * d) / 10) | round(0, 'ceil') * 10, 100] | min | int }}{% endif %}
            - choose:
                # glava ne grije → 100 % (motor se ne pomiče; vrijedi za idući start)
                - conditions: "{{ ima and not grije and cur < 100 }}"
                  sequence:
                    - action: number.set_value
                      target:
                        entity_id: "{{ n }}"
                      data:
                        value: 100
                # glava grije, ne drži je „zadnja glava” (30 °C), pomak ≥ 20 % (ili natrag na 100), razmak ≥ 10 min
                - conditions: >-
                    {{ ima and grije and not is_state('input_boolean.soba_' ~ k ~ '_zadrzi', 'on')
                       and state_attr(e, 'temperature') | float(0) < """ + str(OTVORI) + """
                       and ((cilj - cur) | abs >= 20 or (cilj == 100 and cur < 100))
                       and min_od >= 10 }}
                  sequence:
                    - action: number.set_value
                      target:
                        entity_id: "{{ n }}"
                      data:
                        value: "{{ cilj }}"
                    - delay: "00:00:02"
                    - action: climate.set_temperature
                      target:
                        entity_id: "{{ e }}"
                      data:
                        temperature: """ + str(OTVORI) + """
                    - delay: "00:00:10"
                    - action: climate.set_temperature
                      target:
                        entity_id: "{{ e }}"
                      data:
                        temperature: "{{ states('sensor.soba_' ~ k ~ '_zadana') | float(21) }}"
                    - action: logbook.log
                      data:
                        name: "Sobe"
                        message: "{{ repeat.item.g }}: otvorenost {{ cur | int }} → {{ cilj }} % (soba {{ t }} / zadana {{ z }})"
                    - delay: "00:00:03"

""")

# 3.12.: glava zapne u „prozor otvoren” i nakon zatvaranja prozora → pusti je kad se soba počne grijati
w("""  # Glava je 20 min u „prozor otvoren” → zapamti temperaturu sobe; čim soba naraste za 0,3 K (prozor zatvoren, soba
  # se vraća) a glava još drži prozor → poništi (script.soba_ponisti_prozor). Najkasnije nakon 30 min pusti svejedno.
  - id: sobe_prozor_pusti
    alias: "Sobe: pusti glavu nakon zatvorenog prozora"
    mode: parallel
    trigger:
""")
for k, *_ in SOBE:
    w(f"""      - trigger: state
        entity_id: binary_sensor.soba_{k}_prozor_otvoren
        to: "on"
        for: "00:20:00"
        variables: {{k: "{k}"}}
""")
w("""    action:
      - variables:
          t0: "{{ states('sensor.soba_' ~ k ~ '_temperatura') | float(none) }}"
      - condition: "{{ t0 is not none }}"
      - wait_template: >-
          {{ is_state('binary_sensor.soba_' ~ k ~ '_prozor_otvoren', 'off')
             or states('sensor.soba_' ~ k ~ '_temperatura') | float(-99) >= t0 + 0.3 }}
        # 6.12.: bedroom2 3,5 h zaglavljen (ventil zatvoren → soba ne može narasti) → najdulje 30 min ukupno, pa pusti.
        # Ako je prozor stvarno još otvoren, soba opet naglo pada i glava ga sama ponovno prepozna.
        timeout: "00:10:00"
        continue_on_timeout: true
      - condition: "{{ is_state('binary_sensor.soba_' ~ k ~ '_prozor_otvoren', 'on') }}"
      - action: script.soba_ponisti_prozor
        data:
          soba: "{{ k }}"
          razlog: >-
            {{ 'soba se grije (' ~ t0 ~ ' → ' ~ states('sensor.soba_' ~ k ~ '_temperatura') ~ ' °C)' if wait.completed
               else '30 min bez porasta – pušteno (' ~ t0 ~ ' → ' ~ states('sensor.soba_' ~ k ~ '_temperatura') ~ ' °C)' }}

""")

# 3.12.: prikaz u aplikaciji – plamen/sat na kartici sobe prati „soba traži toplinu”
w("""  # Grijač termostata sobe je samo prikaz: uključen dok soba traži toplinu (glava grije), inače isključen.
  - id: sobe_termostat_prikaz
    alias: "Sobe: termostat sobe pokazuje grije/miruje kao glava"
    mode: queued
    max: 10
    trigger:
      - trigger: state
        entity_id:
""" + "".join(f"          - binary_sensor.soba_{k}_trazi_toplinu\n          - input_boolean.soba_{k}_grijac\n" for k, *_ in SOBE) + """      - trigger: time_pattern
        minutes: "/5"
      - trigger: homeassistant
        event: start
    action:
      - repeat:
          for_each: """ + repr([k for k, *_ in SOBE]) + """
          sequence:
            - variables:
                treba: "{{ is_state('binary_sensor.soba_' ~ repeat.item ~ '_trazi_toplinu', 'on') }}"
                g: "input_boolean.soba_{{ repeat.item }}_grijac"
            - if: "{{ states(g) in ['on', 'off'] and (states(g) == 'on') != treba }}"
              then:
                - action: "input_boolean.turn_{{ 'on' if treba else 'off' }}"
                  target: {entity_id: "{{ g }}"}

""")

# privremena iz okretanja glave
glave_svih =[(x, k, n) for k, n, g, *_ in SOBE for x in g]
w("""  # Netko je okrenuo glavu rukom (ili u aplikaciji uz pravo) → to postaje privremena zadana sobe (do promjene rasporeda).
  - id: sobe_glava_rucno
    alias: "Sobe: glava okrenuta rukom → privremena zadana"
    mode: queued
    trigger:
""")
for x, k, n in glave_svih:
    w(f"""      - trigger: state
        entity_id: climate.{x}
        attribute: temperature
        variables:
          k: "{k}"
""")
w("""    condition:
      - condition: template
        value_template: >-
          {{ trigger.to_state.attributes.temperature is number
             and trigger.from_state.attributes.temperature is number
             and trigger.to_state.context.parent_id is none
             and """ + smije("trigger.to_state.context") + """
             and trigger.to_state.attributes.temperature not in [""" + f"{OTVORI}, {ZATVORI}" + """]
             and (trigger.to_state.attributes.temperature - states('sensor.soba_' ~ k ~ '_zadana') | float(-99)) | abs > 0.05
             and not is_state('input_select.sobe_glave_nacin', 'HA ne dira glave') }}
    action:
      - action: script.soba_privremena
        data:
          soba: "{{ k }}"
          minuta: 0
          temp: "{{ trigger.to_state.attributes.temperature }}"
      - action: logbook.log
        data:
          name: "Sobe"
          message: "{{ k }}: glava okrenuta → privremena zadana {{ trigger.to_state.attributes.temperature }} °C (do promjene rasporeda)"
""")

# termostat sobe <-> zadana
w("""  # Termostat sobe (aplikacija) uvijek pokazuje zadanu sobe; kad ga korisnik (s pravom) okrene → privremena zadana.
  - id: sobe_termostat_uskladi
    alias: "Sobe: termostat sobe ↔ zadana"
    mode: queued
    max: 20
    trigger:
""")
for k, *_ in SOBE:
    w(f"""      - trigger: state
        entity_id: climate.soba_{k}
        attribute: temperature
        id: korisnik
        variables: {{k: "{k}"}}
      - trigger: state
        entity_id: sensor.soba_{k}_zadana
        id: zadana
        variables: {{k: "{k}"}}
""")
w("""      - trigger: homeassistant
        event: start
        id: sve
        variables: {k: ""}
      - trigger: time_pattern
        minutes: "/5"
        id: sve
        variables: {k: ""}
    action:
      - choose:
          - conditions:
              - condition: trigger
                id: korisnik
              - condition: template
                value_template: >-
                  {{ trigger.to_state.context.user_id is not none
                     and """ + smije("trigger.to_state.context") + """
                     and trigger.to_state.attributes.temperature is number
                     and (trigger.to_state.attributes.temperature - states('sensor.soba_' ~ k ~ '_zadana') | float(-99)) | abs > 0.05 }}
            sequence:
              - action: script.soba_privremena
                data:
                  soba: "{{ k }}"
                  minuta: 0
                  temp: "{{ trigger.to_state.attributes.temperature }}"
              - action: logbook.log
                data:
                  name: "Sobe"
                  message: "{{ k }}: u aplikaciji postavljeno {{ trigger.to_state.attributes.temperature }} °C (do promjene rasporeda)"
          - conditions:
              - condition: trigger
                id: [zadana, sve]
            sequence:
              - repeat:
                  for_each: >-
                    {{ [k] if k != '' else """ + repr([k for k, *_ in SOBE]) + """ }}
                  sequence:
                    - variables:
                        z: "{{ states('sensor.soba_' ~ repeat.item ~ '_zadana') | float(none) }}"
                    - if:
                        - condition: template
                          value_template: >-
                            {{ z is not none and states('climate.soba_' ~ repeat.item) not in ['unavailable', 'unknown']
                               and (state_attr('climate.soba_' ~ repeat.item, 'temperature') | float(-1) - z) | abs > 0.05 }}
                      then:
                        - action: climate.set_temperature
                          target: {entity_id: "climate.soba_{{ repeat.item }}"}
                          data: {temperature: "{{ z }}"}
""")

# kraj privremene
w(f"""  # Privremena zadana: „do promjene rasporeda” završava na prijelazu dan/noć te sobe (kupaona i u večer);
  # vremenski ograničena (1 h / 3 h) završava u svoje vrijeme.
  - id: sobe_privremena_kraj
    alias: "Sobe: kraj privremenih zadanih"
    mode: queued
    trigger:
""")
for k, *_ in SOBE:
    w(f"""      - trigger: state
        entity_id: binary_sensor.soba_{k}_dan
        from: ["on", "off"]
        to: ["on", "off"]
        variables: {{k: "{k}"}}
""")
w(f"""      - trigger: time
        at: input_datetime.ot_kupaona_vecer_od
        variables: {{k: "kupaona"}}
      - trigger: time_pattern
        minutes: "/1"
        id: vrijeme
        variables: {{k: ""}}
    action:
      - variables:
          gotove: >-
            {{% set L = namespace(v=[]) %}}
            {{% for s in {[k for k, *_ in SOBE]!r} %}}
              {{% set d = states('input_datetime.soba_' ~ s ~ '_privremena_do') | as_datetime(none) %}}
              {{% set vremenska = d is not none and d.year > 2001 %}}
              {{% if is_state('input_boolean.soba_' ~ s ~ '_privremena_aktivna', 'on') %}}
                {{% if trigger.id == 'vrijeme' and vremenska and d | as_local <= now() %}}{{% set L.v = L.v + [s] %}}
                {{% elif trigger.id != 'vrijeme' and s == k and not vremenska %}}{{% set L.v = L.v + [s] %}}{{% endif %}}
              {{% endif %}}
            {{% endfor %}}{{{{ L.v }}}}
      - repeat:
          for_each: "{{{{ gotove }}}}"
          sequence:
            - action: script.soba_privremena
              data: {{soba: "{{{{ repeat.item }}}}", minuta: -1}}
""")

# način kuće: auto nitko doma
w("""  # Nitko doma: kad su SVI ukućani s mobitelom (person.* s lokacijom) 20 min izvan kuće → „Nitko doma”;
  # čim se netko vrati → „Doma” (Odmor se ne dira). Radi samo uz kuca_auto_nitko_doma.
  - id: kuca_nitko_doma_auto
    alias: "Kuća: automatski Nitko doma / Doma"
    trigger:
      - trigger: template
        value_template: >-
          {% set p = states.person | rejectattr('state', 'in', ['unknown', 'unavailable']) | list %}
          {{ p | length > 0 and p | selectattr('state', 'eq', 'home') | list | length == 0 }}
        for: "00:20:00"
        id: otisli
      - trigger: template
        value_template: "{{ states.person | selectattr('state', 'eq', 'home') | list | length > 0 }}"
        id: doma
    condition:
      - condition: state
        entity_id: input_boolean.kuca_auto_nitko_doma
        state: "on"
    action:
      - choose:
          - conditions:
              - condition: trigger
                id: otisli
              - condition: state
                entity_id: input_select.kuca_nacin
                state: "Doma"
            sequence:
              - action: input_select.select_option
                target: {entity_id: input_select.kuca_nacin}
                data: {option: "Nitko doma"}
              - action: logbook.log
                data: {name: "Kuća", message: "Nitko nije doma 20 min → Nitko doma"}
          - conditions:
              - condition: trigger
                id: doma
              - condition: state
                entity_id: input_select.kuca_nacin
                state: "Nitko doma"
            sequence:
              - action: input_select.select_option
                target: {entity_id: input_select.kuca_nacin}
                data: {option: "Doma"}
              - action: logbook.log
                data: {name: "Kuća", message: "Netko je doma → Doma"}

  # Način „Glave same”: glava regulira po temperaturi SENZORA sobe (ne svojoj uz radijator). Temperatura senzora (+ korekcija)
  # šalje se u glavu (Z2M: number.<glava>_external_temperature_input – ime PROVJERITI nakon uparivanja; na glavi izvor
  # temperature = external). Šalje se samo kad se razlikuje ≥ 0,2 K ili svakih 30 min (baterija glave).
  - id: sobe_glave_vanjska_temp
    alias: "Sobe: temperatura senzora → glava"
    mode: queued
    max: 5
    trigger:
      - trigger: state
        entity_id:
""" + "".join(f"          - sensor.{s}_temperature\n" for k, n, g, s, *_ in SOBE) + """      - trigger: time_pattern
        minutes: "/30"
        id: osvjezi
      - trigger: homeassistant
        event: start
        id: osvjezi
    condition:
      # 3.12.: i u „On/off (HA)” – glava tada pokazuje pravu temperaturu sobe (i ne vidi lažni „prozor” uz radijator)
      - condition: not
        conditions:
          - condition: state
            entity_id: input_select.sobe_glave_nacin
            state: "HA ne dira glave"
    action:
      - variables:
          parovi: >-
            {% set L = namespace(v=[]) %}
""" + "".join(f"            {{% set L.v = L.v + [{{'n': 'number.{x}_external_temperature_input', 's': 'sensor.{s}_temperature', 'k': '{k}'}}] %}}\n"
              for k, n, g, s, *_ in SOBE for x in g) + """            {{ L.v }}
      - repeat:
          for_each: "{{ parovi }}"
          sequence:
            - variables:
                t: >-
                  {% set s = states(repeat.item.s) | float(none) %}
                  {{ (s + states('input_number.soba_' ~ repeat.item.k ~ '_korekcija') | float(0)) | round(1) if s is not none else none }}
            - if:
                - condition: template
                  value_template: >-
                    {{ t is not none and states(repeat.item.n) not in ['unavailable', 'unknown']
                       and (states(repeat.item.n) | float(-99) - t | float) | abs >= (0.05 if trigger.id == 'osvjezi' else 0.1) }}
              then:
                - action: number.set_value
                  target: {entity_id: "{{ repeat.item.n }}"}
                  data: {value: "{{ t }}"}
                - delay: "00:00:02"

  # Dnevna provjera uređaja soba (18:00): prazne baterije i uređaji koji se ne javljaju → obavijest admin.
  - id: sobe_provjera_uredaja
    alias: "Sobe: dnevna provjera glava i senzora"
    trigger:
      - trigger: time
        at: "18:00:00"
    action:
      - variables:
          slabe: >-
            {% set L = namespace(v=[]) %}
            {% for s in states.sensor | selectattr('entity_id', 'search', '^sensor\\\\.(glava|senzor)_.*_battery$') %}
              {% if s.state | is_number and s.state | float < 20 %}{% set L.v = L.v + [s.name ~ ' ' ~ s.state ~ ' %'] %}{% endif %}
            {% endfor %}{{ L.v }}
          nema: >-
            {% set L = namespace(v=[]) %}
            {% for s in states.climate | selectattr('entity_id', 'search', '^climate\\\\.glava_') %}
              {% if s.state in ['unavailable', 'unknown'] %}{% set L.v = L.v + [s.name] %}{% endif %}
            {% endfor %}
            {% for s in states.sensor | selectattr('entity_id', 'search', '^sensor\\\\.senzor_.*_temperature$') %}
              {% if s.state in ['unavailable', 'unknown'] %}{% set L.v = L.v + [s.name] %}{% endif %}
            {% endfor %}{{ L.v }}
      - if: "{{ slabe | length > 0 or nema | length > 0 }}"
        then:
          - action: notify.mobile_app_your_phone
            data:
              title: "Grijanje – uređaji u sobama"
              message: >-
                {{ ('Baterija: ' ~ slabe | join(', ') ~ '. ') if slabe else '' }}{{ ('Ne javlja se: ' ~ nema | join(', ') ~ '.') if nema else '' }}
""")

open(sys.argv[1], "w", encoding="utf-8").write("".join(o).replace("BROJ", broj))
print("napisano", sys.argv[1])
