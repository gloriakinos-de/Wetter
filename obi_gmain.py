import os, re, json, asyncio, aiohttp, html, urllib.request, urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
ENV_RTOK = os.environ.get("OBI_REFRESH_TOKEN", "").strip()
RTOK = ENV_RTOK
TCACHE = "site/.obi_token.json"

if os.path.exists(TCACHE):
    try:
        c = json.load(open(TCACHE, "r", encoding="utf-8"))
        if c.get("refresh_token") and c.get("orig_rtok") == ENV_RTOK:
            RTOK = c["refresh_token"].strip()
    except Exception:
        pass

if not RTOK:
    print("OBI_REFRESH_TOKEN fehlt - ueberspringe OBI Energy Tracker.")
    raise SystemExit(0)

os.makedirs("site", exist_ok=True)
now_dt = datetime.now(TZ)
now_s = now_dt.strftime("%d.%m.%Y %H:%M Uhr")
today_k = now_dt.strftime("%Y-%m-%d")
now_ts = int(now_dt.timestamp())
f_de = lambda v, d=2: "-" if v is None else f"{round(float(v), d):.{d}f}".replace(".", ",")

def refresh_obi_token():
    h = ".".join(["auth", "obi", "com"])
    p = "/".join(["", "auth", "realms", "energy-tracker-clients", "protocol", "openid-connect", "token"])
    body = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "client_id": "home-assistant-user",
        "refresh_token": RTOK
    }).encode("utf-8")
    req = urllib.request.Request(f"https://{h}{p}", data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=25) as r:
        tok = json.loads(r.read().decode("utf-8"))
    if tok.get("refresh_token"):
        json.dump({"refresh_token": tok["refresh_token"], "orig_rtok": ENV_RTOK}, open(TCACHE, "w", encoding="utf-8"))
    return tok["access_token"]

async def fetch_obi(access_token):
    from obi_energy_tracker import ObiEnergyTrackerApi, Measure, static_token_provider
    async with aiohttp.ClientSession() as session:
        api = ObiEnergyTrackerApi(session=session, token_provider=static_token_provider(access_token))
        print("OBI-METHODS:", [m for m in dir(api) if not m.startswith("_")])
        bridges = await api.async_get_bridges()
        out = []
        t_from = now_dt - timedelta(hours=3)
        m_fn = next((getattr(api, m) for m in dir(api) if "measure" in m or "reading" in m or "series" in m), None)
        for br in bridges:
            devs = getattr(br, "devices", []) or []
            if not devs:
                continue
            d_ids = [d.id for d in devs]
            meas = {}
            if m_fn:
                try:
                    meas = await m_fn(d_ids, start=t_from, end=now_dt, measures=(Measure.ENERGY, Measure.NEGATIVE_ENERGY))
                except TypeError:
                    meas = await m_fn(d_ids, t_from, now_dt, (Measure.ENERGY, Measure.NEGATIVE_ENERGY))
            for d in devs:
                s_map = meas.get(d.id, {}) if isinstance(meas, dict) else {}
                en_list = s_map.get(Measure.ENERGY) or []
                neg_list = s_map.get(Measure.NEGATIVE_ENERGY) or []
                en_wh = float(en_list[-1].value) if en_list else None
                neg_wh = float(neg_list[-1].value) if neg_list else 0.0
                out.append({
                    "id": d.id,
                    "name": getattr(d, "display_name", None) or "OBI Energy Tracker",
                    "online": getattr(d, "is_online", True),
                    "en_kwh": round(en_wh / 1000.0, 3) if en_wh is not None else None,
                    "neg_kwh": round(neg_wh / 1000.0, 3) if neg_wh else 0.0
                })
        return out

try:
    atok = refresh_obi_token()
    items = asyncio.run(fetch_obi(atok))
    print("OBI-DEVICES:", json.dumps(items)[:350])
except Exception as ex:
    print("OBI Energy Tracker Fehler:", ex)
    raise SystemExit(0)

if not items:
    print("OBI Energy Tracker: Keine Geraete gefunden.")
    raise SystemExit(0)

dev = items[0]
dname = dev["name"]
en_kwh = dev["en_kwh"]
neg_kwh = dev["neg_kwh"]

