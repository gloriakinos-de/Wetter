import os, re, json, ssl, hashlib, html, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
FB_URL = os.environ.get("FB_GMAIN_URL", "").strip().rstrip("/")
FB_USER = os.environ.get("FB_GMAIN_USER", "").strip()
FB_PASS = os.environ.get("FB_GMAIN_PASS", "").strip()
if not (FB_URL and FB_USER and FB_PASS): raise SystemExit(0)
if not FB_URL.startswith("http"): FB_URL = "https://" + FB_URL
CTX = ssl._create_unverified_context()

def req_fb(url, data=None):
    b = urllib.parse.urlencode(data).encode() if data else None
    r = urllib.request.Request(url, data=b, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=25, context=CTX) as f: return f.read().decode("utf-8", "ignore")

def fb_login():
    root = ET.fromstring(req_fb(f"{FB_URL}/login_sid.lua?version=2"))
    sid = (root.findtext("SID") or "").strip()
    if sid and sid != "0000000000000000": return sid
    chal = (root.findtext("Challenge") or "").strip()
    if chal.startswith("2$"):
        p = chal.split("$")
        h1 = hashlib.pbkdf2_hmac("sha256", FB_PASS.encode(), bytes.fromhex(p[2]), int(p[1]))
        h2 = hashlib.pbkdf2_hmac("sha256", h1, bytes.fromhex(p[4]), int(p[3]))
        resp = f"{p[4]}${h2.hex()}"
    else:
        resp = f"{chal}-{hashlib.md5(f'{chal}-{FB_PASS}'.encode('utf-16le')).hexdigest()}"
    sid2 = (ET.fromstring(req_fb(f"{FB_URL}/login_sid.lua?version=2", {"username": FB_USER, "response": resp})).findtext("SID") or "").strip()
    if not sid2 or sid2 == "0000000000000000": raise RuntimeError("FRITZ!Box Login fehlgeschlagen")
    return sid2

f1 = lambda v: "-" if v is None else f"{float(v):.1f}".replace(".", ",")
os.makedirs("site", exist_ok=True)
now_dt = datetime.now(TZ)
now_s, today_k = now_dt.strftime("%d.%m.%Y %H:%M Uhr"), now_dt.strftime("%Y-%m-%d")

try:
    sid = fb_login()
    try: dev_xml = req_fb(f"{FB_URL}/webservices/homeautoswitch.lua?switchcmd=getdevicelistinfos&sid={sid}")
    finally:
        try: req_fb(f"{FB_URL}/login_sid.lua?logout=1&sid={sid}")
        except Exception: pass
except Exception as ex:
    print("FRITZ!Box Gmain Fehler:", ex); raise SystemExit(0)

items, now_t = [], {}
for dev in ET.fromstring(dev_xml).findall("device"):
    hkr = dev.find("hkr")
    if hkr is None: continue
    name = (dev.findtext("name") or "Thermostat").strip()
    pres = (dev.findtext("present") or "1").strip() == "1"
    bat, ti_r, ts_r = dev.findtext("battery"), hkr.findtext("tist"), hkr.findtext("tsoll")
    t_ist = round(int(ti_r)/2.0, 1) if (ti_r and ti_r.isdigit() and int(ti_r) > 0) else None
    if t_ist is not None: now_t[name] = t_ist
    soll_s = "AUS" if ts_r=="253" else ("MAX" if ts_r=="254" else (f"{f1(int(ts_r)/2.0)} &deg;C" if (ts_r and ts_r.isdigit()) else "-"))
    ist_s = f"{f1(t_ist)} &deg;C" if (pres and t_ist is not None) else "offline"
    b_s = f" &bull; <span style='color:{'#b91c1c' if int(bat)<=20 else '#64748b'}'>Bat. {int(bat)}%</span>" if (bat and bat.isdigit()) else ""
    w_s = " &bull; <span style='color:#b91c1c;font-weight:700'>Fenster auf</span>" if (hkr.findtext("windowopenactiv") or "0")=="1" else ""
    items.append(f"<div style='display:flex;justify-content:space-between;align-items:center;padding:3px 0;border-top:1px solid #fed7aa'><span><b>{html.escape(name)}</b></span><span>Ist <b>{ist_s}</b> &bull; Soll {soll_s}{w_s}{b_s}</span></div>")

HF = "site/.fb_gmain_hist.json"
rh = json.load(open(HF, "r", encoding="utf-8")) if os.path.exists(HF) else {}
td = rh.setdefault(today_k, {})
for rk, rv in now_t.items():
    e = td.setdefault(rk, {"min": rv, "max": rv})
    e["min"], e["max"] = min(float(e["min"]), rv), max(float(e["max"]), rv)
rh = {k: rh[k] for k in sorted(rh.keys())[-30:]}
json.dump(rh, open(HF, "w", encoding="utf-8"))

names = list(dict.fromkeys([rn for dv in rh.values() for rn in dv.keys()]))
ths = "".join(f"<th>{html.escape(n)}<br><span style='font-weight:400;font-size:11px'>Tiefst / H&ouml;chst</span></th>" for n in names)
rows = []
for dk in sorted(rh.keys(), reverse=True):
    ds = datetime.strptime(dk, "%Y-%m-%d").strftime("%a %d.%m.%Y")
    for a, b in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]: ds = ds.replace(a, b)
    cs = "".join(f"<td><span style='color:#0369a1'>{f1(rh[dk][n]['min'])}&deg;</span> / <b style='color:#c2410c'>{f1(rh[dk][n]['max'])}&deg;</b></td>" if n in rh[dk] else "<td>-</td>" for n in names)
    rows.append(f"<tr><td style='text-align:left;font-weight:600'>{ds}</td>{cs}</tr>")

open("site/gmain_heizung_vergleich.html", "w", encoding="utf-8").write(f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Gmain Raumtemperaturen</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:980px}}h2{{color:#1e3a8a;margin:6px 0}}table{{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}}th{{background:#9a3412;color:#fff;padding:7px 8px;text-align:right}}td{{padding:6px 8px;text-align:right;border-bottom:1px solid #e2e8f0}}</style></head><body><div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div><h2>Bayerisch Gmain: Tagestiefst- &amp; Tagesh&ouml;chstwerte (&deg;C)</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Stand: <b>{now_s}</b></div><table><thead><tr><th style='text-align:left'>Tag</th>{ths}</tr></thead><tbody>{''.join(rows)}</tbody></table></body></html>")

if items:
    box = f"<a class='fb-gmain-therm' href='gmain_heizung_vergleich.html' target='_blank' style='display:block;text-decoration:none;background:#fff7ed;border:1px solid #fdba74;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#7c2d12'><div style='font-size:11.5px;color:#9a3412;margin-bottom:4px'><b>FRITZ!Box Heizung &amp; Thermostate</b> ({len(items)} R&auml;ume) &bull; Stand {now_s}</div>{''.join(items)}</a>"
    open("site/.fb_gmain_box.html", "w", encoding="utf-8").write(box)
    if os.path.exists("site/index.html"):
        idx = re.sub(r"<a class='fb-gmain-therm'.*?</a>\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
        idx = re.sub(r"(<a[^>]*netatmo_gmain\.html.*?</a>)", r"\1\n      " + box, idx, count=1, flags=re.S) if "netatmo_gmain.html" in idx else idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + box, 1)
        open("site/index.html", "w", encoding="utf-8").write(idx)
    print(f"FRITZ!Box Gmain OK ({len(items)} Thermostate).")