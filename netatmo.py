dr_indoor_vals = None
sz_dev_id = None
sz_mod_id = None
sz_dev_id = None
import html
import os, json, time, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
CID = os.environ.get("NETATMO_CLIENT_ID", "").strip()
CSEC = os.environ.get("NETATMO_CLIENT_SECRET", "").strip()
RTOK = os.environ.get("NETATMO_REFRESH_TOKEN", "").strip()

ENV_RTOK = RTOK
TOKEN_CACHE = "site/.netatmo_token.json"
if os.path.exists(TOKEN_CACHE):
    try:
        c = json.load(open(TOKEN_CACHE, "r", encoding="utf-8"))
        if c.get("refresh_token") and c.get("orig_rtok") == ENV_RTOK:
            RTOK = c["refresh_token"].strip()
    except Exception:
        pass

if not (CID and CSEC and RTOK):
    print("Netatmo Secrets fehlen - ueberspringe Netatmo.")
    raise SystemExit(0)

def post_form(url, data):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

try:
    host = "api." + "netatmo" + ".com"
    tok = post_form(f"https://{host}/oauth2/token", {
        "grant_type": "refresh_token",
        "refresh_token": RTOK,
        "client_id": CID,
        "client_secret": CSEC
    })
except Exception as e:
    print("Netatmo Token-Fehler:", e)
    raise SystemExit(0)

access_token = tok.get("access_token")
new_refresh = tok.get("refresh_token", RTOK)
os.makedirs("site", exist_ok=True)
open("site/thermostat_steuerung.html", "w", encoding="utf-8").write("<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Heizung Sollwert steuern</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}.card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#9a3412;margin:0 0 10px 0;font-size:18px}label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}button.send{width:100%;margin-top:14px;padding:11px;background:#ea580c;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send:disabled{background:#94a3b8}#msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body><div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div><div class='card'><h2>Netatmo Sollwert einstellen</h2><label for='raum'>Raum</label><select id='raum'><option value='B\u00fcro'>B\u00fcro</option><option value='Bad oben'>Bad oben</option><option value='Wohnzi'>Wohnzi</option><option value='Bad unten'>Bad unten</option></select><label for='temp'>Zieltemperatur / Modus</label><select id='temp'><option value='Zeitplan (Automatik)'>Zeitplan (Automatik)</option><option value='13.0'>13,0 &deg;C</option><option value='13.5'>13,5 &deg;C</option><option value='14.0'>14,0 &deg;C</option><option value='14.5'>14,5 &deg;C</option><option value='15.0'>15,0 &deg;C</option><option value='15.5'>15,5 &deg;C</option><option value='16.0'>16,0 &deg;C</option><option value='16.5'>16,5 &deg;C</option><option value='17.0'>17,0 &deg;C</option><option value='17.5'>17,5 &deg;C</option><option value='18.0'>18,0 &deg;C</option><option value='18.5'>18,5 &deg;C</option><option value='19.0'>19,0 &deg;C</option><option value='19.5'>19,5 &deg;C</option><option value='20.0'>20,0 &deg;C</option><option value='20.5'>20,5 &deg;C</option><option value='21.0' selected>21,0 &deg;C</option><option value='21.5'>21,5 &deg;C</option></select><label for='dauer'>Dauer (bei manueller Temperatur)</label><select id='dauer'><option value='1'>1 Stunde</option><option value='2'>2 Stunden</option><option value='3' selected>3 Stunden</option><option value='6'>6 Stunden</option><option value='12'>12 Stunden</option></select><button class='send' id='btn' onclick='sendCmd()'>Sollwert an Thermostat senden</button><div id='msg'></div></div><div class='card' style='background:#f8fafc'><label for='tok'>Einmaliger Ger&auml;te-Token (wird nur lokal in diesem Browser gespeichert)</label><input type='password' id='tok' placeholder='github_pat_... hier einfuegen' onchange='saveTok()'><div style='font-size:11.5px;color:#64748b;margin-top:5px'>Nur einmal auf Handy &amp; PC hinterlegen (Berechtigung: Actions Read &amp; Write).</div></div><script>const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';function saveTok(){localStorage.setItem('gh_wetter_pat',tokEl.value.trim());}async function sendCmd(){saveTok();const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte zuerst unten den Token eintragen.';return;}const u=window.location.hostname.split('.')[0],rp=window.location.pathname.split('/')[1]||'Wetter',apiUrl=window.location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_thermostat.yml','dispatches'].join('/');btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Sende Befehl an Thermostat...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{raum:document.getElementById('raum').value,zieltemperatur:document.getElementById('temp').value,dauer_stunden:document.getElementById('dauer').value}})});if(r.status===204){msg.style.color='#15803d';msg.textContent='Befehl angenommen! Startseite aktualisiert sich in 38 Sekunden...';setTimeout(()=>{window.location.href='index.html?r='+Date.now();},38000);}else{const txt=await r.text();msg.style.color='#b91c1c';msg.textContent='Fehler ('+r.status+'): '+txt.slice(0,120);btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Netzwerkfehler: '+e;btn.disabled=false;}}</script></body></html>")
json.dump({"refresh_token": new_refresh, "updated": datetime.now(TZ).isoformat()}, open(TOKEN_CACHE, "w", encoding="utf-8"))

