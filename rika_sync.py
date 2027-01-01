import os, re, json, urllib.request, urllib.parse, http.cookiejar
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
EMAIL, PASSW = os.environ.get("RIKA_EMAIL", "").strip(), os.environ.get("RIKA_PASSWORD", "").strip()
os.makedirs("site", exist_ok=True)
CACHE_BOX = "site/.rika_box.html"

def inject_box(h):
    if not h or not os.path.exists("site/index.html"): return
    idx = re.sub(r"<div class='rika-box'.*?</div>\s*<!-- /RIKA_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<h2>Driedorf" in idx:
        open("site/index.html", "w", encoding="utf-8").write(re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S))

if not (EMAIL and PASSW):
    if os.path.exists(CACHE_BOX): inject_box(open(CACHE_BOX, "r", encoding="utf-8").read().replace("Uhr)</span>", "Uhr &ndash; Zwischenstand)</span>", 1))
    print("RIKA: Secrets fehlen."); raise SystemExit(0)

base = "https://" + ".".join(("www", "rika-firenet", "com"))
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
opener.addheaders = (("User-Agent", "Mozilla/5.0"),)

def extra_alerts(name, st):
    s = st.get("sensors", dict())
    ms, sub, err, sub_e, warn, srv = [int(s.get(k, 0) or 0) for k in ("statusMainState", "statusSubState", "statusError", "statusSubError", "statusWarning", "statusService")]
    b, seen = list(), set()
    add = lambda t, bg, fg: (seen.add(t), b.append((t, bg, fg))) if t not in seen else None
    if err or sub_e: add(f"{({1:'Nicht gez&uuml;ndet',2:'Pellets leer',5:'Feuerraumt&uuml;r offen',10:'Nicht gez&uuml;ndet'}.get(err, f'St&ouml;rung {err}'))}{f' (Sub {sub_e})' if sub_e else ''}", "#fee2e2", "#b91c1c")
    if s.get("inputDoor") is False or str(s.get("inputDoor")).lower() in ("false", "0"): add("Feuerraumt&uuml;r offen", "#fee2e2", "#b91c1c")
    if s.get("inputCover") is False or str(s.get("inputCover")).lower() in ("false", "0"): add("Pelletbeh&auml;lter offen", "#fee2e2", "#b91c1c")
    ft, aug = float(s.get("inputFlameTemperature", 0) or 0), float(s.get("outputDischargeMotor", 0) or 0)
    if "induo" in name.lower() or "mein ofen" in name.lower():
        print(f"RIKA-INDUO ({name}): ms={ms} sub={sub} warn={warn} err={err} flame={ft} auger={aug}")
    if (ms in (20, 21) and 220 <= ft < 285):
        add("Holz nachlegen", "#fef3c7", "#b45309")
    elif (ms == 21 and 120 <= ft < 220) or (ms == 6 and aug == 0 and ft >= 120):
        add("Glut zu schwach (kein Nachlegen)", "#f1f5f9", "#475569")
    if srv: add(f"Service ({srv})", "#fef9c3", "#854d0e")
    if s.get("statusFrostStarted") is True: add("Frostschutz aktiv", "#e0f2fe", "#0369a1")
    wmap = {1: "Reinigung / Service f&auml;llig", 2: "Pelletbeh&auml;lter offen", 4: "Feuerraumt&uuml;r offen", 8: "Feuerraumt&uuml;r oder Pelletbeh&auml;lterdeckel offen", 16: "Holz nachlegen"}
    rem = warn
    for bit, txt in sorted(wmap.items()):
        if warn & bit: add(txt, "#fee2e2" if bit in (2, 4, 8) else "#fef9c3", "#b91c1c" if bit in (2, 4, 8) else "#854d0e"); rem &= ~bit
    bp = 1
    while rem > 0:
        if rem & 1: add(f"Warnung Bit {bp} (0x{bp:x})", "#fef9c3", "#854d0e")
        rem >>= 1; bp <<= 1
    for kt in ("warnings", "errors", "notifications", "alerts", "alarms"):
        vt = st.get(kt)
        if isinstance(vt, list): [add(str(x), "#fef9c3", "#854d0e") for x in vt if x]
        elif isinstance(vt, str) and vt.strip(): add(vt.strip(), "#fef9c3", "#854d0e")
    return "".join(f" <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{fg};font-weight:700'>&#9888; {t}</span>" for t, bg, fg in b)

