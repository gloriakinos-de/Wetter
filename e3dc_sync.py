import os, json, re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from e3dc import E3DC

TZ = ZoneInfo("Europe/Berlin")
USER = os.environ.get("E3DC_USER", "").strip()
PASS = os.environ.get("E3DC_PASS", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "S10-702027010257").strip()
if not SERIAL.startswith("S10-"):
    SERIAL = "S10-" + SERIAL

if not (USER and PASS):
    print("E3DC Secrets fehlen.")
    raise SystemExit(0)

def f1(v, d=1):
    if v is None: return "-"
    return f"{round(float(v), d):.{d}f}".replace(".", ",")

os.makedirs("site", exist_ok=True)
HIST_FILE = "site/.e3dc_hist.json"
hist = json.load(open(HIST_FILE, "r", encoding="utf-8")) if os.path.exists(HIST_FILE) else {}
now_dt = datetime.now(TZ)
today_k = now_dt.strftime("%Y-%m-%d")

if os.path.exists("site/mosmix_s_driedorf.html"):
    m_pv = re.search(r"Heute ca\. <b>([\d,]+) kWh</b>", open("site/mosmix_s_driedorf.html", "r", encoding="utf-8").read())
    if m_pv:
        pv_fc = float(m_pv.group(1).replace(",", "."))
        if pv_fc > float(hist.setdefault(today_k, {}).get("fc", 0)):
            hist[today_k]["fc"] = pv_fc

try:
    conn = E3DC(E3DC.CONNECT_WEB, username=USER, password=PASS, serialNumber=SERIAL, isPasswordMd5=False)
    live = conn.poll(keepAlive=False)
except Exception as e:
    print("E3DC Verbindungsfehler:", e)
    raise SystemExit(0)

soc = live.get("stateOfCharge")
pv_w = live.get("production", {}).get("solar", 0)
grid_w = live.get("production", {}).get("grid", 0)

for d_back in range(7):
    day_dt = (now_dt - timedelta(days=d_back)).replace(hour=0, minute=0, second=0, microsecond=0)
    dk = day_dt.strftime("%Y-%m-%d")
    try:
        db = conn.get_db_data(startTimestamp=day_dt, timespan="DAY")
        if isinstance(db, dict):
            row = db["data"][0] if (isinstance(db.get("data"), list) and db["data"]) else db
            if "solarProduction" in row:
                r = hist.setdefault(dk, {})
                r["ist"] = round(float(row.get("solarProduction", 0)) / 1000.0, 2)
                r["bezug"] = round(float(row.get("gridConsumption", 0)) / 1000.0, 2)
                r["einsp"] = round(float(row.get("gridFeedIn", 0)) / 1000.0, 2)
                r["haus"] = round(float(row.get("houseConsumption", 0)) / 1000.0, 2)
    except Exception:
        pass

hist = {k: hist[k] for k in sorted(hist.keys())[-30:]}
json.dump(hist, open(HIST_FILE, "w", encoding="utf-8"))

td_rec = hist.get(today_k, {})
ist_td = f"{f1(td_rec.get('ist'))} kWh" if td_rec.get("ist") is not None else "-"
fc_td = f"{f1(td_rec.get('fc'))} kWh" if td_rec.get("fc") is not None else "-"
grid_txt = f"Bezug {int(grid_w)} W" if grid_w >= 0 else f"Einspeisung {abs(int(grid_w))} W"

e3dc_box = (
    f"<a class='e3dc-live' href='e3dc_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#fefce8;border:1px solid #fde047;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#713f12'>"
    f"<div style='font-size:11.5px;color:#854d0e;margin-bottom:3px'><b>E3/DC Hauskraftwerk</b> &bull; Speicher: <b>{int(soc) if soc is not None else '-'} %</b></div>"
    f"<div>PV aktuell: <b>{int(pv_w)} W</b> &bull; Heute Ist: <b>{ist_td}</b> (Prognose: {fc_td}) &bull; {grid_txt}</div></a>"
)

if os.path.exists("site/index.html"):
    idx = open("site/index.html", "r", encoding="utf-8").read()
    idx = re.sub(r"<a class='e3dc-live'.*?</a>\s*", "", idx)
    if "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + e3dc_box, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

rows_html = []
for dk in sorted(hist.keys(), reverse=True):
    r = hist[dk]
    dt_s = datetime.strptime(dk, "%Y-%m-%d").strftime("%d.%m.%Y")
    fc_v, ist_v = r.get("fc"), r.get("ist")
    diff_s = "-"
    if fc_v is not None and ist_v is not None:
        dv = round(float(ist_v) - float(fc_v), 1)
        col = "#15803d" if dv >= 0 else "#b91c1c"
        diff_s = f"<span style='color:{col};font-weight:700'>{'+' if dv>0 else ''}{f1(dv)} kWh</span>"
    rows_html.append(f"<tr><td style='text-align:left;font-weight:600'>{dt_s}</td><td>{f1(fc_v)}</td><td><b>{f1(ist_v)}</b></td><td>{diff_s}</td><td>{f1(r.get('bezug'))}</td><td>{f1(r.get('einsp'))}</td><td>{f1(r.get('haus'))}</td></tr>")

v_html = (
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>E3/DC PV-Vergleich</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:920px}"
    "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
    "th{background:#854d0e;color:#fff;padding:7px 9px;text-align:right}td{padding:6px 9px;text-align:right;border-bottom:1px solid #e2e8f0}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    f"<h2>E3/DC PV-Prognose vs. Ist-Ertrag &amp; Netzbilanz (kWh)</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Abgerufen: <b>{now_dt.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>"
    "<table><thead><tr><th style='text-align:left'>Tag</th><th>Prognose (kWh)</th><th>PV-Ist (kWh)</th><th>Differenz</th><th>Netzbezug (kWh)</th><th>Einspeisung (kWh)</th><th>Verbrauch (kWh)</th></tr></thead>"
    f"<tbody>{''.join(rows_html)}</tbody></table></body></html>"
)
open("site/e3dc_vergleich.html", "w", encoding="utf-8").write(v_html)
print("E3/DC OK!")