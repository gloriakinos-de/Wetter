import os, re, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
BASE = os.environ.get("VERA_URL", "").strip().rstrip("/")
os.makedirs("site", exist_ok=True)
CACHE_VERA = "site/.vera_box.html"

def inject_vera(h):
    if not h or not os.path.exists("site/index.html"): return
    idx = re.sub(r"<div class='vera-box'.*?</div>\s*<!-- /VERA_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<!-- /NUKI_BOX -->" in idx:
        idx = idx.replace("<!-- /NUKI_BOX -->", "<!-- /NUKI_BOX -->\n      " + h, 1)
    elif "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + h, 1)
    idx = re.sub(r"<span id='fastHomeWrap'.*?</span>\s*<!-- /FAST_HOME -->", "", idx, flags=re.S)
    fast_btn = (
        "<span id='fastHomeWrap'>"
        "<button id='btnFastHome' onclick='runFastHome()' style='background:#0f766e;color:#fff;border:none;border-radius:5px;padding:5px 10px;font-size:12px;font-weight:700;cursor:pointer;margin-left:6px'>&#8635; RIKA / Nuki / Vera</button>"
        "<span id='msgFastHome' style='font-size:11.5px;font-weight:600;color:#0f766e;margin-left:6px'></span>"
        "<script>async function runFastHome(){const pat=localStorage.getItem('gh_wetter_pat')||'';const m=document.getElementById('msgFastHome'),b=document.getElementById('btnFastHome');if(!pat){m.style.color='#b91c1c';m.textContent='Token fehlt';return;}const u=location.hostname.split('.').shift(),rp=location.pathname.split('/').filter(Boolean).shift()||'Wetter',url=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','refresh_home.yml','dispatches'].join('/');b.disabled=true;try{const r=await fetch(url,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main'})});if(r.status===204){let s=0;const t0=Date.now()-8000;m.style.color='#0f766e';m.textContent='L\u00e4uft... (0s)';const iv=setInterval(async()=>{s+=2;m.textContent='L\u00e4uft... ('+s+'s)';if(s>=16){try{const rr=await fetch(url.replace('/dispatches','/runs?per_page=1'),{headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json'}});const jd=await rr.json();const run=jd.workflow_runs&&jd.workflow_runs[0];if(run&&new Date(run.created_at).getTime()>=t0&&run.status==='completed'){clearInterval(iv);m.textContent='Fertig! Lade neu...';setTimeout(()=>{location.href=location.pathname+'?t='+Date.now();},8000);return;}}catch(e){}}if(s>=60){clearInterval(iv);location.href=location.pathname+'?t='+Date.now();}},2000);}else{m.style.color='#b91c1c';m.textContent='Fehler '+r.status;b.disabled=false;}}catch(e){m.style.color='#b91c1c';m.textContent='Fehler';b.disabled=false;}}</script>"
        "</span><!-- /FAST_HOME -->"
    )
    if "Netatmo &amp; E3DC</button>" in idx:
        idx = idx.replace("Netatmo &amp; E3DC</button>", "Netatmo &amp; E3DC</button>\n      " + fast_btn, 1)
    elif "Netatmo & E3DC</button>" in idx:
        idx = idx.replace("Netatmo & E3DC</button>", "Netatmo & E3DC</button>\n      " + fast_btn, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

badge = ""
vera_down = False
if BASE:
    try:
        req = urllib.request.Request(f"{BASE}/data_request?id=sdata", headers={"User-Agent": "Mozilla/5.0"})
        sdata = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore"))
        lt = int(sdata.get("loadtime", 0) or 0)
        lt_s = datetime.fromtimestamp(lt, TZ).strftime("%d.%m. %H:%M") if lt > 0 else "-"
        devs_all = [f"{d.get('id')}={d.get('name')}" for d in sdata.get("devices", [])]
        print("VERA-GERAETE:", " | ".join(devs_all))
        dev34 = next((d for d in sdata.get("devices", list()) if int(d.get("id", 0) or 0) == 34), None)
        if dev34 is not None:
            tr = str(dev34.get("tripped", "0")).strip()
            if tr == "1":
                badge = " <span style='padding:1px 7px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>&#9888; Offen</span>"
            else:
                badge = " <span style='padding:1px 7px;border-radius:4px;background:#dcfce7;color:#15803d;font-weight:700'>Geschlossen</span>"
            chk_s = datetime.now(TZ).strftime("%d.%m. %H:%M"); badge = f" <span style='padding:1px 6px;border-radius:4px;background:#dcfce7;color:#15803d;font-weight:700'>OK</span> <span style='font-size:11px;color:#475569'>(Check: {chk_s} Uhr)</span> &bull; Garage:" + badge
            print(f"VERA Status OK: Garagentormelder (34) tripped={tr} | Luup-Start={lt_s}")
        else:
            vera_down = True
            print(f"VERA WARNUNG: sdata ohne Geraet 34 (Luup-Start={lt_s})")
    except Exception as ex:
        vera_down = True
        print("VERA ABSTURZ/TIMEOUT:", ex)

rb_note = ""
if vera_down and BASE:
    import time as _tm
    rb_file = "site/.vera_reboot.json"
    last_rb = 0
    try:
        if os.path.exists(rb_file):
            last_rb = float(json.load(open(rb_file, "r", encoding="utf-8")).get("last_ts", 0))
    except Exception:
        pass
    now_ts = datetime.now(TZ).timestamp()
    if now_ts - last_rb >= 7200:
        rb_str = datetime.now(TZ).strftime("%d.%m. %H:%M")
        json.dump({"last_ts": now_ts, "last_str": rb_str}, open(rb_file, "w", encoding="utf-8"))
        print(f"VERA-AUTO-REBOOT: Starte Luup-Reload & Reboot um {rb_str}...")
        try:
            urllib.request.urlopen(urllib.request.Request(f"{BASE}/data_request?id=reload", headers={"User-Agent": "Mozilla/5.0"}), timeout=10).read()
        except Exception:
            pass
        _tm.sleep(20)
        recovered = False
        try:
            d2 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{BASE}/data_request?id=sdata", headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read().decode("utf-8", "ignore"))
            if any(int(x.get("id", 0) or 0) == 34 for x in d2.get("devices", [])):
                recovered = True
                vera_down = False
                print("VERA-AUTO-REBOOT: Luup-Reload erfolgreich! Vera Edge wieder online.")
        except Exception:
            pass
        if not recovered:
            try:
                urllib.request.urlopen(urllib.request.Request(f"{BASE}/cgi-bin/cmh/reboot.sh", headers={"User-Agent": "Mozilla/5.0"}), timeout=10).read()
                print("VERA-AUTO-REBOOT: Hardware-Reboot (reboot.sh) gesendet!")
            except Exception:
                pass
        rb_note = f" &bull; &#8635; Auto-Neustart ({rb_str})"
    elif last_rb > 0:
        rb_prev = datetime.fromtimestamp(last_rb, TZ).strftime("%d.%m. %H:%M")
        rb_note = f" &bull; &#8635; Auto-Neustart: {rb_prev}"
if vera_down:
    now_err = datetime.now(TZ).strftime("%d.%m. %H:%M")
    box_err = (
        "<div class='vera-box' style='background:#fef2f2;border:1px solid #fca5a5;border-left:5px solid #dc2626;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#7f1d1d;display:flex;justify-content:space-between;align-items:center'>"
        f"<span><b>Vera Edge Z-Wave</b> &bull; <span style='padding:1px 7px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>&#9888; Nicht erreichbar / abgest&uuml;rzt!</span> <span style='font-size:11px'>(Check: {now_err} Uhr{rb_note})</span></span>"
        "<a href='vera_steuerung.html' style='background:#b91c1c;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Szenen</a>"
        "</div><!-- /VERA_BOX -->"
    )
    inject_vera(box_err)
elif not badge and os.path.exists(CACHE_VERA):
    inject_vera(open(CACHE_VERA, "r", encoding="utf-8").read())
else:
    box = (
        "<div class='vera-box' style='background:#f0fdf4;border:1px solid #86efac;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#14532d;display:flex;justify-content:space-between;align-items:center'>"
        f"<span><b>Vera Edge Z-Wave</b> &bull;{badge}</span>"
        "<a href='vera_steuerung.html' style='background:#15803d;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Szenen</a>"
        "</div><!-- /VERA_BOX -->"
    )
    open(CACHE_VERA, "w", encoding="utf-8").write(box)
    inject_vera(box)

ctrl_h = (
    "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Vera Edge Szenen</title>"
    "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}.card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#15803d;margin:0 0 10px 0;font-size:18px}label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}button.send{width:100%;margin-top:14px;padding:11px;background:#15803d;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send:disabled{background:#94a3b8}#msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body>"
    "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
    "<div class='card'><h2>Vera Edge Z-Wave (Driedorf)</h2><label>Szene ausw&auml;hlen</label>"
    "<select id='szene'><option value='15'>Garage &ouml;ffnen (Szene 15)</option><option value='13'>Garage schlie&szlig;en (Szene 13)</option><option value='bridge42'>Nuki-Bridge neu starten (Steckdose 42: 10s AUS/EIN)</option><option value='reboot_vera'>Vera Edge neu starten (Luup-Reload / Reboot)</option></select>"
    "<button class='send' id='btn' onclick='runVera()'>Szene ausf&uuml;hren</button><div id='msg'></div></div>"
    "<div class='card' style='background:#f8fafc'><label>Ger&auml;te-Token (lokal gespeichert)</label><input type='password' id='tok' placeholder='github_pat_...' onchange=\"localStorage.setItem('gh_wetter_pat',this.value.trim())\"></div>"
    "<script>const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';"
    "async function runVera(){const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte Token eintragen.';return;}"
    "const u=location.hostname.split('.').shift(),rp=location.pathname.split('/').filter(Boolean).shift()||'Wetter',apiUrl=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','run_vera_scene.yml','dispatches'].join('/');"
    "btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Starte Vera-Szene...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{szene:document.getElementById('szene').value}})});"
    "if(r.status===204){msg.style.color='#15803d';msg.textContent='Szene ausgel\u00f6st! Status aktualisiert in 35 Sek...';setTimeout(()=>{location.href='index.html';},35000);}else{msg.style.color='#b91c1c';msg.textContent='Fehler '+r.status;btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Fehler: '+e;btn.disabled=false;}}</script></body></html>"
)
open("site/vera_steuerung.html", "w", encoding="utf-8").write(ctrl_h)
print("VERA Sync OK.")