def state_lbl(st):
    s, c = st.get("sensors", dict()), st.get("controls", dict())
    ms = int(s.get("statusMainState", 0) or 0)
    sub = int(s.get("statusSubState", 0) or 0)
    err = int(s.get("statusError", 0) or 0)
    if not c.get("onOff"): return ("Aus", "#f1f5f9", "#475569")
    if ms == 1 and sub == 2: return ("Externe Anforderung", "#e0e7ff", "#3730a3")
    if ms == 1 and sub == 3: return ("Frostschutz", "#e0f2fe", "#0369a1")
    if ms == 1 and sub == 0: return ("Aus", "#f1f5f9", "#475569")
    if ms == 1: return ("Standby", "#dcfce7", "#15803d")
    if ms in (20, 21): return ("Scheitholzbetrieb", "#fef3c7", "#92400e")
    if ms == 2: return ("Z&uuml;ndung", "#fef3c7", "#b45309")
    if ms == 3: return ("Startphase", "#fef3c7", "#b45309")
    if ms == 4: return ("Heizbetrieb", "#ffedd5", "#c2410c")
    if ms == 5: return ("Reinigung", "#e0f2fe", "#0369a1")
    if ms == 6: return ("Ausbrand", "#fef3c7", "#92400e")
    if ms in (11, 13): return ("Scheitholzcheck", "#fef3c7", "#92400e")
    if ms == 14: return ("Standby", "#dcfce7", "#15803d")
    return (f"Betrieb ({ms}/{sub})", "#dcfce7", "#15803d")

