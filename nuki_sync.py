import os, re, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
TOK = (os.environ.get("NUKI_TOKEN") or os.environ.get("NUKI_API_TOKEN") or "").strip()
os.makedirs("site", exist_ok=True)
CACHE_DR, CACHE_GM = "site/.nuki_dr_box.html", "site/.nuki_gm_box.html"

def inject_nuki(h_dr, h_gm):
    if not os.path.exists("site/index.html"): return
    idx = open("site/index.html", "r", encoding="utf-8").read()
    idx = re.sub(r"<div class='nuki-box'.*?</div>\s*<!-- /NUKI_BOX -->\s*", "", idx, flags=re.S)
    if h_dr and "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + h_dr, 1)
    if h_gm and "<h2>Bayerisch Gmain</h2>" in idx:
        idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + h_gm, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

if not TOK:
    inject_nuki(open(CACHE_DR, "r", encoding="utf-8").read() if os.path.exists(CACHE_DR) else "", open(CACHE_GM, "r", encoding="utf-8").read() if os.path.exists(CACHE_GM) else "")
    raise SystemExit(0)

STATE_MAP = {
    0: ("Unkalibriert", "#f1f5f9", "#475569"),
    1: ("Abgeschlossen", "#dcfce7", "#15803d"),
    2: ("Schlie&szlig;t auf...", "#fef3c7", "#b45309"),
    3: ("Aufgeschlossen", "#fef3c7", "#b45309"),
    4: ("Schlie&szlig;t ab...", "#fef3c7", "#b45309"),
    5: ("T&uuml;r ge&ouml;ffnet", "#ffedd5", "#c2410c"),
    6: ("Aufgeschlossen (Lock'n'Go)", "#fef3c7", "#b45309"),
    7: ("&Ouml;ffnet T&uuml;r...", "#ffedd5", "#c2410c"),
    254: ("Motor blockiert", "#fee2e2", "#b91c1c"),
}

