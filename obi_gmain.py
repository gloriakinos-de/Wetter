import os, re, json, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
OBI_USER = os.environ.get("OBI_USER", "").strip()
OBI_PASS = os.environ.get("OBI_PASS", "").strip()
if not (OBI_USER and OBI_PASS):
    print("OBI Secrets fehlen - ueberspringe OBI Energy Checker.")
    raise SystemExit(0)

BASE = "https://" + "px1" + ".tuyaeu.com"

def post_form(url, data):
    b = urllib.parse.urlencode(data).encode("utf-8")
    r = urllib.request.Request(url, data=b, headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=25) as f:
        return json.loads(f.read().decode("utf-8"))

def post_json(url, payload):
    b = json.dumps(payload).encode("utf-8")
    r = urllib.request.Request(url, data=b, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=25) as f:
        return json.loads(f.read().decode("utf-8"))

f1 = lambda v, d=1: "-" if v is None else f"{round(float(v), d):.{d}f}".replace(".", ",")
os.makedirs("site", exist_ok=True)
now_dt = datetime.now(TZ)
now_s, today_k, now_ts = now_dt.strftime("%d.%m.%Y %H:%M Uhr"), now_dt.strftime("%Y-%m-%d"), int(now_dt.timestamp())

try:
    auth = post_form(f"{BASE}/homeassistant/auth.do", {
        "userName": OBI_USER,
        "password": OBI_PASS,
        "countryCode": "49",
        "bizType": "obismarthome",
        "from": "tuya"
    })
    tok = auth.get("access_token")
    if not tok:
        print("OBI Login Antwort:", json.dumps(auth)[:300])
        raise SystemExit(0)

    disc = post_json(f"{BASE}/homeassistant/skill", {
        "header": {"name": "Discovery", "namespace": "discovery", "payloadVersion": 1},
        "payload": {"accessToken": tok}
    })
    devs = disc.get("payload", {}).get("devices", [])
    print("OBI-DISCOVERY:", len(devs), json.dumps(devs)[:350])
    if not devs:
        raise SystemExit(0)

    dev = devs[0]
    did = dev.get("id")
    dname = (dev.get("name") or "OBI Energy Checker").strip()
    qry = post_json(f"{BASE}/homeassistant/skill", {
        "header": {"name": "QueryDevice", "namespace": "control", "payloadVersion": 1},
        "payload": {"accessToken": tok, "devId": did}
    })
    data = qry.get("payload", {}).get("data", {})
    if not data:
        data = dev.get("data", {})
    print("OBI-DATA:", json.dumps(data)[:350])
except Exception as ex:
    print("OBI Energy Checker Fehler:", ex)
    raise SystemExit(0)

# Werte auslesen (Tuya/OBI liefert Leistung meist in 0,1 W, Spannung in 0,1 V, Strom in mA)
is_on = bool(data.get("state", True))
raw_p = data.get("cur_power") or data.get("power")
raw_v = data.get("cur_voltage") or data.get("voltage")
raw_c = data.get("cur_current") or data.get("current")

watt = round(float(raw_p) / 10.0, 1) if raw_p is not None else 0.0
volt = round(float(raw_v) / 10.0, 1) if raw_v is not None else None
m_amp = int(round(float(raw_c))) if raw_c is not None else None

HF = "site/.obi_gmain_hist.json"
hist = json.load(open(HF, "r", encoding="utf-8")) if os.path.exists(HF) else {}
rec = hist.setdefault(today_k, {"kwh": 0.0, "max_w": 0.0})
last_ts = rec.get("last_ts")
if last_ts and 60 <= (now_ts - last_ts) <= 14400:
    dt_h = (now_ts - last_ts) / 3600.0
    rec["kwh"] = round(float(rec.get("kwh", 0.0)) + max(0.0, watt) / 1000.0 * dt_h, 3)
rec["max_w"] = round(max(float(rec.get("max_w", 0.0)), watt), 1)
rec["last_ts"] = now_ts
hist = {k: hist[k] for k in sorted(hist.keys())[-30:]}
json.dump(hist, open(HF, "w", encoding="utf-8"))

# Tages-Statistikseite site/obi_gmain_vergleich.html erzeugen
rows = []
for dk in sorted(hist.keys(), reverse=True):
    ds = datetime.strptime(dk, "%Y-%m-%d").strftime("%a %d.%m.%Y")
    for a, b in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]:
        ds = ds.replace(a, b)
    r = hist[dk]
    rows.append(f"<tr><td style='text-align:left;font-weight:600'>{ds}</td><td><b>{f1(r.get('kwh'), 2)} kWh</b></td><td>{f1(r.get('max_w'), 1)} W</td></tr>")

open("site/obi_gmain_vergleich.html", "w", encoding="utf-8").write(
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Bayerisch Gmain Stromverbrauch</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:720px}"
    "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
    "th{background:#0f766e;color:#fff;padding:7px 8px;text-align:right}td{padding:6px 8px;text-align:right;border-bottom:1px solid #e2e8f0}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    f"<h2>{html.escape(dname)}: Tagesverbrauch &amp; Spitzenlast</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Stand: <b>{now_s}</b></div>"
    f"<table><thead><tr><th style='text-align:left'>Tag</th><th>Verbrauch (kWh)</th><th>Max. Leistung (W)</th></tr></thead><tbody>{''.join(rows)}</tbody></table></body></html>"
)

st_txt = "<span style='color:#15803d;font-weight:700'>EIN</span>" if is_on else "<span style='color:#b91c1c;font-weight:700'>AUS</span>"
extra = []
if volt is not None: extra.append(f"{f1(volt, 1)} V")
if m_amp is not None: extra.append(f"{m_amp} mA")
ex_s = (" (" + " / ".join(extra) + ")") if extra else ""

obi_box = (
    f"<a class='obi-gmain' href='obi_gmain_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#f0fdfa;border:1px solid #5eead4;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#134e4a'>"
    f"<div style='font-size:11.5px;color:#0f766e;margin-bottom:3px'><b>{html.escape(dname)}</b> &bull; Status: {st_txt} &bull; Stand {now_s}</div>"
    f"<div>Momentan: <b>{f1(watt, 1)} W</b>{ex_s} &bull; Heute bisher: <b>{f1(rec.get('kwh', 0), 2)} kWh</b></div></a>"
)
open("site/.obi_gmain_box.html", "w", encoding="utf-8").write(obi_box)

if os.path.exists("site/index.html"):
    idx = re.sub(r"<a class='obi-gmain'.*?</a>\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if re.search(r"(<(?:div|a) class='fb-gmain-therm'.*?</(?:div|a)>)", idx, flags=re.S):
        idx = re.sub(r"(<(?:div|a) class='fb-gmain-therm'.*?</(?:div|a)>)", r"\1\n      " + obi_box, idx, count=1, flags=re.S)
    elif "<h2>Bayerisch Gmain</h2>" in idx:
        idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + obi_box, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)
print(f"OBI Energy Checker OK ({watt} W, heute {rec.get('kwh', 0)} kWh).")