HF = "site/.obi_gmain_hist.json"
hist = json.load(open(HF, "r", encoding="utf-8")) if os.path.exists(HF) else {}
rec = hist.setdefault(today_k, {})

watt_est = None
if en_kwh is not None:
    if "start_kwh" not in rec:
        rec["start_kwh"] = en_kwh
    prev_kwh = rec.get("last_kwh")
    prev_ts = rec.get("last_ts")
    if prev_kwh is not None and prev_ts and 60 <= (now_ts - prev_ts) <= 14400:
        dkwh = max(0.0, en_kwh - float(prev_kwh))
        watt_est = round(dkwh * 1000.0 / ((now_ts - prev_ts) / 3600.0), 0)
    rec["last_kwh"] = en_kwh
    rec["last_ts"] = now_ts
    rec["kwh"] = round(max(0.0, en_kwh - float(rec["start_kwh"])), 2)
    if watt_est is not None:
        rec["max_w"] = round(max(float(rec.get("max_w", 0.0)), watt_est), 0)

hist = {k: hist[k] for k in sorted(hist.keys())[-30:]}
json.dump(hist, open(HF, "w", encoding="utf-8"))

rows = []
for dk in sorted(hist.keys(), reverse=True):
    ds = datetime.strptime(dk, "%Y-%m-%d").strftime("%a %d.%m.%Y")
    for a, b in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]:
        ds = ds.replace(a, b)
    r = hist[dk]
    rows.append(f"<tr><td style='text-align:left;font-weight:600'>{ds}</td><td><b>{f_de(r.get('kwh'), 2)} kWh</b></td><td>{f_de(r.get('last_kwh'), 1)} kWh</td><td>{f_de(r.get('max_w'), 0)} W</td></tr>")

open("site/obi_gmain_vergleich.html", "w", encoding="utf-8").write(
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Bayerisch Gmain Stromzaehler</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:760px}"
    "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
    "th{background:#0f766e;color:#fff;padding:7px 8px;text-align:right}td{padding:6px 8px;text-align:right;border-bottom:1px solid #e2e8f0}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    f"<h2>{html.escape(dname)}: Tagesverbrauch &amp; Z&auml;hlerstand</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Stand: <b>{now_s}</b></div>"
    f"<table><thead><tr><th style='text-align:left'>Tag</th><th>Verbrauch</th><th>Z&auml;hlerstand</th><th>&Oslash;-Spitze</th></tr></thead><tbody>{''.join(rows)}</tbody></table></body></html>"
)

w_part = f" &bull; &Oslash; <b>{int(watt_est)} W</b>" if watt_est is not None else ""
neg_part = f" &bull; Einspeisung: <b>{f_de(neg_kwh, 1)} kWh</b>" if neg_kwh > 0 else ""
obi_box = (
    f"<a class='obi-gmain' href='obi_gmain_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#f0fdfa;border:1px solid #5eead4;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#134e4a'>"
    f"<div style='font-size:11.5px;color:#0f766e;margin-bottom:3px'><b>{html.escape(dname)}</b> &bull; Stand {now_s}</div>"
    f"<div>Heute: <b>{f_de(rec.get('kwh', 0), 2)} kWh</b>{w_part} &bull; Z&auml;hler: <b>{f_de(en_kwh, 1)} kWh</b>{neg_part}</div></a>"
)
open("site/.obi_gmain_box.html", "w", encoding="utf-8").write(obi_box)

if os.path.exists("site/index.html"):
    idx = re.sub(r"<a class='obi-gmain'.*?</a>\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if re.search(r"(<!--FB_GMAIN_START-->.*?<!--FB_GMAIN_END-->|<(?:div|a) class='fb-gmain-therm'.*?</(?:div|a)>)", idx, flags=re.S):
        idx = re.sub(r"(<!--FB_GMAIN_START-->.*?<!--FB_GMAIN_END-->|<(?:div|a) class='fb-gmain-therm'.*?</(?:div|a)>)", r"\1\n      " + obi_box, idx, count=1, flags=re.S)
    elif "<h2>Bayerisch Gmain</h2>" in idx:
        idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + obi_box, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)
print(f"OBI Energy Tracker OK (Zaehler {f_de(en_kwh, 1)} kWh, heute {f_de(rec.get('kwh', 0), 2)} kWh).")