try:
    api_url = "https://" + ".".join(("api", "nuki", "io")) + "/smartlock"
    req0 = urllib.request.Request(api_url, headers={"Authorization": f"Bearer {TOK}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    locks0 = json.loads(urllib.request.urlopen(req0, timeout=20).read().decode("utf-8", "ignore"))
    for lk0 in locks0:
        sid0 = lk0.get("smartlockId")
        if sid0:
            try:
                sreq = urllib.request.Request(f"{api_url}/{sid0}/sync", data=b"", method="POST", headers={"Authorization": f"Bearer {TOK}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
                urllib.request.urlopen(sreq, timeout=8).read()
            except Exception:
                pass
    import time; time.sleep(2)
    req = urllib.request.Request(api_url, headers={"Authorization": f"Bearer {TOK}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    locks = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore"))
    now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")

    dr_rows, gm_rows = list(), list()
    for lk in locks:
        nm = str(lk.get("name", "Schloss")).strip()
        st = lk.get("state", dict())
        srv_st = int(lk.get("serverState", 0) or 0)
        last_up = str(lk.get("lastActiveDbUpdate", "") or "")
        print(f"NUKI-DETAIL: {nm} | state={st.get('state')} | serverState={srv_st} | lastActive={last_up}")
        lbl, bg, fg = STATE_MAP.get(int(st.get("state", 255) or 255), ("Unbekannt", "#f1f5f9", "#475569"))
        since_str = ""
        try:
            sid_l = lk.get("smartlockId")
            ev_dt = ""
            if sid_l:
                lreq = urllib.request.Request(f"{api_url}/{sid_l}/log?limit=1", headers={"Authorization": f"Bearer {TOK}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
                logs1 = json.loads(urllib.request.urlopen(lreq, timeout=8).read().decode("utf-8", "ignore"))
                if logs1 and isinstance(logs1, list) and logs1[0].get("date"):
                    ev_dt = str(logs1[0]["date"])
            if not ev_dt:
                ev_dt = str(lk.get("updateDate") or "")
            if ev_dt:
                dt_ev = datetime.fromisoformat(ev_dt.replace("Z", "+00:00")).astimezone(TZ)
                since_str = f" <span style='color:#64748b;font-size:11.5px'>(seit {dt_ev.strftime('%d.%m. %H:%M')})</span>"
        except Exception:
            pass
        upd_raw = str(lk.get("updateDate") or "")
        is_unreach = (srv_st != 0)
        if not is_unreach and upd_raw:
            try:
                dt_upd = datetime.fromisoformat(upd_raw.replace("Z", "+00:00"))
                if (datetime.now(dt_upd.tzinfo) - dt_upd).total_seconds() > 900:
                    is_unreach = True
            except Exception:
                pass
        off_tag = ""
        if is_unreach:
            rb_note = ""
            if "unten" in nm.lower():
                vera_base = os.environ.get("VERA_URL", "").strip().rstrip("/")
                rb_file = "site/.nuki_bridge_reboot.json"
                rb_data = json.load(open(rb_file, "r", encoding="utf-8")) if os.path.exists(rb_file) else {}
                last_rb = float(rb_data.get("last_ts", 0) or 0)
                now_ts = datetime.now(TZ).timestamp()
                if vera_base and (now_ts - last_rb) >= 7200:
                    try:
                        import time as _tm
                        u_off = f"{vera_base}/data_request?id=lu_action&DeviceNum=42&serviceId=urn:upnp-org:serviceId:SwitchPower1&action=SetTarget&newTargetValue=0"
                        u_on = f"{vera_base}/data_request?id=lu_action&DeviceNum=42&serviceId=urn:upnp-org:serviceId:SwitchPower1&action=SetTarget&newTargetValue=1"
                        urllib.request.urlopen(urllib.request.Request(u_off, headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read()
                        _tm.sleep(10)
                        urllib.request.urlopen(urllib.request.Request(u_on, headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read()
                        rb_str = datetime.now(TZ).strftime("%d.%m. %H:%M")
                        json.dump({"last_ts": now_ts, "last_str": rb_str}, open(rb_file, "w", encoding="utf-8"))
                        rb_note = f" &bull; &#8635; Bridge-Reset ({rb_str})"
                        print(f"NUKI-BRIDGE-RESET: Steckdose Nukibridge (ID 42) neu gestartet um {rb_str}")
                    except Exception as ex_rb:
                        print("NUKI-BRIDGE-RESET Fehler:", ex_rb)
                elif rb_data.get("last_str"):
                    rb_note = f" &bull; &#8635; Reset: {rb_data['last_str']}"
            off_tag = f" <span style='padding:1px 6px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>&#9888; Nicht erreichbar!{rb_note}</span>"
        door_tag = " <span style='padding:1px 6px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>&#9888; T&uuml;r offen</span>" if int(st.get("doorState", 0) or 0) == 3 else ""
        bat_pct = st.get("batteryCharge") if st.get("batteryCharge") is not None else st.get("batteryChargeState")
        bat_crit = bool(st.get("batteryCritical"))
        if bat_pct is not None:
            bcol = "#b91c1c" if (bat_crit or int(bat_pct) <= 20) else "#475569"
            bat_txt = f" &bull; Batterie: <b style='color:{bcol}'>{int(bat_pct)} %</b>"
        else:
            bat_txt = " &bull; <b style='color:#b91c1c'>&#9888; Batterie schwach</b>" if bat_crit else " &bull; Batterie: <b style='color:#15803d'>OK</b>"
        if st.get("keypadBatteryCritical"):
            bat_txt += " &bull; <b style='color:#b91c1c'>&#9888; Keypad schwach</b>"
        if st.get("doorsensorBatteryCritical"):
            bat_txt += " &bull; <b style='color:#b91c1c'>&#9888; T&uuml;rsensor schwach</b>"
        row = f"<div style='margin-top:4px;padding-top:4px;border-top:1px dashed #cbd5e1'><b>{nm}:</b> <span style='padding:1px 7px;border-radius:4px;background:{bg};color:{fg};font-weight:700'>{lbl}</span>{since_str}{door_tag}{off_tag}{bat_txt}</div>"
        if "gmain" in nm.lower():
            gm_rows.append((nm, row))
        else:
            dr_rows.append((nm, row))

    dr_rows.sort(key=lambda x: 0 if "oben" in x.__str__().lower() else 1)
    h_dr = f"<div class='nuki-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:8px 11px;margin-bottom:10px;font-size:12.5px;color:#1e293b'><div style='display:flex;justify-content:space-between;align-items:center'><span><b>Nuki T&uuml;rschl&ouml;sser</b> <span style='font-size:11px;color:#64748b'>({now_s} Uhr)</span></span><a href='nuki_steuerung.html' style='background:#1e3a8a;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Steuern</a></div>{''.join(r for _, r in dr_rows)}</div><!-- /NUKI_BOX -->" if dr_rows else ""
    h_gm = f"<div class='nuki-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:8px 11px;margin-bottom:10px;font-size:12.5px;color:#1e293b'><div><b>Nuki T&uuml;rschloss</b> <span style='font-size:11px;color:#64748b'>({now_s} Uhr)</span></div>{''.join(r for _, r in gm_rows)}</div><!-- /NUKI_BOX -->" if gm_rows else ""
    open(CACHE_DR, "w", encoding="utf-8").write(h_dr)
    open(CACHE_GM, "w", encoding="utf-8").write(h_gm)
    inject_nuki(h_dr, h_gm)
    s_opts = "".join(f"<option value='{nm}'>{nm}</option>" for nm, _ in dr_rows) or "<option value='Oben'>Oben</option><option value='Unten'>Unten</option>"
    ctrl_h = ("<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Nuki Driedorf steuern</title>"
              "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}.card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#1e3a8a;margin:0 0 10px 0;font-size:18px}label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}button.send{width:100%;margin-top:14px;padding:11px;background:#1e3a8a;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send:disabled{background:#94a3b8}#msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body>"
              "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
              f"<div class='card'><h2>Nuki T&uuml;rschl&ouml;sser Driedorf</h2><label>Schloss</label><select id='schloss'>{s_opts}</select><label>Aktion</label><select id='aktion'><option value='lock'>Abschlie&szlig;en</option><option value='unlock'>Aufschlie&szlig;en</option><option value='unlatch'>T&uuml;r &ouml;ffnen (Falle ziehen)</option></select><button class='send' id='btn' onclick='sendNuki()'>Befehl an Schloss senden</button><div id='msg'></div></div>"
              "<div class='card' style='background:#f8fafc'><label>Ger&auml;te-Token (lokal gespeichert)</label><input type='password' id='tok' placeholder='github_pat_...' onchange=\"localStorage.setItem('gh_wetter_pat',this.value.trim())\"></div>"
              "<script>const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';"
              "async function sendNuki(){const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte Token eintragen.';return;}"
              "const u=location.hostname.split('.').shift(),rp=location.pathname.split('/').filter(Boolean).shift()||'Wetter',apiUrl=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_nuki.yml','dispatches'].join('/');"
              "btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Sende Befehl an Nuki...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{schloss:document.getElementById('schloss').value,aktion:document.getElementById('aktion').value}})});"
              "if(r.status===204){msg.style.color='#15803d';msg.textContent='Befehl gesendet! Startseite aktualisiert in 25 Sek...';setTimeout(()=>{location.href='index.html';},25000);}else{msg.style.color='#b91c1c';msg.textContent='Fehler '+r.status;btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Fehler: '+e;btn.disabled=false;}}</script></body></html>")
    open("site/nuki_steuerung.html", "w", encoding="utf-8").write(ctrl_h)
    print(f"NUKI OK ({len(dr_rows)} Driedorf, {len(gm_rows)} Gmain).")
except Exception as ex:
    inject_nuki(open(CACHE_DR, "r", encoding="utf-8").read() if os.path.exists(CACHE_DR) else "", open(CACHE_GM, "r", encoding="utf-8").read() if os.path.exists(CACHE_GM) else "")
    print("NUKI Fehler:", ex)