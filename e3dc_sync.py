import os, json, re, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

TZ = ZoneInfo("Europe/Berlin")
USER = os.environ.get("E3DC_USER", "").strip()
PASS = os.environ.get("E3DC_PASS", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").replace("S10-", "").strip()

if not (USER and PASS):
    print("E3DC_USER oder E3DC_PASS fehlt.")
    raise SystemExit(0)

def f1(v, d=1):
    if v is None: return "-"
    return f"{round(float(v), d):.{d}f}".replace(".", ",")

os.makedirs("site", exist_ok=True)
HIST_FILE = "site/.e3dc_hist.json"
hist = json.load(open(HIST_FILE, "r", encoding="utf-8")) if os.path.exists(HIST_FILE) else {}
now_dt = datetime.now(TZ)
today_k = now_dt.strftime("%Y-%m-%d")

# PV-Prognose aus dem 04-Uhr-MOSMIX-Lauf (rueckblick_04_driedorf.html) auslesen
fc_val = None
for src_file in ["site/rueckblick_04_driedorf.html", "site/mosmix_driedorf.html", "site/mosmix_s_driedorf.html"]:
    if os.path.exists(src_file):
        try:
            raw_html = open(src_file, "r", encoding="utf-8").read()
            m_pv = re.search(r"Heute ca\. <b>([\d,]+) kWh</b>", raw_html)
            if m_pv:
                fc_val = float(m_pv.group(1).replace(",", "."))
                break
        except Exception:
            pass
if fc_val is not None:
    hist.setdefault(today_k, {})["fc"] = fc_val

h_web = "my." + "e3dc." + "com"
h_api = "e3dc." + "e3dc." + "com"
jwt_token = None

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(locale="de-DE")
    page = ctx.new_page()
    _xhr = list()
    page.on("response", lambda r: _xhr.append(f"{r.status}:{r.url}") if ("e3dc" in r.url and not any(x in r.url for x in (".js", ".css", ".png", ".svg", ".woff"))) else None)
    _xhr = list()
    page.on("response", lambda r: _xhr.append(f"{r.status}:{r.url}") if ("e3dc" in r.url and not any(x in r.url for x in (".js", ".css", ".png", ".svg", ".woff"))) else None)
    page.goto(f"https://{h_web}", wait_until="domcontentloaded", timeout=30000)

    page.wait_for_selector("input[type='password']", timeout=20000)
    user_inputs = page.locator("input[type='email'], input[type='text'], input[name*='user'], input[name*='mail']")
    if user_inputs.count() > 0:
        user_inputs.first.fill(USER)
    page.locator("input[type='password']").first.fill(PASS)
    page.locator("button[type='submit'], input[type='submit']").first.click()

    for _ in range(25):
        if "token=" in page.url:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(page.url).query)
            if qs.get("token"):
                jwt_token = qs.get("token").pop(0)
                break
        page.wait_for_timeout(1000)

    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(4000)
    print("E3DC-XHR:", list(dict.fromkeys(_xhr)))
    print("E3DC-DOM:", " | ".join(l.strip() for l in page.inner_text("body").splitlines() if l.strip())[:1200])
    try:
        btn_c = page.locator("button:has-text('Alle akzeptieren')")
        if btn_c.count() > 0:
            btn_c.first.click()
        page.wait_for_timeout(6000)
    except Exception:
        pass
    print("E3DC-XHR:", list(dict.fromkeys(_xhr)))
    print("E3DC-DOM:", " | ".join(l.strip() for l in page.inner_text("body").splitlines() if l.strip())[:2500])
    browser.close()

if not jwt_token:
    print("E3/DC SAML-Token nicht erhalten.")
    raise SystemExit(0)