try:
    html = opener.open(base + "/web/login", data=urllib.parse.urlencode({"email": EMAIL, "password": PASSW}).encode("utf-8"), timeout=20).read().decode("utf-8", "ignore")
    if "/web/stove/" not in html: html = opener.open(base + "/web/summary", timeout=20).read().decode("utf-8", "ignore")
    found = dict()
    for m in re.finditer(r'href=["\']/web/stove/([a-zA-Z0-9_-]+)["\'][^>]*>(.*?)</a>', html, flags=re.S | re.I):
        found.setdefault(m.group(1).strip(), re.sub(r"<[^>]+>", "", m.group(2)).strip())
    for sid in set(re.findall(r'/web/stove/([a-zA-Z0-9_-]+)', html)): found.setdefault(sid, sid)

    stoves = list()
    for sid, fb in found.items():
        try:
            opener.open(f"{base}/web/stove/{sid}", timeout=15).read()
        except Exception:
            pass
        st = json.loads(opener.open(f"{base}/api/client/{sid}/status", timeout=20).read().decode("utf-8", "ignore"))
        stoves.append((str(st.get("name") or fb).strip(), st))
    stoves.sort(key=lambda x: 0 if "como" in x.__str__().lower() else 1)

    rows, opts = list(), list()
    for name, st in stoves:
        s, c = st.get("sensors", dict()), st.get("controls", dict())
        lbl, bg, fg = state_lbl(st)
        fuel_tag = ""
        if "induo" in name.lower() or "mein ofen" in name.lower():
            ms_i = int(s.get("statusMainState", 0) or 0)
            flame_t = float(s.get("inputFlameTemperature", 0) or 0)
            auger = float(s.get("outputDischargeMotor", 0) or 0)
            if ms_i in (20, 21) or (ms_i in (4, 6) and flame_t >= 110 and auger == 0):
                fuel_tag = " <span style='padding:1px 6px;border-radius:4px;background:#fef3c7;color:#92400e;font-weight:700'>Scheitholz</span>"
            elif ms_i in (2, 3, 4, 6) or auger > 0:
                fuel_tag = " <span style='padding:1px 6px;border-radius:4px;background:#ffedd5;color:#9a3412;font-weight:700'>Pellets</span>"
        pwr, ti = c.get("heatingPower", "-"), s.get("inputRoomTemperature", "-")
        pel = f" &bull; Verbrauch: {s.get('parameterFeedRateTotal')} kg" if s.get("parameterFeedRateTotal") is not None else ""
        rows.append(f"<div style='margin-top:5px;padding-top:5px;border-top:1px dashed #fed7aa'><b>{name}:</b> <span style='padding:1px 7px;border-radius:4px;background:{bg};color:{fg};font-weight:700'>{lbl}</span>{fuel_tag}{extra_alerts(name, st)} &bull; Leistung: <b>{pwr} %</b> &bull; Raum: <b>{ti} &deg;C</b></div>")
        opts.append(f"<option value='{name}'>{name} (aktuell {pwr} %)</option>")

    if rows:
        box = f"<div class='rika-box' style='background:#fff7ed;border:1px solid #fdba74;border-radius:7px;padding:8px 11px;margin-bottom:10px;font-size:12.5px;color:#7c2d12'><div style='display:flex;justify-content:space-between;align-items:center'><span><b>RIKA Pellet&ouml;fen</b> <span style='font-size:11px'>({datetime.now(TZ).strftime('%d.%m. %H:%M')} Uhr)</span></span><a href='rika_steuerung.html' style='background:#ea580c;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Steuern</a></div>{''.join(rows)}</div><!-- /RIKA_BOX -->"
        open(CACHE_BOX, "w", encoding="utf-8").write(box); inject_box(box)

    pwr_opts = "".join(f"<option value='{p}'{' selected' if p == 60 else ''}>{p} %</option>" for p in range(30, 105, 5))
    o_str = "".join(opts) if opts else "<option value='Como'>Como</option><option value='mein Ofen'>mein Ofen</option>"
    ctrl_h = ("<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>RIKA steuern</title>"
              "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}.card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#9a3412;margin:0 0 10px 0;font-size:18px}label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}button.send{width:100%;margin-top:14px;padding:11px;background:#ea580c;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send:disabled{background:#94a3b8}#msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body>"
              "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
              f"<div class='card'><h2>RIKA Pellet&ouml;fen steuern</h2><label>Ofen</label><select id='ofen'>{o_str}</select><label>Betrieb</label><select id='betrieb'><option value='keep' selected>Unver&auml;ndert lassen</option><option value='on'>Einschalten</option><option value='off'>Ausschalten</option></select><label>Heizleistung</label><select id='leistung'>{pwr_opts}</select><button class='send' id='btn' onclick='sendRika()'>Einstellung senden</button><div id='msg'></div></div>"
              "<div class='card' style='background:#f8fafc'><label>Ger&auml;te-Token (lokal gespeichert)</label><input type='password' id='tok' placeholder='github_pat_...' onchange=\"localStorage.setItem('gh_wetter_pat',this.value.trim())\"></div>"
              "<script>const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';"
              "async function sendRika(){const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte Token eintragen.';return;}"
              "const u=location.hostname.split('.').shift(),rp=location.pathname.split('/').filter(Boolean).shift()||'Wetter',apiUrl=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_rika.yml','dispatches'].join('/');"
              "btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Sende Befehl an RIKA...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{ofen:document.getElementById('ofen').value,betrieb:document.getElementById('betrieb').value,leistung:document.getElementById('leistung').value}})});"
              "if(r.status===204){msg.style.color='#15803d';msg.textContent='Befehl gesendet! Aktualisiert in 30 Sek...';setTimeout(()=>{location.href='index.html';},30000);}else{msg.style.color='#b91c1c';msg.textContent='Fehler '+r.status;btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Fehler: '+e;btn.disabled=false;}}</script></body></html>")
    open("site/rika_steuerung.html", "w", encoding="utf-8").write(ctrl_h)
    print(f"RIKA OK ({len(stoves)} Oefen).")
except Exception as ex:
    if os.path.exists(CACHE_BOX): inject_box(open(CACHE_BOX, "r", encoding="utf-8").read().replace("Uhr)</span>", "Uhr &ndash; Zwischenstand)</span>", 1))
    print("RIKA Fehler:", ex)