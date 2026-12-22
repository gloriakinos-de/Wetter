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

# 1. DWD-PV-Prognose fuer heute aus site/mosmix_s_driedorf.html sichern
if os.path.exists("site/mosmix_s_driedorf.html"):
    try:
        m_pv = re.search(r"Heute ca\. <b>([\d,]+) kWh</b>", open("site/mosmix_s_driedorf.html", "r", encoding="utf-8").read())
        if m_pv:
            pv_fc = float(m_pv.group(1).replace(",", "."))
            if pv_fc > float(hist.setdefault(today_k, {}).get("fc", 0)):
                hist[today_k]["fc"] = pv_fc
    except Exception:
        pass

# 2. Ueber Headless-Browser SAML-Token holen und E3/DC Status + Historie abfragen
h_web = "my." + "e3dc." + "com"
h_api = "e3dc." + "e3dc." + "com"
jwt_token = None
spa_hits = {}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(locale="de-DE")
    page = ctx.new_page()

    def on_response(resp):
        if h_api in resp.url and resp.status == 200:
            try:
                if "json" in resp.headers.get("content-type", ""):
                    spa_hits[resp.url] = resp.json()
            except Exception:
                pass

    page.on("response", on_response)
    page.goto(f"https://{h_web}", wait_until="networkidle", timeout=45000)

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
                jwt_token = qs["token"][0]
                break
        page.wait_for_timeout(1000)

    page.goto(f'https://{h_web}/storages/{SERIAL}', wait_until='networkidle', timeout=30000)
    page.wait_for_timeout(5000)
    browser.close()

if not jwt_token:
    print("E3/DC SAML-Token nicht erhalten.")
    raise SystemExit(0)