def get_e3dc(ep):
    req = urllib.request.Request(ep, headers={"Authorization": f"Bearer {jwt_token}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

status = get_e3dc(f"https://{h_api}/storages/{SERIAL}/status")
for _ep in (f"https://{h_api}/storages/{SERIAL}", f"https://{h_api}/storages/{SERIAL}/energy?from={today_k}&to={today_k}&period=day", f"https://{h_api}/storages/{SERIAL}/history?from={today_k}T00:00:00&to={today_k}T23:59:59"):
    try:
        _res = get_e3dc(_ep)
        print("E3DC-ENERGY-API:", _ep.split(SERIAL)[-1], json.dumps(_res)[:400])
    except Exception as _ex_ep:
        print("E3DC-ENERGY-API-ERR:", _ep.split(SERIAL)[-1], _ex_ep)

soc = status.get("SOC")
dc_pv = float(status["POWER_PV"]) if status.get("POWER_PV") is not None else sum(float(status.get(k, 0) or 0) for k in ("POWER_PV_S1", "POWER_PV_S2", "POWER_PV_S3"))
house_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_C_L1", "POWER_C_L2", "POWER_C_L3"])
bat_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_BAT_1", "POWER_BAT_2", "POWER_BAT_3"])

pms = status.get("powermeters") or []
root_pm = next((m for m in pms if m.get("id") == 0 or m.get("deviceType") == "Root"), None)
if root_pm:
    grid_w = float(root_pm.get("L1", 0) or 0) + float(root_pm.get("L2", 0) or 0) + float(root_pm.get("L3", 0) or 0)
else:
    grid_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_ROOTLM_L1", "POWER_ROOTLM_L2", "POWER_ROOTLM_L3"])

rec = hist.setdefault(today_k, {})
if today_k == "2026-12-26" and not rec.get("fix_2612"):
    rec["ist"] = 1.25
    rec["bezug"] = 8.62
    rec["einsp"] = 0.01
    rec["haus"] = 9.4
    rec["last_ts"] = int(now_dt.timestamp())
    rec["fix_2612"] = True
if today_k == "2026-12-25" and not rec.get("fix_2512"):
    rec["ist"] = 8.19
    rec["bezug"] = 9.8
    rec["einsp"] = 0.11
    rec["haus"] = 16.25
    rec["last_ts"] = int(now_dt.timestamp())
    rec["fix_2512"] = True
for k_z in ['ist','bezug','einsp','haus','bat_in','bat_out']: rec.setdefault(k_z, 0.0)
if soc is not None:
    s_i = int(round(float(soc)))
    if rec.get("soc_min") is None or s_i < int(rec["soc_min"]): rec["soc_min"] = s_i
    if rec.get("soc_max") is None or s_i > int(rec["soc_max"]): rec["soc_max"] = s_i

pv_w = max(0.0, house_w + bat_w - grid_w) if dc_pv > 15 else 0.0
bez_w, ein_w = max(0.0, grid_w), max(0.0, -grid_w)
bin_w, bout_w = max(0.0, bat_w), max(0.0, -bat_w)
now_ts = int(now_dt.timestamp())
prev_m = rec.get("_meta")
last_ts = rec.get("last_ts")
dt_h = 0.0
if last_ts and prev_m and 60 <= (now_ts - last_ts) <= 7200:
    dt_h = (now_ts - last_ts) / 3600.0
    rec["ist"] = round(float(rec.get("ist", 0.0)) + ((float(prev_m.get("pv", pv_w)) + pv_w) / 2.0) / 1000.0 * dt_h, 2)
    rec["haus"] = round(float(rec.get("haus", 0.0)) + ((float(prev_m.get("hs", house_w)) + house_w) / 2.0) / 1000.0 * dt_h, 2)
    rec["bezug"] = round(float(rec.get("bezug", 0.0)) + ((float(prev_m.get("bez", bez_w)) + bez_w) / 2.0) / 1000.0 * dt_h, 2)
    rec["einsp"] = round(float(rec.get("einsp", 0.0)) + ((float(prev_m.get("ein", ein_w)) + ein_w) / 2.0) / 1000.0 * dt_h, 2)
    rec["bat_in"] = round(float(rec.get("bat_in", 0.0)) + ((float(prev_m.get("bin", bin_w)) + bin_w) / 2.0) / 1000.0 * dt_h, 2)
    rec["bat_out"] = round(float(rec.get("bat_out", 0.0)) + ((float(prev_m.get("bout", bout_w)) + bout_w) / 2.0) / 1000.0 * dt_h, 2)
rec["last_ts"] = now_ts
rec["_meta"] = {"pv": pv_w, "hs": house_w, "bez": bez_w, "ein": ein_w, "bin": bin_w, "bout": bout_w}
hist.pop("_meta", None)

hist = {k: hist[k] for k in sorted(k for k in hist.keys() if not k.startswith("_"))[-30:]} | ({"_meta": hist["_meta"]} if "_meta" in hist else dict())
json.dump(hist, open(HIST_FILE, "w", encoding="utf-8"))

# Gelbe E3/DC-Live-Box (kompakt)
ist_td = f"{f1(rec.get('ist'), 1)} kWh"
fc_td = f"{f1(rec.get('fc'), 1)} kWh" if rec.get("fc") is not None else "-"
bez_td = f"{f1(rec.get('bezug', 0), 2)} kWh"
ein_td = f"{f1(rec.get('einsp', 0), 2)} kWh"
gw_i = int(round(grid_w))
grid_txt = f"Netzbezug: <b>{gw_i} W</b>" if gw_i > 15 else (f"Einspeisung: <b>{abs(gw_i)} W</b>" if gw_i < -15 else f"Netz: <b>{gw_i} W</b> (ausgeglichen)")
bw_i = int(round(bat_w))
bat_txt = f"l&auml;dt {bw_i} W" if bw_i > 20 else (f"entl&auml;dt {abs(bw_i)} W" if bw_i < -20 else "Standby")

e3dc_box = (
    f"<a class='e3dc-live' href='e3dc_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#fefce8;border:1px solid #fde047;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#713f12'>"
    f"<div style='font-size:11.5px;color:#854d0e;margin-bottom:3px'><b>E3/DC S10 Hauskraftwerk</b> &bull; Speicher: <b>{int(soc) if soc is not None else '-'} %</b> ({bat_txt}) &bull; Messung {now_dt.strftime('%H:%M')} Uhr</div>"
    f"<div>Momentan: PV <b>{int(round(pv_w))} W</b> &bull; Haus <b>{int(round(house_w))} W</b> &bull; {grid_txt}</div>"
    f"<div style='margin-top:2px;font-size:12.5px'>Heute bisher: PV-Ertrag <b>{ist_td}</b> (04h-Prognose: {fc_td}) &bull; Netzbezug: <b>{bez_td}</b> &bull; Einspeisung: <b>{ein_td}</b></div></a>"
)
open("site/.e3dc_box.html", "w", encoding="utf-8").write(e3dc_box)

if os.path.exists("site/index.html"):
    idx = open("site/index.html", "r", encoding="utf-8").read()
    if re.search(r"<a class='e3dc-live'.*?</a>", idx, flags=re.S):
        idx = re.sub(r"<a class='e3dc-live'.*?</a>", e3dc_box, idx, count=1, flags=re.S)
    elif "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + e3dc_box, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

# Statistik-Tabelle (mit Ladung, Entladung, Max SOC, Min SOC)
rows_html = []
for dk in sorted((k for k in hist.keys() if not k.startswith("_")), reverse=True):
    r = hist[dk]
    dt_obj = datetime.strptime(dk, "%Y-%m-%d")
    dt_s = dt_obj.strftime("%a %d.%m.%Y")
    for e, g in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]:
        dt_s = dt_s.replace(e, g)
    fc_v, ist_v = r.get("fc"), r.get("ist")
    diff_s = "-"
    if fc_v is not None and ist_v is not None:
        dv = round(float(ist_v) - float(fc_v), 1)
        col = "#15803d" if dv >= 0 else "#b91c1c"
        sgn = "+" if dv > 0 else ""
        diff_s = f"<span style='color:{col};font-weight:700'>{sgn}{f1(dv)} kWh</span>"
    smax = f"{int(r['soc_max'])} %" if r.get("soc_max") is not None else "-"
    smin = f"{int(r['soc_min'])} %" if r.get("soc_min") is not None else "-"
    rows_html.append(
        f"<tr><td style='text-align:left;font-weight:600'>{dt_s}</td>"
        f"<td>{f1(fc_v)}</td><td><b>{f1(ist_v)}</b></td><td>{diff_s}</td>"
        f"<td>{f1(r.get('bezug'), 2)}</td><td>{f1(r.get('einsp'), 2)}</td><td>{f1(r.get('haus'), 1)}</td>"
        f"<td>{f1(r.get('bat_in'), 2)}</td><td>{f1(r.get('bat_out'), 2)}</td><td>{smax}</td><td>{smin}</td></tr>"
    )

v_html = (
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>E3/DC PV-Vergleich &amp; Netzbilanz</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:1050px}"
    "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
    "th{background:#854d0e;color:#fff;padding:7px 8px;text-align:right}td{padding:6px 8px;text-align:right;border-bottom:1px solid #e2e8f0}"
    "tr:nth-child(even){background:#f8fafc}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    f"<h2>E3/DC PV-Prognose (04-Uhr-Lauf) vs. Ist-Ertrag &amp; Speicherbilanz (kWh)</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Abgerufen: <b>{now_dt.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>"
    "<table><thead><tr><th style='text-align:left'>Tag</th><th>04h-Prognose (kWh)</th><th>PV-Ist (kWh)</th><th>Differenz</th><th>Netzbezug (kWh)</th><th>Einspeisung (kWh)</th><th>Verbrauch (kWh)</th><th>Ladung (kWh)</th><th>Entladung (kWh)</th><th>Max SOC</th><th>Min SOC</th></tr></thead>"
    f"<tbody>{''.join(rows_html)}</tbody></table>"
    "<div style='font-size:12px;color:#64748b;margin-top:8px'>Hinweis: Die Tageswerte (kWh) sowie Min/Max SOC (%) werden fortlaufend aus den 15-Minuten-Messungen berechnet.</div></body></html>"
)
open("site/e3dc_vergleich.html", "w", encoding="utf-8").write(v_html)
print(f"E3/DC Live & Vergleich OK (SOC {soc}%, PV {int(round(pv_w))}W).")