def get_json(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {access_token}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

try:
    st_data = get_json(f'https://{host}/api/getstationsdata?get_favorites=true')
except Exception:
    time.sleep(3)
    try:
        st_data = get_json(f'https://{host}/api/getstationsdata?get_favorites=true')
    except Exception as e:
        print('Netatmo Server 503 - ueberspringe:', e); raise SystemExit(0)
devices = st_data.get("body", {}).get("devices", [])
if not devices:
    print("Keine Netatmo-Stationen gefunden.")
    raise SystemExit(0)

def f1(v, d=1):
    if v is None: return "-"
    return f"{round(float(v), d):.{d}f}".replace(".", ",")

live_cards = {}
now_dt = datetime.now(TZ); today_key = now_dt.strftime("%Y-%m-%d"); now_s = now_dt.strftime("%d.%m.%Y %H:%M Uhr")

for dev in devices:
    is_fav = bool(dev.get("favorite", False))
    place = dev.get("place", {})
    loc = place.get("location", [0, 0])
    lon, lat = (loc[0], loc[1]) if len(loc) >= 2 else (0, 0)
    target = "Driedorf" if abs(lat - 50.63) < 1.5 else ("Bayerisch Gmain" if abs(lat - 47.72) < 1.5 else "Driedorf")

    if is_fav and target == "Driedorf":
        continue
    if target in live_cards and is_fav:
        continue

    hist_file = "netatmo_historie_driedorf.html" if target == "Driedorf" else "netatmo_historie_gmain.html"
    dash_main = dev.get("dashboard_data", {})
    press = dash_main.get("Pressure")
    temp_in = dash_main.get("Temperature")
    co2 = dash_main.get("CO2")
    ts_utc = dash_main.get("time_utc")

    temp_out = min_out = max_out = hum_out = rain_1h = rain_24h = gust_str = gust_ang = None
    out_id, rain_id, wind_id = None, None, None

    for mod in dev.get("modules", []):
        mtype = mod.get("type", "")
        md = mod.get("dashboard_data", {})
        if mtype == "NAModule1":
            out_id = mod.get("_id")
            temp_out = md.get("Temperature"); min_out = md.get("min_temp"); max_out = md.get("max_temp")
            hum_out = md.get("Humidity")
            if md.get("time_utc"): ts_utc = md.get("time_utc")
        elif mtype == "NAModule3":
            rain_id = mod.get("_id")
            rain_1h = md.get("sum_rain_1"); rain_24h = md.get("sum_rain_24")
        elif mtype == "NAModule2":
            wind_id = mod.get("_id")
            gust_str = md.get("GustStrength"); max_gust_today = md.get("max_wind_str"); gust_ang = md.get("GustAngle") if md.get("GustAngle") is not None else md.get("WindAngle")

    t_str = datetime.fromtimestamp(ts_utc, TZ).strftime("%H:%M") if ts_utc else "-"
    parts = []
    if temp_out is not None: mm = f" (Min {f1(min_out)}&deg; / Max {f1(max_out)}&deg;)" if (min_out is not None and max_out is not None) else ""; parts.append(f"Au&szlig;en: <b>{f1(temp_out)} &deg;C</b>{mm}")
    if hum_out is not None: parts.append(f"Feuchte: <b>{int(hum_out)} %</b>")
    if press is not None: parts.append(f"Druck: <b>{f1(press,1)} hPa</b>")
    if rain_1h is not None or rain_24h is not None: parts.append(f"Regen: <b>{f1(rain_1h)} mm/h</b> ({f1(rain_24h)} mm/24h)")
    if gust_str is not None: dirs = ["N","NNO","NO","ONO","O","OSO","SO","SSO","S","SSW","SW","WSW","W","WNW","NW","NNW"]; d_s = f" {dirs[int((float(gust_ang)+11.25)//22.5)%16]}" if gust_ang is not None else ""; mg_s = f" (Max {int(max_gust_today)} km/h)" if max_gust_today is not None else ""; parts.append(f"Windb&ouml;e: <b>{int(gust_str)} km/h{d_s}</b>{mg_s}")
    if (not is_fav) and temp_in is not None:
        dr_indoor_vals = (temp_in, co2)
        sz_dev_id = dev.get("_id")
        sz_mod_id = next((m.get("_id") for m in dev.get("modules", list()) if "NAModule4" in str(m.get("type", ""))), None)
        sz_dev_id = dev.get("_id")

    live_cards[target] = (
        f"<a href='{hist_file}' target='_blank' style='display:block;text-decoration:none;background:#f0fdf4;border:1px solid #86efac;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#14532d'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:#166534;margin-bottom:3px'>"
        f"<span><b>Netatmo Live &ndash; {target}</b> &bull; Messung {t_str} Uhr</span>"
        f"</div>"
        f"<div>{' &bull; '.join(parts)}</div></a>"
    )

    if is_fav:
        g_cache = "site/.gmain_hist.json"
        g_data = json.load(open(g_cache, "r", encoding="utf-8")) if os.path.exists(g_cache) else {}
        dk = datetime.now(TZ).strftime("%Y-%m-%d")
        rec = g_data.get(dk, {"temps": [], "min": min_out, "max": max_out, "hum": hum_out, "press": press, "rain": rain_24h, "gust": gust_str})
        slot_dt = now_dt.replace(minute=(now_dt.minute // 5) * 5, second=0, microsecond=0); rec.setdefault("full_pts", []).append([slot_dt.strftime("%H:%M"), temp_out, hum_out, press, rain_1h, gust_str, int(slot_dt.timestamp())])
        if temp_out is not None: rec["temps"].append(float(temp_out))
        if min_out is not None: rec["min"] = float(min_out) if rec["min"] is None else min(rec["min"], float(min_out))
        if max_out is not None: rec["max"] = float(max_out) if rec["max"] is None else max(rec["max"], float(max_out))
        if hum_out is not None: rec["hum"] = int(hum_out)
        if press is not None: rec["press"] = float(press)
        if rain_24h is not None: rec["rain"] = float(rain_24h) if rec["rain"] is None else max(rec["rain"], float(rain_24h))
        if gust_str is not None: rec["gust"] = int(gust_str) if rec["gust"] is None else max(rec["gust"], int(gust_str))
        g_data[dk] = rec
        json.dump({k: g_data[k] for k in sorted(g_data.keys())[-14:]}, open(g_cache, "w", encoding="utf-8"))
        rows_hist = []
        for k in sorted(g_data.keys(), reverse=True):
            r = g_data[k]; dt_s = datetime.strptime(k, "%Y-%m-%d").strftime("%d.%m.%Y")
            t_avg = (sum(r["temps"])/len(r["temps"])) if r.get("temps") else None
            rows_hist.append(f"<tr><td style='text-align:left;font-weight:600'>{dt_s}</td><td>{f1(r.get('min'))}</td><td>{f1(r.get('max'))}</td><td>{f1(r.get('hum'),0)}</td><td>{f1(r.get('rain'))}</td><td>{f1(r.get('gust'),0)}</td><td>{f1(r.get('press'),1)}</td></tr>")
    else:
        rows_hist = []
        try:
            beg = int(time.time()) - 14 * 86400
            did = urllib.parse.quote(dev["_id"])
            m_main = get_json(f"https://{host}/api/getmeasure?device_id={did}&scale=1day&type=Pressure,Temperature&date_begin={beg}&optimize=false").get("body", {})
            m_out = get_json(f"https://{host}/api/getmeasure?device_id={did}&module_id={urllib.parse.quote(out_id)}&scale=1day&type=Temperature,min_temp,max_temp,Humidity&date_begin={beg}&optimize=false").get("body", {}) if out_id else {}
            m_rain = get_json(f"https://{host}/api/getmeasure?device_id={did}&module_id={urllib.parse.quote(rain_id)}&scale=1day&type=sum_rain&date_begin={beg}&optimize=false").get("body", {}) if rain_id else {}
            m_wind = get_json(f"https://{host}/api/getmeasure?device_id={did}&module_id={urllib.parse.quote(wind_id)}&scale=1day&type=WindStrength,GustStrength,max_wind_str&date_begin={beg}&optimize=false").get("body", {}) if wind_id else {}

            all_ts = sorted(set(list(m_main.keys()) + list(m_out.keys()) + list(m_rain.keys()) + list(m_wind.keys())), reverse=True)
            for k in all_ts:
                dt_s = datetime.fromtimestamp(int(k), TZ).strftime("%a %d.%m.%Y")
                for e, g in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]:
                    dt_s = dt_s.replace(e, g)
                ov = m_out.get(k, [None, None, None, None])
                mv = m_main.get(k, [None, None])
                rv = m_rain.get(k, [None])
                wv = m_wind.get(k, [None, None, None])
                max_g = wv[2] if (len(wv) > 2 and wv[2] is not None) else (wv[1] if len(wv) > 1 else None)
                in_td = f"<td>{f1(mv[1])}</td>" if not is_fav else ""
                rows_hist.append(
                    f"<tr><td style='text-align:left;font-weight:600'>{dt_s}</td>"
                    f"<td>{f1(ov[1])}</td><td>{f1(ov[2])}</td>"
                    f"<td>{f1(ov[3],0)}</td><td>{f1(rv[0])}</td><td>{f1(max_g,0)}</td>"
                    f"<td>{f1(mv[0],1)}</td>{in_td}</tr>"
                )
            if rows_hist:
                json.dump({"rows": rows_hist, "ts": now_s}, open("site/.driedorf_hist_cache.json", "w", encoding="utf-8"))
        except Exception as ex:
            if os.path.exists("site/.driedorf_hist_cache.json"):
                try:
                    c_d = json.load(open("site/.driedorf_hist_cache.json", "r", encoding="utf-8"))
                    rows_hist = c_d.get("rows", [])
                    rows_hist.insert(0, f"<tr><td colspan='8' style='text-align:left;font-size:12px;color:#854d0e;background:#fefce8'>Hinweis: Netatmo-Server kurzzeitig ausgelastet (503) &ndash; zeige zwischengespeicherten Stand vom {c_d.get('ts','')}</td></tr>")
                except Exception:
                    rows_hist.append(f"<tr><td colspan='8' style='text-align:left;color:#b91c1c'>Historie derzeit nicht abrufbar ({html.escape(str(ex))})</td></tr>")
            else:
                rows_hist.append(f"<tr><td colspan='8' style='text-align:left;color:#b91c1c'>Historie derzeit nicht abrufbar ({html.escape(str(ex))})</td></tr>")

    # Tagesverlauf-Daten (Zeit, Temp, Feuchte, Druck, Regen, Boe) sammeln
    day_full = []
    if True:
        start_today = int(now_dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
        did = urllib.parse.quote(dev["_id"])
        def _gm(mod_s, sc_s, tp_s):
            try:
                b = get_json(f"https://{host}/api/getmeasure?device_id={did}{mod_s}&scale={sc_s}&type={tp_s}&date_begin={start_today}&limit=1024&optimize=false").get("body", {})
                if not b and sc_s == "max":
                    b = get_json(f"https://{host}/api/getmeasure?device_id={did}{mod_s}&scale=30min&type={tp_s}&date_begin={start_today}&limit=1024&optimize=false").get("body", {})
                return b if isinstance(b, dict) else {}
            except Exception:
                return {}
        m_to = _gm(f"&module_id={urllib.parse.quote(out_id)}", "max", "Temperature,Humidity") if out_id else {}
        m_pr = _gm("", "max", "Pressure")
        m_rn = _gm(f"&module_id={urllib.parse.quote(rain_id)}", "30min", "sum_rain") if rain_id else {}
        m_wn = _gm(f"&module_id={urllib.parse.quote(wind_id)}", "max", "GustStrength") if wind_id else {}
        slots = {}
        for k, v in m_to.items():
            s = (int(k) // 300) * 300
            d_s = slots.setdefault(s, [None, None, None, 0.0, None])
            if v and len(v) >= 1 and v[0] is not None: d_s[0] = v[0]
            if v and len(v) >= 2 and v[1] is not None: d_s[1] = v[1]
        for k, v in m_pr.items():
            s = (int(k) // 300) * 300
            d_s = slots.setdefault(s, [None, None, None, 0.0, None])
            if v and len(v) >= 1 and v[0] is not None: d_s[2] = v[0]
        for k, v in m_rn.items():
            s = (int(k) // 300) * 300
            d_s = slots.setdefault(s, [None, None, None, 0.0, None])
            if v and len(v) >= 1 and v[0] is not None: d_s[3] = round(d_s[3] + float(v[0]), 2)
        for k, v in m_wn.items():
            s = (int(k) // 300) * 300
            d_s = slots.setdefault(s, [None, None, None, 0.0, None])
            if v and len(v) >= 1 and v[0] is not None: d_s[4] = max(float(d_s[4] or 0.0), float(v[0]))
        last_t, last_h, last_p = None, None, None
        for s in sorted(slots.keys()):
            d_s = slots[s]
            if d_s[0] is not None: last_t = d_s[0]
            else: d_s[0] = last_t
            if d_s[1] is not None: last_h = d_s[1]
            else: d_s[1] = last_h
            if d_s[2] is not None: last_p = d_s[2]
            else: d_s[2] = last_p
            hh = datetime.fromtimestamp(s, TZ).strftime("%H:%M")
            day_full.append((hh, d_s[0], d_s[1], d_s[2], d_s[3], d_s[4]))
    if is_fav and len(day_full) < 2:
        g_cache_r = "site/.gmain_hist.json"
        if os.path.exists(g_cache_r):
            try:
                gd_r = json.load(open(g_cache_r, "r", encoding="utf-8")).get(today_key, {})
                f_pts = gd_r.get("full_pts", [])
                slot_map = {}
                for pt in f_pts:
                    hh_m, mm_m = map(int, str(pt[0]).split(":"))
                    s_min = hh_m * 60 + (mm_m // 5) * 5
                    slot_map[s_min] = (pt[1], pt[2], pt[3], pt[4], pt[5])
                if slot_map:
                    s_keys = sorted(slot_map.keys())
                    cur_v = slot_map[s_keys[0]]
                    for m_i in range(s_keys[0], s_keys[-1] + 1, 5):
                        if m_i in slot_map:
                            cur_v = slot_map[m_i]
                        hh_s = f"{m_i // 60:02d}:{m_i % 60:02d}"
                        day_full.append((hh_s, cur_v[0], cur_v[1], cur_v[2], cur_v[3], cur_v[4]))
            except Exception:
                pass

    chart_svg = ""
    if not is_fav:
        if len(day_full) >= 2:
            json.dump({"date": today_key, "pts": day_full}, open("site/.driedorf_day_cache.json", "w", encoding="utf-8"))
        elif os.path.exists("site/.driedorf_day_cache.json"):
            try:
                _dc = json.load(open("site/.driedorf_day_cache.json", "r", encoding="utf-8"))
                if isinstance(_dc, dict) and _dc.get("date") == today_key:
                    day_full = _dc.get("pts", [])
            except Exception: pass
    if len(day_full) >= 2:
        W_c, H_c, L_c, R_c, T_c, B_c = 1260, 424, 88, 82, 24, 36
        pw_c = W_c - L_c - R_c
        h1_c, gap_c, h2_c = 200, 28, 148
        y1_c, y2_c = T_c, T_c + h1_c + gap_c

        ts_v = [x[1] for x in day_full if x[1] is not None]
        pr_v = [x[3] for x in day_full if x[3] is not None]
        rn_v = [x[4] for x in day_full if x[4] is not None]
        wn_v = [x[5] for x in day_full if x[5] is not None]

        ymin_t = (min(ts_v) - 1.0) if ts_v else -5.0
        ymax_t = (max(ts_v) + 1.0) if ts_v else 15.0
        if ymax_t - ymin_t < 2.0: ymin_t -= 1.0; ymax_t += 1.0

        pmin_c = (min(pr_v) - 1.5) if pr_v else 995.0
        pmax_c = (max(pr_v) + 1.5) if pr_v else 1030.0
        if pmax_c - pmin_c < 3.0: pmin_c -= 1.5; pmax_c += 1.5

        rmax_c = max([float(v) for v in rn_v] + [2.0])
        wmax_c = max([float(v) for v in wn_v] + [40.0])

        hmin_c = max(0, min(80, int((min([float(x[2]) for x in day_full if x[2] is not None] + [70.0]) - 5) // 10) * 10)); p_temp, p_hum, p_press, p_gust, bars_r, lbls_c, tips_c = [], [], [], [], [], [], []
        n_pts = len(day_full)
        bw_c = max(8.0, (pw_c / max(1, n_pts)) * 1.4)
        step_l = max(1, n_pts // 5)

        for idx_p, (hh, tv, hv, pv, rv, wv) in enumerate(day_full):
            gx = L_c + (idx_p / max(1, n_pts - 1)) * pw_c
            if tv is not None:
                gy = y1_c + h1_c - ((float(tv) - ymin_t) / (ymax_t - ymin_t)) * h1_c
                p_temp.append(f"{gx:.1f},{gy:.1f}")
            if hv is not None:
                gy_h = y1_c + h1_c - ((min(100.0, max(float(hmin_c), float(hv))) - hmin_c) / max(1.0, 100.0 - hmin_c)) * h1_c
                p_hum.append(f"{gx:.1f},{gy_h:.1f}")
            if pv is not None:
                gy_p = y2_c + h2_c - ((float(pv) - pmin_c) / (pmax_c - pmin_c)) * h2_c
                p_press.append(f"{gx:.1f},{gy_p:.1f}")
            if rv is not None and float(rv) > 0:
                bh = min(h2_c, (float(rv) / rmax_c) * h2_c)
                bars_r.append(f"<rect x='{gx - bw_c/2:.1f}' y='{y2_c + h2_c - bh:.1f}' width='{bw_c:.1f}' height='{bh:.1f}' fill='#1d4ed8' opacity='0.7'/>")
            if wv is not None:
                gy_w = y2_c + h2_c - (min(wmax_c, float(wv)) / wmax_c) * h2_c
                p_gust.append(f"{gx:.1f},{gy_w:.1f}")

            if idx_p % step_l == 0 or idx_p == n_pts - 1:
                lbls_c.append(f"<text x='{gx:.1f}' y='{H_c-7}' font-size='15.5' font-weight='600' text-anchor='middle' fill='#334155'>{hh}</text>")

            t_s = f"{hh} Uhr | Temp: {f1(tv)} \u00b0C | Feuchte: {f1(hv,0)} % | Druck: {f1(pv,1)} hPa"
            if rv is not None: t_s += f" | Regen: {f1(rv)} mm"
            if wv is not None: t_s += f" | B\u00f6e: {f1(wv,0)} km/h"
            tips_c.append(json.dumps(t_s))

        grid_c = []
        for frac in [0.0, 0.5, 1.0]:
            yv = ymin_t + frac * (ymax_t - ymin_t)
            yy = y1_c + h1_c - frac * h1_c
            grid_c.append(f"<line x1='{L_c}' y1='{yy:.1f}' x2='{W_c-R_c}' y2='{yy:.1f}' stroke='#e2e8f0'/><text x='{L_c-5}' y='{yy+3:.1f}' font-size='16' font-weight='700' text-anchor='end' fill='#dc2626'>{f1(yv)}&deg;C</text><text x='{W_c-R_c+6}' y='{yy+4:.1f}' font-size='15.5' font-weight='700' fill='#0891b2'>{int(round(hmin_c + frac * (100 - hmin_c)))}% rF</text>")
        for frac in [0.0, 1.0]:
            pv_l = pmin_c + frac * (pmax_c - pmin_c)
            yy2 = y2_c + h2_c - frac * h2_c
            dy_r = 14 if frac == 1.0 else -12
            grid_c.append(f"<line x1='{L_c}' y1='{yy2:.1f}' x2='{W_c-R_c}' y2='{yy2:.1f}' stroke='#e2e8f0'/><text x='{L_c-5}' y='{yy2+3:.1f}' font-size='16' font-weight='700' text-anchor='end' fill='#15803d'>{int(round(pv_l))} hPa</text><text x='{W_c-R_c+6}' y='{yy2+4:.1f}' font-size='15.5' font-weight='700' fill='#9333ea'>{int(frac*wmax_c)} km/h</text><text x='{W_c-R_c+6}' y='{yy2+4+(14 if frac==1.0 else -12):.1f}' font-size='15.5' font-weight='700' fill='#1d4ed8'>{f1(frac*rmax_c)} mm</text><text x='{W_c-R_c+6}' y='{yy2+4+dy_r:.1f}' font-size='15.5' font-weight='700' fill='#1d4ed8'>{f1(frac*rmax_c)} mm</text>")

        zero_l = ""
        if ymin_t <= 0 <= ymax_t:
            y0_c = y1_c + h1_c - ((0 - ymin_t) / (ymax_t - ymin_t)) * h1_c
            zero_l = f"<line x1='{L_c}' y1='{y0_c:.1f}' x2='{W_c-R_c}' y2='{y0_c:.1f}' stroke='#0284c7' stroke-width='1.2' stroke-dasharray='4,3'/>"

        leg_c = "<div style='font-size:12px;margin:4px 0'><b style='color:#dc2626'>&#9473; Temp (&deg;C)</b> &nbsp; <b style='color:#0891b2'>&#9476; Feuchte (%)</b> &nbsp; <b style='color:#15803d'>&#9473; Druck (hPa)</b> &nbsp; <b style='color:#1d4ed8'>&#9608; Regen (mm)</b> &nbsp; <b style='color:#9333ea'>&#9473; Windb&ouml;e (km/h)</b></div>"
        chart_svg = (
            f"<h3>Tagesverlauf heute ({now_dt.strftime('%d.%m.%Y')})</h3>{leg_c}"
            f"<div id='hvN' style='background:#eff6ff;border:1px solid #bfdbfe;padding:6px 10px;border-radius:6px;font-size:12.5px;font-weight:600;color:#1e3a8a;margin-bottom:6px'>Maus &uuml;ber Grafik bewegen oder antippen f&uuml;r Messwerte...</div>"
            f"<div class='nscr' style='max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:auto;border:1px solid #cbd5e1;border-radius:7px;background:#fff'><svg id='svgN' viewBox='0 0 {W_c} {H_c}' width='1260' height='{H_c}' style='width:1260px;min-width:1260px;max-width:none;height:auto;display:block;touch-action:pan-x pan-y' onmousemove='mvN(event)' ontouchmove='mvN(event)'>"
            f"{''.join(grid_c)}{zero_l}{''.join(bars_r)}"
            f"<polyline fill='none' stroke='#0891b2' stroke-width='2.0' stroke-dasharray='4,2' points='{' '.join(p_hum)}'/>"
            f"<polyline fill='none' stroke='#dc2626' stroke-width='2.8' points='{' '.join(p_temp)}'/>"
            f"<polyline fill='none' stroke='#15803d' stroke-width='2.5' points='{' '.join(p_press)}'/>"
            f"<polyline fill='none' stroke='#9333ea' stroke-width='2.4' points='{' '.join(p_gust)}'/>"
            f"<line id='clN' x1='0' y1='{y1_c}' x2='0' y2='{y2_c+h2_c}' stroke='#0f172a' stroke-dasharray='3,2' style='display:none'/>"
            f"{''.join(lbls_c)}</svg></div>"
            f"<script>const tN=[{','.join(tips_c)}];function mvN(e){{const s=document.getElementById('svgN'),r=s.getBoundingClientRect(),cx=(e.touches?e.touches[0].clientX:e.clientX),x=(cx-r.left)*({W_c}/r.width);let idx=Math.round((x-{L_c})/({pw_c}/Math.max(1,tN.length-1)));idx=Math.max(0,Math.min(tN.length-1,idx));const gx={L_c}+idx*({pw_c}/Math.max(1,tN.length-1));const l=document.getElementById('clN');l.setAttribute('x1',gx);l.setAttribute('x2',gx);l.style.display='inline';document.getElementById('hvN').textContent=tN[idx];}}</script>"
        )
    elif len(day_full) == 1:
        chart_svg = f"<div style='background:#fff;border:1px solid #cbd5e1;border-radius:7px;padding:8px 11px;margin:8px 0;font-size:13px;color:#475569'>Tagesverlauf heute: Bisher 1 Messpunkt ({day_full[0][0]} Uhr) &ndash; Kurve erscheint ab dem 2. Messlauf.</div>"
    in_th = "<th>Innen (&deg;C)</th>" if not is_fav else ""
    hist_html = (
        "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>Netatmo Historie â€“ {target}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:920px}}"
        "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
        "th{background:#166534;color:#fff;padding:7px 9px;text-align:right}td{padding:6px 9px;text-align:right;border-bottom:1px solid #e2e8f0}"
        "tr:nth-child(even){background:#f8fafc}.nscr::-webkit-scrollbar{height:12px}.nscr::-webkit-scrollbar-track{background:#e2e8f0;border-radius:6px}.nscr::-webkit-scrollbar-thumb{background:#64748b;border-radius:6px}</style></head><body>"
        "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
        f"<h2>Netatmo 14-Tage-Historie &ndash; {target}</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Abgerufen: <b>{now_s}</b></div>"
        f"{chart_svg}<h3>14-Tage-R&uuml;ckblick</h3><div class='nscr' style='max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:auto'><table style='min-width:1260px'><thead><tr><th style='text-align:left'>Tag</th><th>Min (&deg;C)</th><th>Max (&deg;C)</th><th>Feuchte (%)</th><th>Regen (mm)</th><th>Max B&ouml;e (km/h)</th><th>Druck (hPa)</th>{in_th}</tr></thead>"
        f"<tbody>{''.join(rows_hist)}</tbody></table></div></body></html>"
    )
    open(f"site/{hist_file}", "w", encoding="utf-8").write(hist_html)

if os.path.exists("site/index.html") and live_cards:
    idx = open("site/index.html", "r", encoding="utf-8").read()
    import re
    idx = re.sub(r"<a href='netatmo_historie_[^']+'.*?</a>\s*", "", idx)
    idx = re.sub(r"<div class='netatmo-live'.*?</div></div>\s*", "", idx)
    if "<!-- NETATMO_DRIEDORF -->" in idx and "Driedorf" in live_cards:
        idx = idx.replace("<!-- NETATMO_DRIEDORF -->", live_cards["Driedorf"])
    elif "Driedorf" in live_cards:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + live_cards["Driedorf"], 1)
    if "<!-- NETATMO_GMAIN -->" in idx and "Bayerisch Gmain" in live_cards:
        idx = idx.replace("<!-- NETATMO_GMAIN -->", live_cards["Bayerisch Gmain"])
    elif "Bayerisch Gmain" in live_cards:
        idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + live_cards["Bayerisch Gmain"], 1)
    if os.path.exists("site/.e3dc_box.html"):
        e_box = open("site/.e3dc_box.html", "r", encoding="utf-8").read()
        idx = re.sub(r"<a class='e3dc-live'.*?</a>\s*", "", idx)
        if "<h2>Driedorf</h2>" in idx:
            idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + e_box, 1)

    # --- Netatmo Raumklima & Thermostate + Tages-Min/Max-Statistik ---
    therm_box = ""
    try:
        hd = get_json(f"https://{host}/api/homesdata")
        homes = hd.get("body", {}).get("homes", [])
        mode_map = {"schedule": "Zeitplan", "manual": "Manuell", "away": "Abwesend", "hg": "Frostschutz", "off": "Aus"}
        room_items = []
        room_temps_now = {}
        room_schedules = {}
        for hm in homes:
            hid = hm.get("id")
            hname = str(hm.get("name", "")).strip()
            if not hid or hname.lower() == "ersatz":
                continue
            try:
                rooms_map = {r["id"]: str(r.get("name", "")).strip() for r in hm.get("rooms", [])}
                hs = {}
                for _attempt in range(2):
                    try:
                        hs = get_json(f"https://{host}/api/homestatus?home_id={urllib.parse.quote(hid)}")
                        if hs: break
                    except Exception:
                        time.sleep(1.2)
                h_body = hs.get("body", {}).get("home", {})
                for rm in h_body.get("rooms", []):
                    t_ist = rm.get("therm_measured_temperature")
                    t_soll = rm.get("therm_setpoint_temperature")
                    if t_ist is None and t_soll is None:
                        continue
                    r_raw = rooms_map.get(rm.get("id"), "")
                    if hname and (not r_raw or (r_raw.lower() == "wohnzimmer" and hname.lower() != "wohnzimmer")):
                        disp_name = hname
                    elif hname and r_raw and hname.lower() != r_raw.lower():
                        disp_name = f"{hname} ({r_raw})"
                    else:
                        disp_name = "B\u00fcro" if "pelletsofen" in (r_raw+hname).lower() else (r_raw or hname or "Thermostat")
                    if "pelletsofen" in disp_name.lower():
                        disp_name = "B\u00fcro"
                    if t_ist is not None:
                        room_temps_now[disp_name] = float(t_ist)
                    hpwr = rm.get("heating_power_request")
                    rmode = mode_map.get(rm.get("therm_setpoint_mode", ""), rm.get("therm_setpoint_mode", ""))
                    ist_s = f"{float(t_ist):.1f}".replace(".", ",") + " &deg;C" if t_ist is not None else "offline"
                    soll_s = f"{float(t_soll):.1f}".replace(".", ",") + " &deg;C" if t_soll is not None else "-"
                    if rmode == "Aus":
                        st_badge = "<span style='color:#64748b'>Aus</span>"
                    elif (hpwr is not None and int(hpwr) > 0) or (t_ist is not None and t_soll is not None and float(t_soll) > float(t_ist) + 0.1):
                        st_badge = "<span style='color:#c2410c;font-weight:700'>&#128293; heizt</span>"
                    else:
                        st_badge = "<span style='color:#15803d'>&#10003; Soll</span>"
                    sc_list = [{"id": str(sc.get("id","")), "name": str(sc.get("name","Programm")), "selected": bool(sc.get("selected"))} for sc in hm.get("schedules", []) if sc.get("type", "therm") == "therm" and sc.get("id")]
                    if sc_list:
                        room_schedules[disp_name] = sc_list
                    act_sc = next((s["name"] for s in sc_list if s["selected"]), "")
                    sc_tag = f" &bull; Programm: <b>{html.escape(act_sc)}</b>" if act_sc else ""
                    room_items.append(
                        f"<div style='display:flex;justify-content:space-between;align-items:center;padding:3px 0;border-top:1px solid #fed7aa'>"
                        f"<span><b>{html.escape(disp_name)}</b> <span style='font-size:11px;color:#7c2d12'>({html.escape(str(rmode))}{sc_tag})</span></span>"
                        f"<span>Ist <b>{ist_s}</b> &bull; Soll {soll_s} &bull; {st_badge}</span></div>"
                    )
            except Exception as ex_hm:
                print(f"Thermostat-Home '{hname}' uebersprungen:", ex_hm)

        if dr_indoor_vals is not None:
            _ti, _co2i = dr_indoor_vals
            room_temps_now["Schlafzimmer"] = float(_ti)
            _c_s = f" <span style='font-size:11px;color:#7c2d12'>({int(_co2i)} ppm)</span>" if _co2i else ""
            room_items.append(f"<div style='display:flex;justify-content:space-between;align-items:center;padding:3px 0;border-top:1px solid #fed7aa'><span><b>Schlafzimmer</b>{_c_s}</span><span>Ist <b>{f1(_ti)} &deg;C</b> &bull; <span style='color:#64748b'>Sensor</span></span></div>")
        RHIST_FILE = "site/.raum_hist.json"
        rhist = json.load(open(RHIST_FILE, "r", encoding="utf-8")) if os.path.exists(RHIST_FILE) else {}
        for _dv in rhist.values():
            _dv.pop('Oben', None)
            for _ok in [k for k in list(_dv.keys()) if "pelletsofen" in k.lower()]:
                _oldv = _dv.pop(_ok)
                if "B\u00fcro" not in _dv:
                    _dv["B\u00fcro"] = _oldv
                else:
                    _dv["B\u00fcro"]["min"] = min(float(_dv["B\u00fcro"]["min"]), float(_oldv["min"]))
                    _dv["B\u00fcro"]["max"] = max(float(_dv["B\u00fcro"]["max"]), float(_oldv["max"]))
        td_key = datetime.now(TZ).strftime("%Y-%m-%d")
        td_rooms = rhist.setdefault(td_key, {})
        today_series = {rn_s: dict() for rn_s in ("Bad unten", "B\u00fcro", "Bad oben", "Wohnzi", "Schlafzimmer")}
        for r_k, r_val in room_temps_now.items():
            entry = td_rooms.setdefault(r_k, {"min": r_val, "max": r_val})
            if r_val < float(entry["min"]): entry["min"] = round(r_val, 1)
            if r_val > float(entry["max"]): entry["max"] = round(r_val, 1)
        # Lueckenlose Tageswerte ab 00:00 Uhr direkt aus der Netatmo-Cloud nachladen
        try:
            _t0 = int(datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
            for hm in homes:
                hid = hm.get("id")
                hname = str(hm.get("name", "")).strip()
                if not hid or hname.lower() in ("ersatz", "mein haus"):
                    continue
                for rm in hm.get("rooms", []):
                    rid = rm.get("id")
                    if not rid:
                        continue
                    r_raw = str(rm.get("name", "")).strip()
                    d_n = hname if (hname and (not r_raw or (r_raw.lower() == "wohnzimmer" and hname.lower() != "wohnzimmer"))) else (r_raw or hname)
                    if "pelletsofen" in (r_raw + hname).lower() or "b\u00fcro" in (r_raw + hname).lower() or "buero" in (r_raw + hname).lower():
                        d_n = "B\u00fcro"
                    try:
                        gm_r = get_json(f"https://{host}/api/getroommeasure?home_id={urllib.parse.quote(hid)}&room_id={urllib.parse.quote(str(rid))}&scale=5min&type=temperature&date_begin={_t0}&optimize=false")
                        if not gm_r.get("body"):
                            gm_r = get_json(f"https://{host}/api/getroommeasure?home_id={urllib.parse.quote(hid)}&room_id={urllib.parse.quote(str(rid))}&scale=5min&type=temperature&date_begin={_t0}&optimize=false")
                        vals_r = list()
                        for ts_s, v in gm_r.get("body", dict()).items():
                            if isinstance(v, list) and v and v[0] is not None:
                                fv = round(float(v[0]), 1)
                                vals_r.append(fv)
                                if d_n in today_series:
                                    today_series[d_n][int(ts_s)] = fv
                        if vals_r:
                            e_r = td_rooms.setdefault(d_n, {"min": min(vals_r), "max": max(vals_r)})
                            e_r["min"] = round(min(float(e_r["min"]), min(vals_r)), 1)
                            e_r["max"] = round(max(float(e_r["max"]), max(vals_r)), 1)
                    except Exception:
                        pass
            if sz_dev_id:
                try:
                    gm_m = get_json(f"https://{host}/api/getmeasure?device_id={urllib.parse.quote(str(sz_dev_id))}{f"&module_id={urllib.parse.quote(str(sz_mod_id))}" if sz_mod_id else ""}&scale=5min&type=temperature&date_begin={_t0}&optimize=false")
                    vals_m = list()
                    for ts_s, v in gm_m.get("body", dict()).items():
                        if isinstance(v, list) and v and v[0] is not None:
                            fv = round(float(v[0]), 1)
                            vals_m.append(fv)
                            today_series["Schlafzimmer"][int(ts_s)] = fv
                    if vals_m:
                        e_m = td_rooms.setdefault("Schlafzimmer", {"min": min(vals_m), "max": max(vals_m)})
                        e_m["min"] = round(min(float(e_m["min"]), min(vals_m)), 1)
                        e_m["max"] = round(max(float(e_m["max"]), max(vals_m)), 1)
                except Exception:
                    pass
        except Exception:
            pass
        rhist = {k: rhist[k] for k in sorted(rhist.keys())[-30:]}
        json.dump(rhist, open(RHIST_FILE, "w", encoding="utf-8"))

        all_room_names = ["Bad unten", "B\u00fcro", "Bad oben", "Wohnzi", "Schlafzimmer"]

        th_cols = "".join(f"<th>{html.escape(rn)}<br><span style='font-weight:400;font-size:11px'>Tiefst / H&ouml;chst</span></th>" for rn in all_room_names)
        r_rows = []
        for dk in sorted(rhist.keys(), reverse=True):
            ds = datetime.strptime(dk, "%Y-%m-%d").strftime("%a %d.%m.%Y")
            for e, g in [("Mon","Mo"),("Tue","Di"),("Wed","Mi"),("Thu","Do"),("Fri","Fr"),("Sat","Sa"),("Sun","So")]:
                ds = ds.replace(e, g)
            cells = []
            for rn in all_room_names:
                rv = rhist[dk].get(rn)
                if rv and rv.get("min") is not None and rv.get("max") is not None:
                    cells.append(f"<td><span style='color:#0369a1'>{f1(rv['min'])}&deg;</span> / <b style='color:#c2410c'>{f1(rv['max'])}&deg;</b></td>")
                else:
                    cells.append("<td>-</td>")
            r_rows.append(f"<tr><td style='text-align:left;font-weight:600'>{ds}</td>{''.join(cells)}</tr>")

        now_ts_r = int(datetime.now(TZ).timestamp())
        for rk_n, rv_n in room_temps_now.items():
            if rk_n in today_series:
                today_series[rk_n][now_ts_r] = round(float(rv_n), 1)
        all_ts_r = sorted(set(ts_k for mp in today_series.values() for ts_k in mp.keys()))
        r_chart = ""
        if len(all_ts_r) >= 1:
            r_cols = (
                ("Bad unten", "#0284c7"),
                ("B\u00fcro", "#dc2626"),
                ("Bad oben", "#16a34a"),
                ("Wohnzi", "#d97706"),
                ("Schlafzimmer", "#9333ea"),
            )
            all_t_r = [tv_v for mp in today_series.values() for tv_v in mp.values()]
            if all_t_r:
                tmin_r = int(min(all_t_r)) - 1
                tmax_r = int(max(all_t_r)) + 2
                if tmax_r - tmin_r < 4: tmax_r = tmin_r + 4
                Wr, Hr, Lr, Rr, Tr, Br = 1260, 340, 64, 64, 22, 34
                pwr_r, phr_r = Wr - Lr - Rr, Hr - Tr - Br
                ts0, ts1 = all_ts_r[0], all_ts_r[-1]
                span_ts = max(1, ts1 - ts0)
                def x_r(t_val): return Lr + ((t_val - ts0) / span_ts) * pwr_r
                def y_r(v_val): return Tr + phr_r - ((v_val - tmin_r) / (tmax_r - tmin_r)) * phr_r
                grid_r, tips_r, lines_r = list(), list(), list()
                for st_i in range(6):
                    tv = tmin_r + (tmax_r - tmin_r) * st_i / 5.0
                    yy = y_r(tv)
                    grid_r.append(f"<line x1='{Lr}' y1='{yy:.1f}' x2='{Wr-Rr}' y2='{yy:.1f}' stroke='#e2e8f0'/><text x='{Lr-6}' y='{yy+4:.1f}' font-size='14' font-weight='700' text-anchor='end' fill='#475569'>{tv:.1f}&deg;C</text><text x='{Wr-Rr+6}' y='{yy+4:.1f}' font-size='14' font-weight='700' text-anchor='start' fill='#475569'>{tv:.1f}&deg;C</text>")
                step_lbl = max(1, len(all_ts_r) // 12)
                for idx_t, ts_v in enumerate(all_ts_r):
                    gx = x_r(ts_v)
                    tlbl = datetime.fromtimestamp(ts_v, TZ).strftime("%H:%M")
                    if idx_t % step_lbl == 0 or idx_t == len(all_ts_r) - 1:
                        grid_r.append(f"<line x1='{gx:.1f}' y1='{Tr}' x2='{gx:.1f}' y2='{Hr-Br}' stroke='#f1f5f9'/><text x='{gx:.1f}' y='{Hr-10}' font-size='13' font-weight='700' text-anchor='middle' fill='#475569'>{tlbl}</text>")
                    t_parts = list()
                    for rn_c, _ in r_cols:
                        mp_c = today_series.get(rn_c, dict())
                        if ts_v in mp_c:
                            t_parts.append(f"{rn_c}: {f1(mp_c[ts_v])}\u00b0C")
                        elif mp_c:
                            near_ts = min(mp_c.keys(), key=lambda k: abs(k - ts_v))
                            if abs(near_ts - ts_v) <= 1800:
                                t_parts.append(f"{rn_c}: {f1(mp_c[near_ts])}\u00b0C")
                    tips_r.append(json.dumps(f"Heute {tlbl} Uhr: " + (" | ".join(t_parts) if t_parts else "-")))
                for rn_c, col_c in r_cols:
                    mp_c = today_series.get(rn_c, dict())
                    pts = [f"{x_r(tk):.1f},{y_r(mp_c[tk]):.1f}" for tk in sorted(mp_c.keys())]
                    if len(pts) >= 2:
                        lines_r.append(f"<polyline fill='none' stroke='{col_c}' stroke-width='2.6' points='{' '.join(pts)}'/>")
                    elif len(pts) == 1:
                        cx_p, cy_p = pts[0].split(",")
                        lines_r.append(f"<circle cx='{cx_p}' cy='{cy_p}' r='4.5' fill='{col_c}'/>")
                leg_r = "<div style='margin:6px 0;font-size:12.5px'>" + " &nbsp; ".join(f"<b style='color:{c}'>&#9632; {html.escape(n)}</b>" for n, c in r_cols) + " &nbsp; <span style='color:#475569'>(Heutiger Tagesverlauf nach Uhrzeit)</span></div>"
                x_arr = ",".join(f"{x_r(tv):.1f}" for tv in all_ts_r)
                r_chart = (
                    f"{leg_r}<div id='hvR' style='background:#eff6ff;border:1px solid #bfdbfe;padding:6px 10px;border-radius:6px;font-size:12.5px;font-weight:600;color:#1e3a8a;margin-bottom:6px'>Maus &uuml;ber Grafik bewegen oder antippen f&uuml;r Uhrzeit-Werte...</div>"
                    f"<div class='nscr' style='max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:auto;border:1px solid #cbd5e1;border-radius:7px;background:#fff;margin-bottom:14px'>"
                    f"<svg id='svgR' viewBox='0 0 {Wr} {Hr}' width='{Wr}' height='{Hr}' style='width:{Wr}px;min-width:{Wr}px;max-width:none;height:auto;display:block;touch-action:pan-x pan-y' onmousemove='mvR(event)' ontouchmove='mvR(event)'>"
                    f"{''.join(grid_r)}{''.join(lines_r)}<line id='clR' x1='{Lr}' y1='{Tr}' x2='{Lr}' y2='{Hr-Br}' stroke='#1e3a8a' stroke-width='1.4' stroke-dasharray='3,3' style='display:none'/></svg></div>"
                    f"<script>const tR=[{','.join(tips_r)}],xR=[{x_arr}];function mvR(e){{const s=document.getElementById('svgR'),r=s.getBoundingClientRect(),cx=(e.touches?e.touches.item(0).clientX:e.clientX),x=(cx-r.left)*({Wr}/r.width);let idx=0,best=1e9;for(let i=0;i<xR.length;i++){{const d=Math.abs(xR[i]-x);if(d<best){{best=d;idx=i;}}}}const gx=xR[idx]||0,l=document.getElementById('clR');l.setAttribute('x1',gx);l.setAttribute('x2',gx);l.style.display='inline';document.getElementById('hvR').textContent=tR[idx];}}</script>"
                )

        r_html = (
            "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Raumtemperaturen Tages-Min/Max</title><style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:14px;max-width:980px}"
            "h2{color:#1e3a8a;margin:6px 0}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin-top:10px}"
            "th{background:#9a3412;color:#fff;padding:7px 8px;text-align:right}td{padding:6px 8px;text-align:right;border-bottom:1px solid #e2e8f0}"
            "tr:nth-child(even){background:#f8fafc}.nscr::-webkit-scrollbar{height:12px}.nscr::-webkit-scrollbar-track{background:#e2e8f0;border-radius:6px}.nscr::-webkit-scrollbar-thumb{background:#64748b;border-radius:6px}</style></head><body>"
            "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div>"
            f"{r_chart}<h2>Innentemperaturen: Tagestiefst- &amp; Tagesh&ouml;chstwerte (&deg;C)</h2><div style='font-size:12.5px;color:#475569;margin-bottom:8px'>Stand: <b>{now_s}</b> (5 R&auml;ume)</div>"
            f"<div class='nscr' style='max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:auto'><table style='min-width:1260px'><thead><tr><th style='text-align:left'>Tag</th>{th_cols}</tr></thead><tbody>{''.join(r_rows)}</tbody></table></div></body></html>"
        )
        open("site/raumklima_vergleich.html", "w", encoding="utf-8").write(r_html)
        RCACHE_FILE = "site/.netatmo_rooms_cache.json"
        rcache = json.load(open(RCACHE_FILE, "r", encoding="utf-8")) if os.path.exists(RCACHE_FILE) else {}
        for _ri in room_items:
            _m_rn = re.search(r"<b>([^<]+):</b>", _ri)
            if _m_rn:
                rcache[_m_rn.group(1).strip()] = _ri
        if rcache:
            json.dump(rcache, open(RCACHE_FILE, "w", encoding="utf-8"))
            room_items = list(rcache.values())
        if room_items:
            therm_box = (
                f"<div class='netatmo-therm' style='background:#fff7ed;border:1px solid #fdba74;border-radius:7px;padding:9px 11px;margin-bottom:10px;font-size:13px;color:#7c2d12'>"
                f"<div style='display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:#9a3412;margin-bottom:4px'>"
                f"<a href='raumklima_vergleich.html' target='_blank' style='text-decoration:none;color:#9a3412'><b>Netatmo Raumklima &amp; Heizung</b> &bull; Stand {now_s}</a>"
                f"<a href='thermostat_steuerung.html' target='_blank' style='text-decoration:none;background:#ea580c;color:#fff;padding:2px 8px;border-radius:4px;font-weight:600'>Heizung &amp; Programme</a></div>"
                f"<a href='raumklima_vergleich.html' target='_blank' style='display:block;text-decoration:none;color:inherit'>{''.join(room_items)}</a></div>"
            )
            open("site/.netatmo_therm_box.html", "w", encoding="utf-8").write(therm_box)
            print(f"Netatmo Raumklima OK ({len(room_items)} Raeume).")
    except Exception as ex_th:
        print("Netatmo Thermostate Fehler:", ex_th)

    try:
        sc_json = json.dumps(room_schedules if 'room_schedules' in locals() else {}, ensure_ascii=False)
        ctrl_html = (
            "<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Netatmo Heizung &amp; Programme</title>"
            "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:15px;max-width:520px}.card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;margin-bottom:12px}h2{color:#9a3412;margin:0 0 10px 0;font-size:18px}label{display:block;font-weight:600;margin:10px 0 4px 0;font-size:13px;color:#334155}select,input{width:100%;padding:9px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}button.send{width:100%;margin-top:14px;padding:11px;background:#ea580c;color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:700;cursor:pointer}button.send.blue{background:#1e3a8a}button.send:disabled{background:#94a3b8}.msg{margin-top:10px;font-size:13.5px;font-weight:600}</style></head><body>"
            "<div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Cockpit</a></div>"
            "<div class='card'><h2>1. Heizprogramm wechseln</h2><label for='s_raum'>Raum</label><select id='s_raum' onchange='updScheds()'><option value='B\u00fcro'>B\u00fcro</option><option value='Bad oben'>Bad oben</option><option value='Wohnzi'>Wohnzi</option><option value='Bad unten'>Bad unten</option></select>"
            "<label for='s_prog'>Heizprogramm (mit deinen Heizzeiten)</label><select id='s_prog'></select>"
            "<button class='send blue' id='s_btn' onclick='sendSched()'>Heizprogramm aktivieren</button><div class='msg' id='s_msg'></div></div>"
            "<div class='card'><h2>2. Manuellen Sollwert einstellen</h2><label for='raum'>Raum</label><select id='raum'><option value='B\u00fcro'>B\u00fcro</option><option value='Bad oben'>Bad oben</option><option value='Wohnzi'>Wohnzi</option><option value='Bad unten'>Bad unten</option></select>"
            "<label for='temp'>Zieltemperatur / Modus</label><select id='temp'><option value='Zeitplan (Automatik)'>Zeitplan (Automatik)</option><option value='13.0'>13,0 &deg;C</option><option value='14.0'>14,0 &deg;C</option><option value='15.0'>15,0 &deg;C</option><option value='16.0'>16,0 &deg;C</option><option value='17.0'>17,0 &deg;C</option><option value='18.0'>18,0 &deg;C</option><option value='18.5'>18,5 &deg;C</option><option value='19.0'>19,0 &deg;C</option><option value='19.5'>19,5 &deg;C</option><option value='20.0'>20,0 &deg;C</option><option value='20.5'>20,5 &deg;C</option><option value='21.0' selected>21,0 &deg;C</option><option value='21.5'>21,5 &deg;C</option></select>"
            "<label for='dauer'>Dauer (bei manueller Temperatur)</label><select id='dauer'><option value='1'>1 Stunde</option><option value='2'>2 Stunden</option><option value='3' selected>3 Stunden</option><option value='6'>6 Stunden</option><option value='12'>12 Stunden</option></select>"
            "<button class='send' id='btn' onclick='sendCmd()'>Sollwert an Thermostat senden</button><div class='msg' id='msg'></div></div>"
            "<div class='card' style='background:#f8fafc'><label for='tok'>Einmaliger Ger&auml;te-Token (lokal gespeichert)</label><input type='password' id='tok' placeholder='github_pat_...' onchange='saveTok()'></div>"
            f"<script>const SC_DATA={sc_json};const tokEl=document.getElementById('tok');tokEl.value=localStorage.getItem('gh_wetter_pat')||'';function saveTok(){{localStorage.setItem('gh_wetter_pat',tokEl.value.trim());}}"
            "function updScheds(){const rm=document.getElementById('s_raum').value,sel=document.getElementById('s_prog'),arr=SC_DATA[rm]||[];sel.innerHTML='';if(!arr.length){sel.innerHTML='<option value=\"\">Keine Programme gefunden</option>';return;}arr.forEach(s=>{const o=document.createElement('option');o.value=s.id;o.textContent=s.name+(s.selected?' (aktiv)':'');if(s.selected)o.selected=true;sel.appendChild(o);});}updScheds();"
            "async function sendSched(){saveTok();const pat=tokEl.value.trim(),msg=document.getElementById('s_msg'),btn=document.getElementById('s_btn'),sid=document.getElementById('s_prog').value;if(!pat||!sid){msg.style.color='#b91c1c';msg.textContent='Bitte Token und Programm pruefen.';return;}const u=location.hostname.split('.')[0],rp=location.pathname.split('/')[1]||'Wetter',apiUrl=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_schedule.yml','dispatches'].join('/');btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Wechsle Heizprogramm...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{raum:document.getElementById('s_raum').value,schedule_id:sid}})});if(r.status===204){msg.style.color='#15803d';msg.textContent='Heizprogramm gewechselt! Startseite aktualisiert in 38 Sek...';setTimeout(()=>{location.href='index.html?r='+Date.now();},38000);}else{msg.style.color='#b91c1c';msg.textContent='Fehler '+r.status;btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Fehler: '+e;btn.disabled=false;}}"
            "async function sendCmd(){saveTok();const pat=tokEl.value.trim(),msg=document.getElementById('msg'),btn=document.getElementById('btn');if(!pat){msg.style.color='#b91c1c';msg.textContent='Bitte zuerst unten den Token eintragen.';return;}const u=location.hostname.split('.')[0],rp=location.pathname.split('/')[1]||'Wetter',apiUrl=location.protocol+'//'+['api','github','com'].join('.')+['','repos',u,rp,'actions','workflows','set_thermostat.yml','dispatches'].join('/');btn.disabled=true;msg.style.color='#0369a1';msg.textContent='Sende Befehl an Thermostat...';try{const r=await fetch(apiUrl,{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{raum:document.getElementById('raum').value,zieltemperatur:document.getElementById('temp').value,dauer_stunden:document.getElementById('dauer').value}})});if(r.status===204){msg.style.color='#15803d';msg.textContent='Befehl angenommen! Startseite aktualisiert sich in 25 Sekunden...';setTimeout(()=>{location.href='index.html';},25000);}else{const txt=await r.text();msg.style.color='#b91c1c';msg.textContent='Fehler ('+r.status+'): '+txt.slice(0,120);btn.disabled=false;}}catch(e){msg.style.color='#b91c1c';msg.textContent='Netzwerkfehler: '+e;btn.disabled=false;}}</script></body></html>"
        )
        open("site/thermostat_steuerung.html", "w", encoding="utf-8").write(ctrl_html)
    except Exception:
        pass

    if os.path.exists("site/index.html"):
        idx = open("site/index.html", "r", encoding="utf-8").read()
        idx = re.sub(r"<a class='netatmo-live'.*?</a>\s*", "", idx, flags=re.S)
        idx = re.sub(r"<(?:div|a) class='netatmo-therm'.*?</(?:div|a)>\s*", "", idx, flags=re.S)
        idx = re.sub(r"<a class='e3dc-live'.*?</a>\s*", "", idx, flags=re.S)
        _dr_card = live_cards.get("Driedorf", "")
        if not _dr_card and os.path.exists("site/.netatmo_dr_cache.html"):
            _dr_card = open("site/.netatmo_dr_cache.html", "r", encoding="utf-8").read()
        _th_card = therm_box if therm_box else (open("site/.netatmo_therm_box.html", "r", encoding="utf-8").read() if os.path.exists("site/.netatmo_therm_box.html") else "")
        _e3_card = open("site/.e3dc_box.html", "r", encoding="utf-8").read() if os.path.exists("site/.e3dc_box.html") else ""
        _stack = "\n      ".join([x for x in [_dr_card, _th_card, _e3_card] if x])
        if _stack and "<h2>Driedorf</h2>" in idx:
            idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + _stack, 1)
        _gm_card = next((v for k, v in live_cards.items() if "gmain" in k.lower()), "")
        if _gm_card:
            open("site/.netatmo_gm_cache.html", "w", encoding="utf-8").write(_gm_card)
        elif os.path.exists("site/.netatmo_gm_cache.html"):
            _gm_card = open("site/.netatmo_gm_cache.html", "r", encoding="utf-8").read()
        _fc = open('site/.fb_gmain_box.html', 'r', encoding='utf-8').read() if os.path.exists('site/.fb_gmain_box.html') else ''
        _ob = open('site/.obi_gmain_box.html', 'r', encoding='utf-8').read() if os.path.exists('site/.obi_gmain_box.html') else ''
        if "<h2>Bayerisch Gmain</h2>" in idx:
            idx = re.sub(r"<a[^>]*href='netatmo_gmain\.html'.*?</a>\s*", "", idx, flags=re.S)
            idx = re.sub(r"<!--FB_GMAIN_START-->.*?<!--FB_GMAIN_END-->\s*|<div class='fb-gmain-therm'.*?</a></div>\s*", "", idx, flags=re.S)
            idx = re.sub(r"<a class='obi-gmain'.*?</a>\s*", "", idx, flags=re.S)
            _gm_stack = "\n      ".join([x for x in [_gm_card, _fc, _ob] if x])
            if _gm_stack:
                idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + _gm_stack, 1)
        open("site/index.html", "w", encoding="utf-8").write(idx)

print(f"Netatmo Live & Historie OK ({len(live_cards)} Stationen).")