def get_e3dc(ep):
    req = urllib.request.Request(ep, headers={"Authorization": f"Bearer {jwt_token}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

print('SPA-URLs:', list(spa_hits.keys()))
status = get_e3dc(f'https://{h_api}/storages/{SERIAL}/status')

soc = status.get("SOC")
pv_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_PV_S1", "POWER_PV_S2", "POWER_PV_S3"])
house_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_C_L1", "POWER_C_L2", "POWER_C_L3"])
grid_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_ROOTLM_L1", "POWER_ROOTLM_L2", "POWER_ROOTLM_L3"])
bat_w = sum(float(status.get(k, 0) or 0) for k in ["POWER_BAT_1", "POWER_BAT_2", "POWER_BAT_3"])

# Energie-Integration (kWh) seit letztem Lauf fortschreiben
rec = hist.setdefault(today_k, {"ist": 0.0, "bezug": 0.0, "einsp": 0.0, "haus": 0.0})
now_ts = int(now_dt.timestamp())
last_ts = rec.get("last_ts")
if last_ts and 60 <= (now_ts - last_ts) <= 7200:
    dt_h = (now_ts - last_ts) / 3600.0
    rec["ist"] = round(float(rec.get("ist", 0.0)) + max(0.0, pv_w) / 1000.0 * dt_h, 2)
    rec["haus"] = round(float(rec.get("haus", 0.0)) + max(0.0, house_w) / 1000.0 * dt_h, 2)
    if grid_w >= 0:
        rec["bezug"] = round(float(rec.get("bezug", 0.0)) + grid_w / 1000.0 * dt_h, 2)
    else:
        rec["einsp"] = round(float(rec.get("einsp", 0.0)) + abs(grid_w) / 1000.0 * dt_h, 2)
rec["last_ts"] = now_ts

# Zusaetzlich pruefen, ob die API direkte Tagessummen (db/history/charts) anbietet
for hist_ep in [
    f"https://{h_api}/storages/{SERIAL}/charts?span=day&date={today_k}",
    f"https://{h_api}/storages/{SERIAL}/db?span=day&date={today_k}",
    f"https://{h_api}/storages/{SERIAL}/history?span=day&date={today_k}"
]:
    try:
        hd = get_e3dc(hist_ep)
        print("E3/DC History-Endpoint gefunden:", hist_ep, json.dumps(hd)[:250])
    except Exception:
        pass

hist = {k: hist[k] for k in sorted(hist.keys())[-30:]}
json.dump(hist, open(HIST_FILE, "w", encoding="utf-8"))

# 3. Gelbe E3/DC-Live-Box unter Driedorf in site/index.html einbauen
ist_td = f"{f1(rec.get('ist'))} kWh" if rec.get("ist") is not None else "0,0 kWh"
fc_td = f"{f1(rec.get('fc'))} kWh" if rec.get("fc") is not None else "-"
bez_td = f"{f1(rec.get('bezug', 0))} kWh"
ein_td = f"{f1(rec.get('einsp', 0))} kWh"
grid_txt = f"Netz: <b>{int(round(grid_w))} W</b>"
bat_txt = f"Laden {int(round(bat_w))} W" if bat_w > 20 else (f"Entladen {abs(int(round(bat_w)))} W" if bat_w < -20 else "Standby")

e3dc_box = (
    f"<a class='e3dc-live' href='e3dc_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#fefce8;border:1px solid #fde047;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#713f12'>"
    f"<div style='font-size:11.5px;color:#854d0e;margin-bottom:3px'><b>E3/DC Hauskraftwerk</b> &bull; Speicher: <b>{int(soc) if soc is not None else '-'} %</b> ({bat_txt}) &bull; Stand {now_dt.strftime('%H:%M')} Uhr</div>"
    f"<div>PV: <b>{int(round(pv_w))} W</b> &bull; Haus: <b>{int(round(house_w))} W</b> &bull; {grid_txt}</div>"
    f"<div style='margin-top:2px;font-size:12.5px'>Heute PV: <b>{ist_td}</b> (Prognose: {fc_td}) &bull; Bezug: <b>{bez_td}</b> &bull; Einsp.: <b>{ein_td}</b></div></a>"
)

if os.path.exists("site/index.html"):
    idx = open("site/index.html", "r", encoding="utf-8").read()
    idx = re.sub(r"<a class='e3dc-live'.*?</a>\s*", "", idx)
    if "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + e3dc_box, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

# 4. Vergleichstabelle site/e3dc_vergleich.html schreiben
rows_html = []
for dk in sorted(hist.keys(), reverse=True):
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
    rows_html.append(
        f"<tr><td style='text-align:left;font-weight:600'>{dt_s}</td>"
        f"<td>{f1(fc_v)}</td><td><b>{f1(ist_v)}</b></td><td>{diff_s}</td>"
        f"<td>{f1(r.get('bezug'))}</td><td>{f1(r.get('einsp'))}</td><td>{f1(r.get('haus'))}</td></tr>"
    )

v_html = (
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>E3/DC PV-Vergleich &amp; Netzbilanz</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:920px}"
    "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
    "th{background:#854d0e;color:#fff;padding:7px 9px;text-align:right}td{padding:6px 9px;text-align:right;border-bottom:1px solid #e2e8f0}"
    "tr:nth-child(even){background:#f8fafc}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    f"<h2>E3/DC PV-Prognose vs. Ist-Ertrag &amp; Netzbilanz (kWh)</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Abgerufen: <b>{now_dt.strftime('%d.%m.%Y %H:%M Uhr')}</b> (Anlage: 13,75 kWp / Faktor 0,82)</div>"
    "<table><thead><tr><th style='text-align:left'>Tag</th><th>Prognose (kWh)</th><th>PV-Ist (kWh)</th><th>Differenz</th><th>Netzbezug (kWh)</th><th>Einspeisung (kWh)</th><th>Verbrauch (kWh)</th></tr></thead>"
    f"<tbody>{''.join(rows_html)}</tbody></table></body></html>"
)
open("site/e3dc_vergleich.html", "w", encoding="utf-8").write(v_html)
print(f"E3/DC Live & Vergleich OK (SOC {soc}%, PV {int(round(pv_w))}W).")