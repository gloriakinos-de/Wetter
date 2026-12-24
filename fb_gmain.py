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

items, now_t, dev_opts = [], {}, []
for dev in ET.fromstring(dev_xml).findall("device"):
    hkr = dev.find("hkr")
    if hkr is None: continue
    name = (dev.findtext("name") or "Thermostat").strip(); ain = (dev.attrib.get("identifier") or "").strip(); dev_opts.append((ain, name))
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
    opt_r = "".join(f"<option value='{html.escape(a)}'>{html.escape(n)}</option>" for a, n in dev_opts if a)
    opt_t = "<option value='AUS'>AUS (Frostschutz)</option>" + "".join(f"<option value='{v:.1f}'{' selected' if v==20.0 else ''}>{f1(v)} &deg;C</option>" for v in [x/2.0 for x in range(21, 48)])
    open("site/gmain_steuerung.html", "w", encoding="utf-8").write(
        "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Gmain Heizung steuern</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}"
        ".card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#9a3412;margin:0 0 10px 0;font-size:18px}"
        "label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}"
        "button.send{width:100%;margin-top:14px;padding:11px;background:#ea580c;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send:disabled{background:#94a3b8}#msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body>"
        "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
        f"<div class='card'><h2>FRITZ!Box Gmain Sollwert einstellen</h2><label for='ain'>Raum / Thermostat</label><select id='ain'>{opt_r}</select>"
        f"<label for='temp'>Zieltemperatur</label><select id='temp'>{opt_t}</select>"
        "<button class='send' id='btn' onclick='sendCmd()'>Sollwert an FRITZ!Box senden</button><div id='msg'></div></div>"
        "<div class='card' style='background:#f8fafc'><label for='tok'>Ger&auml;te-Token (wird automatisch vom Cockpit &uuml;bernommen)</label><input type='password' id='tok' placeholder='github_pat_... hier einfuegen' onchange='saveTok()'></div>"
        "<script>const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';function saveTok(){localStorage.setItem('gh_wetter_pat',tokEl.value.trim());}"
        "async function sendCmd(){saveTok();const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');"
        "if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte zuerst unten den Token eintragen.';return;}"
        "const u=window.location.hostname.split('.')[0],rp=window.location.pathname.split('/')[1]||'Wetter',"
        "apiUrl=window.location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_gmain_thermostat.yml','dispatches'].join('/');"
        "btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Sende Befehl an FRITZ!Box Gmain...';"
        "try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},"
        "body:JSON.stringify({ref:'main',inputs:{ain:document.getElementById('ain').value,zieltemperatur:document.getElementById('temp').value}})});"
        "if(r.status===204){msg.style.color='#15803d';msg.textContent='Befehl angenommen! Startseite aktualisiert sich in 25 Sekunden...';setTimeout(()=>{window.location.href='index.html';},25000);}"
        "else{const txt=await r.text();msg.style.color='#b91c1c';msg.textContent='Fehler ('+r.status+'): '+txt.slice(0,120);btn.disabled=false;}"
        "}catch(e){msg.style.color='#b91c1c';msg.textContent='Netzwerkfehler: '+e;btn.disabled=false;}}</script></body></html>"
    )
    box = f"<!--FB_GMAIN_START--><div class='fb-gmain-therm' style='background:#fff7ed;border:1px solid #fdba74;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#7c2d12'><div style='display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:#9a3412;margin-bottom:4px'><a href='gmain_heizung_vergleich.html' target='_blank' style='text-decoration:none;color:#9a3412'><b>FRITZ!Box Heizung &amp; Thermostate</b> &bull; Stand {now_s}</a><a href='gmain_steuerung.html' target='_blank' style='text-decoration:none;background:#ea580c;color:#fff;padding:2px 8px;border-radius:4px;font-weight:600'>Sollwert &auml;ndern</a></div><a href='gmain_heizung_vergleich.html' target='_blank' style='display:block;text-decoration:none;color:inherit'>{''.join(items)}</a></div><!--FB_GMAIN_END-->"
    open("site/.fb_gmain_box.html", "w", encoding="utf-8").write(box)
    if os.path.exists("site/index.html"):
        idx = re.sub(r"<!--FB_GMAIN_START-->.*?<!--FB_GMAIN_END-->\s*|<div class='fb-gmain-therm'.*?</a></div>\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
        parts = idx.split("<h2>Bayerisch Gmain</h2>", 1)
        if len(parts) == 2:
            sec = re.sub(r"(<a class='netatmo-live'[^>]*>.*?</a>)", r"\1\n      " + box, parts[1], count=1, flags=re.S) if "class='netatmo-live'" in parts[1] else ("\n      " + box + parts[1])
            idx = parts[0] + "<h2>Bayerisch Gmain</h2>" + sec
        open("site/index.html", "w", encoding="utf-8").write(idx)
    print(f"FRITZ!Box Gmain OK ({len(items)} Thermostate).")