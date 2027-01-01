import re
import os, math, zipfile, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
URL = "https://" + "opendata.dwd" + ".de/weather/local_forecasts/mos/MOSMIX_S/all_stations/kml/MOSMIX_S_LATEST_240.kmz"
KMZ = "/tmp/mosmix_s.kmz"

STATIONS = {
    "L409": {"name": "Driedorf (L409)", "out": "site/mosmix_s_driedorf.html", "lat": 50.63, "lon": 8.17, "kwp": 13.75},
    "P991": {"name": "Bayerisch Gmain (P991)", "out": "site/mosmix_s_gmain.html", "lat": 47.72, "lon": 12.90, "kwp": 0.0}
}
DIRS = ["N","NNO","NO","ONO","O","OSO","SO","SSO","S","SSW","SW","WSW","W","WNW","NW","NNW"]
WW = {0:"Klar",1:"Heiter",2:"Wolkig",3:"Bedeckt",4:"Rauch/Dunst",5:"Trockener Dunst",10:"Feuchter Dunst",11:"Bodennebel",12:"Bodennebel",17:"Gewitter (trocken)",18:"Sturmb&ouml;en",19:"Trombe",20:"Spr&uuml;hregen (abklingend)",21:"Regen (abklingend)",22:"Schneefall (abklingend)",23:"Schneeregen (abklingend)",24:"Glatteisregen (abklingend)",25:"Regenschauer (abklingend)",26:"Schneeschauer (abklingend)",27:"Graupelschauer (abklingend)",28:"Nebel (aufl&ouml;send)",29:"Gewitter (abklingend)",40:"Nebel in der Ferne",41:"Nebelschwaden",42:"Nebel (aufl&ouml;send)",43:"Nebel (aufl&ouml;send)",44:"Nebel",45:"Nebel",46:"Nebel (verdichtend)",47:"Nebel (verdichtend)",48:"Reifnebel",49:"Reifnebel",50:"Leichter Spr&uuml;hregen",51:"Leichter Spr&uuml;hregen",52:"M&auml;&szlig;iger Spr&uuml;hregen",53:"M&auml;&szlig;iger Spr&uuml;hregen",54:"Starker Spr&uuml;hregen",55:"Starker Spr&uuml;hregen",56:"Leichter gefr. Spr&uuml;hregen",57:"Starker gefr. Spr&uuml;hregen",58:"Spr&uuml;hregen mit Regen",59:"Starker Spr&uuml;hregen mit Regen",60:"Leichter Regen",61:"Leichter Regen",62:"M&auml;&szlig;iger Regen",63:"M&auml;&szlig;iger Regen",64:"Starker Regen",65:"Starker Regen",66:"Leichter gefrierender Regen",67:"Starker gefrierender Regen",68:"Leichter Schneeregen",69:"Starker Schneeregen",70:"Leichter Schneefall",71:"Leichter Schneefall",72:"M&auml;&szlig;iger Schneefall",73:"M&auml;&szlig;iger Schneefall",74:"Starker Schneefall",75:"Starker Schneefall",76:"Eisnadeln",77:"Schneegriesel",78:"Schneekristalle",79:"Eisk&ouml;rner",80:"Leichter Regenschauer",81:"M&auml;&szlig;iger/starker Regenschauer",82:"Heftiger Regenschauer",83:"Leichter Schneeregenschauer",84:"Starker Schneeregenschauer",85:"Leichter Schneeschauer",86:"Starker Schneeschauer",87:"Leichter Graupelschauer",88:"Starker Graupelschauer",89:"Leichter Hagelschauer",90:"Starker Hagelschauer",91:"Leichter Regen (nach Gewitter)",92:"Starker Regen (nach Gewitter)",93:"Leichter Schnee (nach Gewitter)",94:"Starker Schnee (nach Gewitter)",95:"Gewitter",96:"Gewitter mit Hagel",97:"Starkes Gewitter",98:"Gewitter mit Staubsturm",99:"Schweres Gewitter mit Hagel"}

import json

def get_700hpa_dirs(lat, lon):
    out = {}
    try:
        u = "https://api.open-meteo.com/v1/forecast?latitude=" + str(lat) + "&longitude=" + str(lon) + "&hourly=wind_direction_700hPa&timezone=Europe%2FBerlin&forecast_days=4"
        raw = json.loads(urllib.request.urlopen(u, timeout=6).read().decode("utf-8"))
        d_gen = ["Norden","Nord-Nordosten","Nordosten","Ost-Nordosten","Osten","Ost-S&uuml;dosten","S&uuml;dosten","S&uuml;d-S&uuml;dosten","S&uuml;den","S&uuml;d-S&uuml;dwesten","S&uuml;dwesten","West-S&uuml;dwesten","Westen","West-Nordwesten","Nordwesten","Nord-Nordwesten"]
        ts_l = raw.get("hourly", {}).get("time", [])
        wd_l = raw.get("hourly", {}).get("wind_direction_700hPa", [])
        for t_s, deg in zip(ts_l, wd_l):
            if deg is not None:
                out[t_s] = d_gen[int(round((float(deg) % 360) / 22.5)) % 16]
    except Exception:
        pass
    return out

_DWD_CAP_RAW = None
def get_dwd_warn_html(sid, loc_name):
    if True:
        try:
            import warnungen_sync as _ws
            return _ws.build_warn_cards(sid, loc_name)
        except Exception:
            pass
    global _DWD_CAP_RAW
    import io, html
    pat = r"(?:806532004|06532004|106532000|Driedorf)" if sid == "L409" else r"(?:809172115|09172115|109172000|Bayerisch Gmain)"
    hits = []
    seen = set()
    try:
        if _DWD_CAP_RAW is None:
            _DWD_CAP_RAW = urllib.request.urlopen("https://" + ".".join(("opendata","dwd","de")) + "/weather/alerts/cap/COMMUNEUNION_DWD_STAT/Z_CAP_C_EDZW_LATEST_PVW_STATUS_PREMIUMDWD_COMMUNEUNION_DE.zip", timeout=12).read()
        zf = zipfile.ZipFile(io.BytesIO(_DWD_CAP_RAW))
        for zn in zf.namelist():
            if not zn.lower().endswith(".xml"):
                continue
            xb = zf.read(zn)
            xs = xb.decode("utf-8", "ignore")
            if not re.search(pat, xs, re.I):
                continue
            root = ET.fromstring(xb)
            for inf in root.iter():
                if inf.tag.endswith("info"):
                    lang = ""
                    vals = {}
                    for ch in inf:
                        tg = ch.tag.split("}")[-1]
                        if tg in ("language", "headline", "event", "description", "instruction", "severity", "effective", "onset", "expires"):
                            vals[tg] = (ch.text or "").strip()
                    if vals.get("language") and not vals["language"].lower().startswith("de"):
                        continue
                    hl = vals.get("headline") or vals.get("event") or "DWD-Wetterwarnung"
                    key = (hl, vals.get("onset", ""), vals.get("expires", ""))
                    if key in seen:
                        continue
                    seen.add(key)
                    hits.append(vals)
    except Exception:
        pass
    if hits:
        cards = []
        for w in hits:
            sev = w.get("severity", "").lower()
            bg = "#fee2e2;border-color:#dc2626;color:#7f1d1d" if sev in ("severe", "extreme") else "#fef3c7;border-color:#d97706;color:#78350f"
            hl = html.escape(w.get("headline") or w.get("event") or "DWD-Wetterwarnung")
            von = w.get("onset") or w.get("effective") or ""
            bis = w.get("expires") or ""
            try:
                if von: von = datetime.fromisoformat(von).astimezone(TZ).strftime("%d.%m. %H:%M")
            except Exception: pass
            try:
                if bis: bis = datetime.fromisoformat(bis).astimezone(TZ).strftime("%d.%m. %H:%M")
            except Exception: pass
            t_rng = f"{von} &ndash; {bis} Uhr" if (von or bis) else "aktuell"
            desc = html.escape(w.get("description", "")).replace("\n", "<br>")
            inst = f"<div style='margin-top:6px;font-style:italic'>{html.escape(w['instruction']).replace(chr(10), '<br>')}</div>" if w.get("instruction") else ""
            cards.append(f"<div style='background:{bg};border-left:5px solid;padding:8px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px'><div><b style='font-size:15px'>&#9888; {hl}</b> ({html.escape(loc_name)}) &bull; <b>G&uuml;ltig: {t_rng}</b></div><details style='margin-top:4px;cursor:pointer'><summary style='font-weight:600'>Offiziellen Warntext &amp; Hinweise anzeigen</summary><div style='margin-top:6px;line-height:1.45'>{desc}{inst}</div></details></div>")
        return "".join(cards)
    return f"<div style='background:#f0fdf4;border-left:5px solid #22c55e;color:#166534;padding:7px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px;font-weight:600'>&#10003; Keine amtlichen DWD-Wetterwarnungen f&uuml;r {html.escape(loc_name)}</div>"

def get_snow_depth(lat, lon):
    res = {}
    try:
        host = "api." + "open-meteo" + ".com"
        u = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&models=ecmwf_ifs025,gfs_seamless&hourly=snow_depth&forecast_days=11&timezone=Europe%2FBerlin"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            j = json.loads(r.read().decode("utf-8"))
        h = j.get("hourly", {})
        ts_h = h.get("time", [])
        s_ifs = h.get("snow_depth_ecmwf_ifs025", [])
        s_gfs = h.get("snow_depth_gfs_seamless", [])
        for idx, t_str in enumerate(ts_h):
            vals = []
            if idx < len(s_ifs) and s_ifs[idx] is not None: vals.append(float(s_ifs[idx]) * 100.0)
            if idx < len(s_gfs) and s_gfs[idx] is not None: vals.append(float(s_gfs[idx]) * 100.0)
            if vals:
                res[t_str[:13]] = round(sum(vals) / len(vals), 1)
    except Exception:
        pass
    return res

def f1(v, d=1): return "-" if v is None else f"{v:.{d}f}".replace(".", ",")

def calc_rh(t, td):
    if t is None or td is None: return None
    es = 6.112 * math.exp((17.62 * t) / (243.12 + t))
    e = 6.112 * math.exp((17.62 * td) / (243.12 + td))
    return max(0.0, min(100.0, 100.0 * (e / es)))

def pv_kw(dt, t2, rad, rr, ww, lat, lon, kwp):
    if kwp <= 0 or not rad or rad <= 0: return 0.0
    ghi = rad / 3.6
    doy = dt.timetuple().tm_yday
    decl = math.radians(23.44 * math.sin(math.radians((360/365)*(doy-81))))
    lr = math.radians(lat)
    b = math.radians((360/365)*(doy-81))
    eot = 9.87*math.sin(2*b) - 7.53*math.cos(b) - 1.5*math.sin(b)
    uh = dt.astimezone(timezone.utc).hour + dt.astimezone(timezone.utc).minute/60 - 0.5
    sh = uh + lon/15 + eot/60
    ha = math.radians(15*(sh-12))
    sa = math.sin(lr)*math.sin(decl) + math.cos(lr)*math.cos(decl)*math.cos(ha)
    if sa <= 0.03: return 0.0
    alt = math.asin(min(1.0, sa))
    caz = (math.sin(decl)-math.sin(alt)*math.sin(lr))/max(0.001, math.cos(alt)*math.cos(lr))
    az = math.acos(max(-1.0, min(1.0, caz)))
    if sh > 12: az = 2*math.pi - az
    tl = math.radians(35.0)
    aoi = math.sin(alt)*math.cos(tl) + math.cos(alt)*math.sin(tl)*math.cos(az-math.pi)
    rat = max(0.2, min(3.2, aoi/max(0.08, sa)))
    kt = max(0.0, min(1.2, ghi/max(30.0, 1050.0*sa)))
    ds = 1.0 if kt <= 0.22 else (1.0 - 0.85*((kt-0.22)/0.58) if kt < 0.80 else 0.15)
    df = 1.25 if (rr and rr > 0.1) else (1.85 if (ww and 40 <= ww <= 49) else 1.55)
    gti = ghi * ((1-ds)*rat + ds*df)
    tc = (t2 if t2 is not None else 10.0) + (gti/800)*22
    tf = max(0.75, min(1.08, 1.0 - 0.0038*(tc-25)))
    sf = 0.25 if (ww and 70 <= ww <= 79 and (t2 is None or t2 <= 1.0)) else 1.0
    return round(min(kwp, kwp*(gti/1000)*0.82*tf*sf), 2)

os.makedirs("site", exist_ok=True)
import subprocess, sys; r=subprocess.run(["curl","-fsSL","--retry","2","--retry-delay","2","--connect-timeout","10","-Y","250000","-y","8","--max-time","35","-o",KMZ,URL]);
if r.returncode!=0: print("DWD MOSMIX_S Timeout - behalte Cache-Stand"); sys.exit(0)
ts, issue, found, meta = [], "", {}, {}
with zipfile.ZipFile(KMZ) as zf:
    kml = [n for n in zf.namelist() if n.endswith(".kml")][0]
    with zf.open(kml) as st:
        in_pm, cid, cdata, cpar = False, None, {}, None
        for ev, el in ET.iterparse(st, events=("start","end")):
            tag = el.tag.split("}")[-1]
            if ev == "end" and tag == "IssueTime" and el.text:
                issue = datetime.fromisoformat(el.text.strip().replace("Z","+00:00")).astimezone(TZ).strftime("%d.%m.%Y %H:%M Uhr")
            elif ev == "end" and tag == "TimeStep" and el.text:
                ts.append(datetime.fromisoformat(el.text.strip().replace("Z","+00:00")).astimezone(TZ))
            elif ev == "start" and tag == "Placemark":
                in_pm, cid, cdata = True, None, {}
            elif in_pm and ev == "end" and tag == "name" and el.text:
                cid = el.text.strip()
            elif in_pm and ev == "start" and tag == "Forecast" and cid in STATIONS:
                for k, v in el.attrib.items():
                    if k.endswith("elementName"): cpar = v
            elif in_pm and ev == "end" and tag == "value" and cpar and el.text:
                cdata[cpar] = [None if x=="-" else float(x) for x in el.text.split()]
                cpar = None
            elif in_pm and ev == "end" and tag == "coordinates" and cid in STATIONS and el.text:
                pts = [float(x) for x in el.text.strip().split(",")]
                if len(pts) >= 3: meta[cid] = f"{pts[1]:.2f}&deg;N, {pts[0]:.2f}&deg;E &bull; {int(round(pts[2]))} m &uuml;. NN"
            elif ev == "end" and tag == "Placemark":
                if cid in STATIONS: found[cid] = cdata
                in_pm = False
                el.clear()
                if len(found) == len(STATIONS): break

now = datetime.now(TZ)
idx_boxes = {}
for sid, cfg in STATIONS.items():
    if sid not in found: continue
    d = found[sid]; sd_map = get_snow_depth(cfg["lat"], cfg["lon"]); w700_map = get_700hpa_dirs(cfg["lat"], cfg["lon"])
    def g(p, i, m=""):
        a = d.get(p)
        if not a or i >= len(a) or a[i] is None: return None
        v = a[i]
        return v-273.15 if m=="C" else (v*3.6 if m=="W" else (v/100 if m=="P" else (v/60 if m=="M" else (v/1000 if m=="K" else v))))
    rows, days = [], {}
    for i, dt in enumerate(ts):
        t2, td = g("TTT",i,"C"), g("Td",i,"C")
        rh = calc_rh(t2, td)
        ff, fx, dd = g("FF",i,"W"), g("FX1",i,"W"), g("DD",i)
        wd = DIRS[int(((dd+11.25)%360)//22.5)] if dd is not None else "-"
        pr, rr, sn = g("PPPP",i,"P"), g("RR1c",i) or 0.0, g("RRS1c",i) or 0.0
        so, rad = g("SunD1",i,"M") or 0.0, g("Rad1h",i)
        cl, cl_low = g("N",i), g("Nl",i) if g("Nl",i) is not None else g("N05",i)
        vis = g("VV",i,"K")
        wp, ws, wt, wz, wm = g("wwP",i), g("wwS",i), g("wwT",i), g("wwZ",i), g("wwM",i)
        wi = int(g("ww",i)) if g("ww",i) is not None else None
        wt_txt = WW.get(wi, f"ww {wi}" if wi is not None else "-")
        pv_raw = pv_kw(dt, t2, rad, rr, wi, cfg["lat"], cfg["lon"], cfg["kwp"]); sd_cm = sd_map.get(dt.strftime("%Y-%m-%dT%H")); sn_k = 0.05 if (sd_cm is not None and sd_cm >= 2.0 and (t2 is None or t2 <= 1.5)) else (0.35 if (sd_cm is not None and sd_cm >= 2.0) else (0.20 if (sd_cm is not None and sd_cm >= 0.8 and (t2 is None or t2 <= 2.0)) else 1.0)); pv = round(pv_raw * sn_k, 2)
        rows.append((dt,t2,rh,wd,ff,fx,pr,so,rr,sn,wp,ws,wt,wz,wm,vis,cl,cl_low,wt_txt,pv,sd_cm))
        dk = dt.strftime("%Y-%m-%d")
        days.setdefault(dk, {"l":dt.strftime("%a %d.%m."),"min":99,"max":-99,"rr":0,"sn":0,"so":0,"pv":0,"fx":0,"wp":0,"sd":None,"ww":[],"prs":[],"wds":{}})
        dy = days[dk]
        if t2 is not None: dy["min"], dy["max"] = min(dy["min"],t2), max(dy["max"],t2)
        if fx is not None: dy["fx"] = max(dy["fx"],fx)
        if wp is not None: dy["wp"] = max(dy["wp"],wp)
        if pr is not None: dy["prs"].append(float(pr))
        if wd != "-": dy["wds"][wd] = dy["wds"].get(wd, 0) + 1
        dy["rr"] += rr; dy["sn"] += sn; dy["sd"] = sd_cm if (sd_cm is not None and (dy["sd"] is None or sd_cm > dy["sd"])) else dy["sd"]; dy["so"] += so/60; dy["pv"] += pv; dy["pv_raw"] = dy.get("pv_raw", 0.0) + pv_raw
        if wt_txt != "-" and wt_txt not in dy["ww"]: dy["ww"].append(wt_txt)

    fut = [r for r in rows if r[0] >= now.replace(minute=0,second=0,microsecond=0)][:72]
    d_keys = sorted(days.keys())
    def day_report(dk, prefix, is_today):
        if not dk or dk not in days: return ""
        dy = days[dk]
        d_rows = [r for r in rows if r[0].strftime("%Y-%m-%d") == dk]
        w_morn, w_aft, r_types, r_phases, neb_phases = "", "", [], [], []
        n_morn, n_aft, wd_cnt = [], [], {}
        max_boe, max_rr_h, max_cl_low = 0.0, 0.0, 0.0
        for r in d_rows:
            dt, t2, rh, wd, ff, fx, pr, so, rr, sn, _1, _2, _3, _4, _5, vis, cl, cl_low, wt_txt, pv, sd_cm = r[:21]
            h = dt.hour
            if cl is not None:
                if 6 <= h <= 12: n_morn.append(cl)
                if 13 <= h <= 19: n_aft.append(cl)
            if cl_low is not None: max_cl_low = max(max_cl_low, cl_low)
            ph = "fr&uuml;h" if h < 6 else ("vormittags" if h < 12 else ("nachmittags" if h < 18 else "abends/nachts"))
            fut = (not is_today) or (dt >= now.replace(minute=0, second=0, microsecond=0))
            if fut and ("Nebel" in wt_txt or (vis is not None and vis < 1.2)) and ph not in neb_phases:
                neb_phases.append(ph)
            if rr > max_rr_h: max_rr_h = rr
            if fut and (rr > 0.05 or sn > 0.05) and ph not in r_phases:
                r_phases.append(ph)
            if wt_txt != "-":
                if 6 <= h <= 12 and not w_morn: w_morn = wt_txt.lower()
                if 13 <= h <= 18 and not w_aft: w_aft = wt_txt.lower()
                if any(k in wt_txt for k in ("Spr&uuml;hregen","Regen","Starkregen","Schauer","Schneeregen","Glatteis","Gewitter")) and wt_txt not in r_types:
                    r_types.append(wt_txt)
            if wd != "-": wd_cnt[wd] = wd_cnt.get(wd, 0) + 1
            if fx is not None and fx > max_boe: max_boe = fx

        avg_m = sum(n_morn)/len(n_morn) if n_morn else None
        avg_a = sum(n_aft)/len(n_aft) if n_aft else None
        w_trend = ""
        if avg_m is not None and avg_a is not None:
            if (avg_a - avg_m) >= 25: w_trend = "zunehmende Bew&ouml;lkung"
            elif (avg_m - avg_a) >= 25: w_trend = "zunehmende Auflockerung"

        top_wd = max(wd_cnt, key=wd_cnt.get) if wd_cnt else ""
        aus_wd = f" aus {top_wd}" if top_wd else ""
        w_all = " sp&auml;ter ".join(dy["ww"][:4]).lower() if dy["ww"] else "wechselhaft"
        use_split = (not is_today) or (now.hour < 13)
        if use_split and w_morn and w_aft and w_trend and "nebel" not in w_morn and "nebel" not in w_aft:
            verlauf = f"vormittags {w_morn}, nachmittags {w_trend} ({w_aft})"
        elif use_split and w_morn and w_aft and w_morn != w_aft:
            verlauf = f"vormittags {w_morn}, nachmittags {w_aft}"
        elif use_split and w_morn and w_aft:
            verlauf = f"ganzt&auml;gig {w_morn}"
        elif use_split and w_morn:
            verlauf = f"&uuml;berwiegend {w_morn}"
        elif w_trend:
            verlauf = f"im weiteren Verlauf {w_trend} ({w_all})"
        else:
            verlauf = f"im weiteren Verlauf {w_all}"
        if neb_phases and "nebel" not in verlauf:
            verlauf += f", {' und '.join(neb_phases)} neblig"

        wann_rr = f"vor allem {' und '.join(r_phases)} " if 0 < len(r_phases) < 4 else ("ganzt&auml;gig " if len(r_phases) == 4 else "zeitweise ")
        r_sum, s_sum = round(dy["rr"], 1), round(dy["sn"], 1)
        r_joined = "/".join(r_types)
        rr_700 = {}
        for rx in [r for r in rows if r[0].strftime("%Y-%m-%d") == dk]:
            if (rx[8] and rx[8] > 0.05) or (rx[9] and rx[9] > 0.05):
                d7 = w700_map.get(rx[0].strftime("%Y-%m-%dT%H:00"))
                if d7: rr_700[d7] = rr_700.get(d7, 0) + 1
        d7_txt = f", aus {max(rr_700, key=rr_700.get)} heranziehend" if rr_700 else ""
        if "Glatteis" in r_joined:
            n_str = f"Vorsicht: Es f&auml;llt {wann_rr}gefrierender Regen mit Glatteisgefahr ({f1(r_sum)} mm{d7_txt})."
        elif r_sum > 0 and s_sum > 0:
            n_str = f"Es f&auml;llt {wann_rr}teils Schneeregen, teils Schnee ({f1(r_sum)} mm Regen, {f1(s_sum)} mm Schnee{d7_txt})."
        elif s_sum > 0:
            n_str = f"Es f&auml;llt {wann_rr}etwas Schnee ({f1(s_sum)} mm{d7_txt})."
        elif r_sum > 0:
            if "Starkregen" in r_joined or max_rr_h >= 5.0:
                n_str = f"Es f&auml;llt {wann_rr}kr&auml;ftiger Regen bzw. Starkregen ({f1(r_sum)} mm{d7_txt})."
            elif "Gewitter" in r_joined:
                n_str = f"Es ziehen {wann_rr}einzelne Gewitter mit kr&auml;ftigen Schauern durch ({f1(r_sum)} mm{d7_txt})."
            elif "Schauer" in r_joined:
                n_str = f"Es ziehen {wann_rr}einzelne Schauer durch ({f1(r_sum)} mm{d7_txt})."
            elif "Spr&uuml;hregen" in r_joined and r_sum < 1.5:
                n_str = f"Es f&auml;llt {wann_rr}leichter Spr&uuml;hregen ({f1(r_sum)} mm{d7_txt})."
            elif r_sum < 0.6:
                n_str = f"Vereinzelt f&auml;llt {wann_rr}etwas leichter Regen bzw. Nieselregen ({f1(r_sum)} mm{d7_txt})."
            elif r_sum >= 8.0:
                n_str = f"Es f&auml;llt {wann_rr}l&auml;nger anhaltender, ergiebiger Regen ({f1(r_sum)} mm{d7_txt})."
            else:
                n_str = f"Es f&auml;llt {wann_rr}leichter bis m&auml;&szlig;iger Regen ({f1(r_sum)} mm{d7_txt})."
        elif max_cl_low >= 80:
            n_str = "Es bleibt weitgehend trocken, aus dichten tiefen Wolken ist aber lokal leichter Spr&uuml;h-/Nieselregen m&ouml;glich."
        else:
            n_str = "Es bleibt weitgehend trocken."

        so_str = f" Die Sonne scheint rund {f1(dy['so'])} Stunden." if dy["so"] >= 0.5 else ""
        if max_boe >= 60: w_str = f"st&uuml;rmischem Wind{aus_wd} (B&ouml;en bis {f1(max_boe,0)} km/h)"
        elif max_boe >= 40: w_str = f"frischem bis starkem Wind{aus_wd} (B&ouml;en bis {f1(max_boe,0)} km/h)"
        else: w_str = f"schwachem bis m&auml;&szlig;igem Wind{aus_wd} (B&ouml;en bis {f1(max_boe,0)} km/h)"
        t_str = f"Die Temperaturen gehen bis zur Nacht auf {f1(dy['min'])} &deg;C zur&uuml;ck." if (is_today and now.hour >= 15) else f"H&ouml;chstwerte um {f1(dy['max'])} &deg;C, nachts Tiefstwerte um {f1(dy['min'])} &deg;C."
        return f"<div><b>{prefix} ({dy['l']}):</b> Es wird {verlauf}. {n_str}{so_str} Es weht {w_str}. {t_str}</div>"

    s_heute = day_report(d_keys[0] if len(d_keys) > 0 else None, "Heute", True)
    s_morgen = day_report(d_keys[1] if len(d_keys) > 1 else None, "Morgen", False)

    gefahren, min_luft, max_boe36, boe_zeit, boe_wd, min_vis, neb_zeit = [], 99.0, 0.0, "", "", 99.0, ""
    kamin_von, kamin_bis, kamin_grund = "", "", ""
    for r in fut[:36]:
        dt, t2, rh, wd, ff, fx, pr, so, rr, sn, _1, _2, _3, _4, _5, vis, cl, cl_low, wt_txt, pv, sd_cm = r[:21]
        hh = dt.strftime("%a %H:%M")
        if t2 is not None and t2 < min_luft: min_luft = t2
        if fx is not None and fx >= 50 and fx > max_boe36:
            max_boe36, boe_zeit, boe_wd = fx, hh, (f" aus {wd}" if wd != "-" else "")
        if vis is not None and vis < 1.0 and vis < min_vis:
            min_vis, neb_zeit = vis, hh
        if sid == "L409" and t2 is not None and ff is not None:
            is_inv = (pr is not None and pr >= 1030 and ff <= 11 and ((rh is not None and rh >= 90) or (vis is not None and vis < 1.5)))
            is_warm = (t2 >= 10.0 and ff <= 12)
            if is_inv or is_warm:
                if not kamin_von:
                    kamin_von = hh
                    kamin_grund = "Hochdruck-Inversion / Nebel &amp; schwacher Wind" if is_inv else "milde Luft &amp; schwacher Wind"
                kamin_bis = hh
    if min_luft <= 0:
        gefahren.append(f"<b style='color:#1d4ed8'>Luftfrost bis {f1(min_luft)} &deg;C</b>")
    if max_boe36 >= 50:
        gefahren.append(f"<b style='color:#c2410c'>Starke bis st&uuml;rmische B&ouml;en bis {f1(max_boe36,0)} km/h{boe_wd}</b> (Spitze um {boe_zeit} Uhr)")
    if min_vis < 1.0:
        gefahren.append(f"<b style='color:#475569'>Dichter Nebel / Sichtweite unter {f1(min_vis)} km</b> (Schwerpunkt um {neb_zeit} Uhr)")
    s_gef = f"<div style='margin-top:5px'><b>Gefahren-Check (n&auml;chste 36 Std.):</b> {' &bull; '.join(gefahren)}.</div>" if gefahren else "<div style='margin-top:5px'><b>Gefahren-Check (n&auml;chste 36 Std.):</b> Keine besonderen Wettergefahren (kein Frost oder Sturm) in Sicht.</div>"
    s_kamin = f"<div style='margin-top:4px;color:#7c2d12'><b>Kaminzug-Check:</b> Lockfeuer im Edelstahlschornstein empfohlen ({kamin_von} &ndash; {kamin_bis} Uhr, {kamin_grund}).</div>" if kamin_von else ""
    pv_box = ""
    if cfg["kwp"] > 0 and len(d_keys) > 1:
        bat_pct = min(100, round((days[d_keys[1]]["pv"] / 18.0) * 100))
        pv_h_s = f"<b>{f1(days[d_keys[0]]['pv'])} kWh</b> (ohne Schnee: {f1(days[d_keys[0]].get('pv_raw', 0.0))} kWh) &#10052;" if days[d_keys[0]].get("pv_raw", 0.0) - days[d_keys[0]]["pv"] >= 0.3 else f"<b>{f1(days[d_keys[0]]['pv'])} kWh</b>"; pv_m_s = f"<b>{f1(days[d_keys[1]]['pv'])} kWh</b> (ohne Schnee: {f1(days[d_keys[1]].get('pv_raw', 0.0))} kWh) &#10052;" if days[d_keys[1]].get("pv_raw", 0.0) - days[d_keys[1]]["pv"] >= 0.3 else f"<b>{f1(days[d_keys[1]]['pv'])} kWh</b>"; pv_box = f"<div style='margin-top:5px;color:#15803d'><b>PV-Prognose:</b> Heute ca. {pv_h_s}, morgen ca. {pv_m_s} (~<b>{bat_pct} %</b> Speicherladung).</div>"
    box = f"<div style='background:#fff;border:1px solid #cbd5e1;border-left:5px solid #1e4e8c;padding:10px 14px;margin:8px 0 12px;max-width:1100px;border-radius:4px;font-size:13px;line-height:1.6'>{s_heute}<div style='margin-top:4px'>{s_morgen}</div>{s_gef}{s_kamin}{pv_box}</div>"
    nav = "<div style='margin-bottom:8px'><a href='index.html' style='display:inline-block;padding:5px 10px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600;font-size:13px'>&larr; Cockpit</a></div>"
    g48 = fut[:48]
    W, L, R = 1100, 62, 62; pw = W-L-R; y1,h1,y2,h2,y3,h3 = 34,185,240,120,382,115; H = y3+h3+34
    tvs = [r[1] for r in g48 if r[1] is not None]
    tmin = math.floor(min(tvs)-2) if tvs else -5; tmax = math.ceil(max(tvs)+2) if tvs else 20
    if tmax-tmin < 6: tmax = tmin+6
    pvm = max(4.0, math.ceil(cfg["kwp"]*0.85)) if cfg["kwp"]>0 else 10.0
    rrm = max(3.0, math.ceil(max([r[8] for r in g48]+[1.0])))
    wmax = max(60.0, math.ceil(max([r[5] or 0 for r in g48]+[40.0])/10.0)*10.0)
    svg = [f"<svg id='svgS' viewBox='0 0 {W} {H}' width='{W}' height='{H}' xmlns='http://w3.org' style='background:#fff;font-family:Segoe UI,Arial,sans-serif;display:block'>"]
    for yy, hh in ((y1,h1),(y2,h2),(y3,h3)): svg.append(f"<rect x='{L}' y='{yy}' width='{pw}' height='{hh}' fill='#f8fafc' stroke='#cbd5e1'/>")
    svg.append(f"<text x='14' y='{y1+h1/2:.0f}' font-size='11.5' font-weight='700' fill='#dc2626' text-anchor='middle' transform='rotate(-90 14,{y1+h1/2:.0f})'>Temp (&deg;C)</text>")
    svg.append(f"<text x='{W-14}' y='{y1+h1/2:.0f}' font-size='11.5' font-weight='700' fill='#ca8a04' text-anchor='middle' transform='rotate(90 {W-14},{y1+h1/2:.0f})'>Sonne (Min)</text>")
    svg.append(f"<text x='14' y='{y2+h2/2:.0f}' font-size='11.5' font-weight='700' fill='#2563eb' text-anchor='middle' transform='rotate(-90 14,{y2+h2/2:.0f})'>Regen (mm)</text>")
    svg.append(f"<text x='{W-14}' y='{y2+h2/2:.0f}' font-size='11.5' font-weight='700' fill='#64748b' text-anchor='middle' transform='rotate(90 {W-14},{y2+h2/2:.0f})'>Wolken (%)</text>")
    svg.append(f"<text x='14' y='{y3+h3/2:.0f}' font-size='11.5' font-weight='700' fill='#15803d' text-anchor='middle' transform='rotate(-90 14,{y3+h3/2:.0f})'>{'PV (kW)' if cfg['kwp']>0 else 'Mittelwind'}</text>")
    svg.append(f"<text x='{W-14}' y='{y3+h3/2:.0f}' font-size='11.5' font-weight='700' fill='#d97706' text-anchor='middle' transform='rotate(90 {W-14},{y3+h3/2:.0f})'>Wind/B&ouml;en (km/h)</text>")
    for tv in range(tmin, tmax+1, 2):
        yy = y1+h1-((tv-tmin)/(tmax-tmin))*h1
        svg.append(f"<line x1='{L}' y1='{yy:.1f}' x2='{L+pw}' y2='{yy:.1f}' stroke='{'#3b82f6' if tv==0 else '#e2e8f0'}' stroke-width='{'1.5' if tv==0 else '1'}'/>")
        svg.append(f"<text x='{L-6}' y='{yy+4:.1f}' font-size='11' text-anchor='end' fill='#475569'>{tv}&deg;</text>")
    svg.append(f"<text x='{L+pw+6}' y='{y1+h1-54}' font-size='10.5' fill='#ca8a04'>60m</text>")
    svg.append(f"<text x='{L+pw+6}' y='{y1+h1-27}' font-size='10.5' fill='#ca8a04'>30m</text>")
    for pct in (0, 50, 100):
        yy2 = y2+h2-(pct/100)*h2
        svg.append(f"<line x1='{L}' y1='{yy2:.1f}' x2='{L+pw}' y2='{yy2:.1f}' stroke='#e2e8f0'/>")
        svg.append(f"<text x='{L+pw+6}' y='{yy2+4:.1f}' font-size='10.5' fill='#64748b'>{pct}%</text>")
    svg.append(f"<text x='{L-6}' y='{y2+11}' font-size='10.5' text-anchor='end' fill='#2563eb'>{f1(rrm,0)}mm</text>")
    svg.append(f"<text x='{L-6}' y='{y2+h2}' font-size='10.5' text-anchor='end' fill='#2563eb'>0mm</text>")
    for step_w in (0, round(wmax/2), int(wmax)):
        yyw = y3+h3-(step_w/wmax)*h3
        svg.append(f"<line x1='{L}' y1='{yyw:.1f}' x2='{L+pw}' y2='{yyw:.1f}' stroke='#e2e8f0'/>")
        svg.append(f"<text x='{L+pw+6}' y='{yyw+4:.1f}' font-size='10.5' fill='#d97706'>{step_w}</text>")
    if cfg["kwp"] > 0:
        for kv in (0, round(pvm/2,1), pvm):
            yy3 = y3+h3-(kv/pvm)*h3
            svg.append(f"<text x='{L-6}' y='{yy3+4:.1f}' font-size='10.5' text-anchor='end' fill='#15803d'>{f1(kv,0)}kW</text>")
    pt, pcl, ppv, pff, pfx, psd, tips = [], [], [], [], [], [], []; sx = pw / max(1, len(g48)-1); max_sd48 = max([r[-1] or 0.0 for r in g48] + [0.0]); sdm48 = max(5.0, math.ceil(max_sd48))
    for idx, r in enumerate(g48):
        gx = L + idx*sx
        wcol = '#3b82f6' if r[8]>0 else ('#facc15' if r[7]>=30 else ('#94a3b8' if (r[16] or 0)>=75 else '#bae6fd'))
        svg.append(f"<rect x='{gx-sx*0.48:.1f}' y='{y1-10}' width='{sx*0.96:.1f}' height='8' fill='{wcol}'/>")
        if r[0].hour == 0:
            svg.append(f"<line x1='{gx:.1f}' y1='{y1-10}' x2='{gx:.1f}' y2='{y3+h3}' stroke='#94a3b8' stroke-dasharray='3,3'/>")
            svg.append(f"<text x='{gx+4:.1f}' y='{y1-14}' font-size='12' font-weight='700' fill='#1e3a8a'>{r[0].strftime('%a %d.%m.')}</text>")
        if r[0].hour % 3 == 0:
            svg.append(f"<text x='{gx:.1f}' y='{H-10}' font-size='11' text-anchor='middle' fill='#475569'>{r[0].hour:02d}</text>")
            svg.append(f"<text x='{gx:.1f}' y='{y3+h3-4}' font-size='9.5' text-anchor='middle' fill='#78350f'>{r[3]}</text>")
        if r[7] > 0:
            sh = (min(60.0, r[7])/60.0)*56
            svg.append(f"<rect x='{gx-6:.1f}' y='{y1+h1-sh:.1f}' width='12' height='{sh:.1f}' fill='#facc15' opacity='0.65'/>")
        if r[1] is not None:
            ty = y1+h1-((r[1]-tmin)/(tmax-tmin))*h1
            pt.append(f"{gx:.1f},{ty:.1f}")
            if r[0].hour % 3 == 0: svg.append(f"<text x='{gx:.1f}' y='{max(y1+14,ty-5):.1f}' font-size='10.5' font-weight='700' text-anchor='middle' fill='#b91c1c'>{f1(r[1])}&deg;</text>")
        if max_sd48 > 0 and r[20] is not None: psd.append(f"{gx:.1f},{y2+h2-(min(sdm48,r[20])/sdm48)*h2:.1f}")
        if (r[8] or 0) > 0:
            rr_liq = max(0.0, float(r[8] or 0) - float(r[9] or 0))
            sn_amt = float(r[9] or 0)
            bh_s = min(h2, (sn_amt / rrm) * h2) if sn_amt > 0 else 0.0
            bh_r = min(h2 - bh_s, (rr_liq / rrm) * h2) if rr_liq > 0 else 0.0
            if bh_s > 0:
                svg.append(f"<rect x='{gx-6:.1f}' y='{y2+h2-bh_s:.1f}' width='12' height='{bh_s:.1f}' fill='#38bdf8' opacity='0.95'/>")
            if bh_r > 0:
                svg.append(f"<rect x='{gx-6:.1f}' y='{y2+h2-bh_s-bh_r:.1f}' width='12' height='{bh_r:.1f}' fill='#2563eb' opacity='0.88'/>")
        if r[16] is not None: pcl.append(f"{gx:.1f},{y2+h2-(r[16]/100)*h2:.1f}")
        if r[4] is not None: pff.append(f"{gx:.1f},{y3+h3-(min(wmax,r[4])/wmax)*h3:.1f}")
        if r[5] is not None:
            fy = y3+h3-(min(wmax,r[5])/wmax)*h3; pfx.append(f"{gx:.1f},{fy:.1f}")
            if r[5] >= 40 and r[0].hour % 3 == 0: svg.append(f"<text x='{gx:.1f}' y='{max(y3+13,fy-4):.1f}' font-size='10' font-weight='700' text-anchor='middle' fill='#b45309'>{f1(r[5],0)}</text>")
        if cfg["kwp"] > 0:
            pvy = y3+h3-(r[19]/pvm)*h3; ppv.append(f"{gx:.1f},{pvy:.1f}")
            if r[19] >= 0.4 and r[0].hour % 2 == 0: svg.append(f"<text x='{gx:.1f}' y='{max(y3+14,pvy-4):.1f}' font-size='10.5' font-weight='700' text-anchor='middle' fill='#15803d'>{f1(r[19])}kW</text>")
        pvs = f" | Decke: {f1(r[-1])} cm" + (f" | PV: {f1(r[19],2)} kW" if cfg["kwp"]>0 else "")
        tips.append(f"'{r[0].strftime('%a %d.%m. %H:%M')} | {r[18]} | Temp: {f1(r[1])}\u00b0| Feuchte: {f1(r[2],0)}% | Wind: {r[3]} {f1(r[4],0)}/{f1(r[5],0)} km/h | Regen: {f1(r[8])} mm | Sonne: {f1(r[7],0)} Min | Wolken: {f1(r[16],0)}%{pvs}'")
    if tmin <= 0 <= tmax:
        y0 = y1 + h1 - ((0 - tmin) / max(1, tmax - tmin)) * h1
        svg.append(f"<line x1='{L}' y1='{y0:.1f}' x2='{W-R}' y2='{y0:.1f}' stroke='#0284c7' stroke-width='1.3' stroke-dasharray='5,3'/>")
    if pt: svg.append(f"<polyline fill='none' stroke='#dc2626' stroke-width='2.5' points='{' '.join(pt)}'/>")
    if pcl: svg.append(f"<polyline fill='none' stroke='#64748b' stroke-width='1.8' points='{' '.join(pcl)}'/>")
    if psd: svg.append(f"<polyline fill='none' stroke='#7c3aed' stroke-width='1.9' stroke-dasharray='4,3' points='{' '.join(psd)}'/><text x='{L+6}' y='{y2+13}' font-size='10' font-weight='700' fill='#7c3aed'>Decke bis {f1(max_sd48)} cm</text>")
    if pff: svg.append(f"<polyline fill='none' stroke='#0284c7' stroke-width='1.8' points='{' '.join(pff)}'/>")
    if pfx: svg.append(f"<polyline fill='none' stroke='#d97706' stroke-width='2.0' stroke-dasharray='4,2' points='{' '.join(pfx)}'/>")
    if ppv: svg.append(f"<polyline fill='none' stroke='#16a34a' stroke-width='2.5' points='{' '.join(ppv)}'/>")
    svg.append(f"<line id='crs' x1='0' y1='{y1-10}' x2='0' y2='{y3+h3}' stroke='#0f172a' stroke-width='1.3' stroke-dasharray='3,3' style='display:none'/>")
    svg.append("<g id='ttG' style='display:none;pointer-events:none'><rect id='ttR' x='0' y='36' width='225' height='108' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text id='tt1' x='8' y='54' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text id='tt2' x='8' y='71' font-size='11' fill='#0f172a'></text><text id='tt3' x='8' y='87' font-size='11' fill='#0f172a'></text><text id='tt4' x='8' y='103' font-size='11' fill='#0f172a'></text><text id='tt5' x='8' y='119' font-size='11' fill='#0f172a'></text><text id='tt6' x='8' y='135' font-size='11' font-weight='700' fill='#15803d'></text></g>")
    svg.append(f"<rect x='{L}' y='{y1-10}' width='{pw}' height='{y3+h3-y1+10}' fill='transparent' style='cursor:crosshair' onmousemove='mvS(evt)' ontouchmove='mvS(evt)' onmouseleave='document.getElementById(\"crs\").style.display=\"none\";document.getElementById(\"ttG\").style.display=\"none\"'/></svg>")
    leg = "<div style='font-size:12.5px;margin-bottom:6px'><b style='color:#dc2626'>&#9473; Temp (&deg;C)</b> &nbsp; <b style='color:#ca8a04'>&#9646; Sonne (Min)</b> &nbsp; <b style='color:#2563eb'>&#9646; Regen (mm)</b> &nbsp; <b style='color:#38bdf8'>&#9646; Schnee (mm)</b> &nbsp; <b style='color:#64748b'>&#9473; Wolken (%)</b> &nbsp; <b style='color:#0284c7'>&#9473; Wind</b> &nbsp; <b style='color:#d97706'>&#9476; B&ouml;en (km/h)</b>" + (" &nbsp; <b style='color:#16a34a'>&#9473; PV (kW)</b>" if cfg["kwp"]>0 else "") + "</div>"
    hv = f"<div style='display:flex;gap:8px;align-items:center;margin-bottom:12px;max-width:1100px'><button type='button' onclick='togBoxS(this)' style='padding:6px 10px;border:1px solid #93c5fd;background:#fff;color:#1e3a8a;border-radius:6px;font-weight:600;font-size:12.5px;cursor:pointer;white-space:nowrap'>K&auml;stchen: AN</button><div id='hvS' style='flex:1;margin-bottom:0;position:sticky;left:0;white-space:normal;background:#eff6ff;border:1px solid #93c5fd;padding:7px 10px;border-radius:6px;font-size:13px;margin-bottom:12px;color:#1e3a8a'>Maus &uuml;ber Grafik bewegen oder antippen f&uuml;r Stundenwerte...</div></div><script>let showBoxS=true;function togBoxS(b){{showBoxS=!showBoxS;b.textContent=showBoxS?'K\u00e4stchen: AN':'K\u00e4stchen: AUS';if(!showBoxS)document.getElementById('ttG').style.display='none';}}const tS=[{','.join(tips)}];function mvS(e){{const s=document.getElementById('svgS'),r=s.getBoundingClientRect(),cx=(e.touches?e.touches[0].clientX:e.clientX),x=(cx-r.left)*(1100/r.width);let i=Math.round((x-62)/({pw}/Math.max(1,tS.length-1)));i=Math.max(0,Math.min(tS.length-1,i));const gx=62+i*({pw}/Math.max(1,tS.length-1)),c=document.getElementById('crs');c.setAttribute('x1',gx);c.setAttribute('x2',gx);c.style.display='block';const txt=tS[i];const d=document.createElement('textarea');d.innerHTML=txt;const cl=d.value;document.getElementById('hvS').textContent=cl;const pts=cl.split(' | '),g=document.getElementById('ttG'),bx=(gx>740?gx-295:gx+50);g.setAttribute('transform','translate('+bx+',0)');g.style.display=showBoxS?'block':'none';document.getElementById('tt1').textContent=(pts[0]||'')+' \u2013 '+(pts[1]||'');document.getElementById('tt2').textContent=(pts[2]||'')+' | '+(pts[3]||'');document.getElementById('tt3').textContent=pts[4]||'';document.getElementById('tt4').textContent=(pts[5]||'')+' | '+(pts[6]||'');document.getElementById('tt5').textContent=pts[7]||'';document.getElementById('tt6').textContent=pts[8]||'';}}</script>"
    gfx = f"{leg}<div style='overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #cbd5e1;background:#fff;margin-bottom:6px'>{''.join(svg)}</div>{hv}"
    r240 = rows[:240]
    gfx10 = ""
    if len(r240) >= 6:
        W10, L10, R10 = 1100, 62, 62; pw10 = W10 - L10 - R10
        y1_10, h1_10, y2_10, h2_10, y3_10, h3_10, y4_10, h4_10, y5_10, h5_10 = 26, 110, 152, 90, 258, 78, 352, 84, 452, 64; H10 = 548
        t10_min = min([x[1] for x in r240 if x[1] is not None] + [0.0]) - 1.5
        t10_max = max([x[1] for x in r240 if x[1] is not None] + [10.0]) + 1.5
        sum_tot10 = max(10.0, sum([float((x[8] or 0) + (x[9] or 0)) for x in r240]) * 1.1)
        sd10_max = max([float(x[20] or 0.0) for x in r240] + [10.0])
        f10_max = max([float(x[5] or 0.0) for x in r240] + [40.0])
        d10_keys = list(days.keys())[:10]
        so10_max = max([float(days[k]["so"]) for k in d10_keys] + [4.0])
        pv10_max = max([float(days[k]["pv"]) for k in d10_keys] + [10.0])
        b6_rr = {}
        for x in r240:
            bk = (x[0].strftime("%Y-%m-%d"), (x[0].hour // 6) * 6)
            b6_rr[bk] = [b6_rr.get(bk,[0,0])[0] + float(x[8] or 0), b6_rr.get(bk,[0,0])[1] + float(x[9] or 0)]
        r6_max = max([v[0]+v[1] for v in b6_rr.values()] + [4.0])
        svg10 = [f"<svg id='svg10' viewBox='0 0 {W10} {H10}' style='width:100%;max-width:{W10}px;height:auto;display:block;touch-action:pan-x pan-y' onmousemove='mv10(evt)' ontouchmove='mv10(evt)'>"]
        svg10.append(f"<text x='14' y='{y1_10+h1_10/2:.0f}' font-size='11' font-weight='700' fill='#dc2626' text-anchor='middle' transform='rotate(-90 14,{y1_10+h1_10/2:.0f})'>Temp (&deg;C)</text><text x='14' y='{y2_10+h2_10/2:.0f}' font-size='11' font-weight='700' fill='#2563eb' text-anchor='middle' transform='rotate(-90 14,{y2_10+h2_10/2:.0f})'>Regen 6h (mm)</text><text x='{W10-14}' y='{y2_10+h2_10/2:.0f}' font-size='11' font-weight='700' fill='#1d4ed8' text-anchor='middle' transform='rotate(90 {W10-14},{y2_10+h2_10/2:.0f})'>Summe / Decke</text><text x='14' y='{y3_10+h3_10/2:.0f}' font-size='11' font-weight='700' fill='#d97706' text-anchor='middle' transform='rotate(-90 14,{y3_10+h3_10/2:.0f})'>B&ouml;en (km/h)</text><text x='14' y='{y4_10+h4_10/2:.0f}' font-size='11' font-weight='700' fill='#15803d' text-anchor='middle' transform='rotate(-90 14,{y4_10+h4_10/2:.0f})'>{'PV / Sonne' if cfg['kwp']>0 else 'Sonne (Std)'}</text><text x='{W10-14}' y='{y4_10+h4_10/2:.0f}' font-size='11' font-weight='700' fill='#64748b' text-anchor='middle' transform='rotate(90 {W10-14},{y4_10+h4_10/2:.0f})'>Druck (hPa)</text><text x='14' y='{y5_10+h5_10/2:.0f}' font-size='11' font-weight='700' fill='#475569' text-anchor='middle' transform='rotate(-90 14,{y5_10+h5_10/2:.0f})'>Wolken (%)</text>")
        for gi in range(4):
            gy1 = y1_10 + (gi / 3.0) * h1_10; tv_g = t10_max - (gi / 3.0) * (t10_max - t10_min)
            svg10.append(f"<line x1='{L10}' y1='{gy1:.1f}' x2='{W10-R10}' y2='{gy1:.1f}' stroke='#e2e8f0'/><text x='{L10-6}' y='{gy1+4:.1f}' font-size='10.5' text-anchor='end' fill='#475569'>{tv_g:.0f}&deg;</text>")
        if t10_min <= 0 <= t10_max:
            y0_10 = y1_10 + h1_10 - ((0 - t10_min) / max(1, t10_max - t10_min)) * h1_10
            svg10.append(f"<line x1='{L10}' y1='{y0_10:.1f}' x2='{W10-R10}' y2='{y0_10:.1f}' stroke='#0284c7' stroke-width='1.3' stroke-dasharray='5,3'/>")
        for py_b, ph_b in [(y2_10, h2_10), (y3_10, h3_10), (y4_10, h4_10), (y5_10, h5_10)]:
            svg10.append(f"<line x1='{L10}' y1='{py_b}' x2='{W10-R10}' y2='{py_b}' stroke='#cbd5e1'/><line x1='{L10}' y1='{py_b+ph_b}' x2='{W10-R10}' y2='{py_b+ph_b}' stroke='#cbd5e1'/>")
        svg10.append(f"<text x='{L10-6}' y='{y2_10+10}' font-size='10' text-anchor='end' fill='#2563eb'>{r6_max:.0f}mm</text><text x='{W10-R10+6}' y='{y2_10+10}' font-size='10' text-anchor='start' fill='#1d4ed8'>{sum_tot10:.0f}mm</text><text x='{L10-6}' y='{y3_10+10}' font-size='10' text-anchor='end' fill='#d97706'>{f10_max:.0f}</text><text x='{W10-R10+6}' y='{y4_10+10}' font-size='10' text-anchor='start' fill='#64748b'>1025</text><text x='{W10-R10+6}' y='{y4_10+h4_10}' font-size='10' text-anchor='start' fill='#64748b'>975</text><text x='{L10-6}' y='{y5_10+10}' font-size='10' text-anchor='end' fill='#475569'>100%</text><text x='{L10-6}' y='{y5_10+h5_10}' font-size='10' text-anchor='end' fill='#475569'>0%</text>")
        ang_map = {"N":180,"NNO":202,"NO":225,"ONO":247,"O":270,"OSO":292,"SO":315,"SSO":337,"S":0,"SSW":22,"SW":45,"WSW":67,"W":90,"WNW":112,"NW":135,"NNW":157}
        p_t10, p_sum10, p_sd10, p_fx10, p_pr10, p_pv10, p_cl10, tips10 = [], [], [], [], [], [], [], []
        n10 = len(r240); bw6 = max(4.5, (pw10 / max(1, n10)) * 4.5); bw_d = max(12.0, (pw10 / max(1, n10)) * 12.0); cum_rr = 0.0
        for i10, rx in enumerate(r240):
            gx = L10 + (i10 / max(1, n10 - 1)) * pw10; dt_x = rx[0]; dk_x = dt_x.strftime("%Y-%m-%d")
            if dt_x.hour == 0: svg10.append(f"<line x1='{gx:.1f}' y1='{y1_10}' x2='{gx:.1f}' y2='{y5_10+h5_10}' stroke='#cbd5e1'/>")
            elif dt_x.hour % 6 == 0: svg10.append(f"<line x1='{gx:.1f}' y1='{y1_10}' x2='{gx:.1f}' y2='{y5_10+h5_10}' stroke='#f1f5f9'/><text x='{gx:.1f}' y='{H10-10}' font-size='9.5' text-anchor='middle' fill='#64748b'>{dt_x.strftime('%H')}</text>")
            if dt_x.hour == 12 and dk_x in days:
                svg10.append(f"<text x='{gx:.1f}' y='16' font-size='11' font-weight='700' text-anchor='middle' fill='#1e3a8a'>{days[dk_x]['l']}</text>")
                dv = days[dk_x]; so_v = float(dv["so"] or 0)
                if so_v > 0:
                    bh_so = max(3.0, (min(so10_max, so_v) / max(1, so10_max)) * h4_10); svg10.append(f"<rect x='{gx-bw_d/2:.1f}' y='{y4_10+h4_10-bh_so:.1f}' width='{bw_d:.1f}' height='{bh_so:.1f}' fill='#facc15' opacity='0.72' rx='2'/><text x='{gx:.1f}' y='{y4_10+h4_10-3}' font-size='9' font-weight='700' text-anchor='middle' fill='#854d0e'>&#9728;{f1(so_v)}h</text>")
                if cfg["kwp"] > 0:
                    ypv = y4_10 + h4_10 - (min(pv10_max, float(dv["pv"])) / max(1, pv10_max)) * h4_10; p_pv10.append(f"{gx:.1f},{ypv:.1f}"); svg10.append(f"<circle cx='{gx:.1f}' cy='{ypv:.1f}' r='2.8' fill='#15803d'/><text x='{gx:.1f}' y='{max(y4_10+12,ypv-5):.1f}' font-size='9.5' font-weight='700' text-anchor='middle' fill='#15803d'>&#9889;{f1(dv['pv'])}kWh</text>")
            if rx[1] is not None:
                yt = y1_10 + h1_10 - ((float(rx[1]) - t10_min) / max(1, t10_max - t10_min)) * h1_10; p_t10.append(f"{gx:.1f},{yt:.1f}")
                if dt_x.hour == 12: svg10.append(f"<text x='{gx:.1f}' y='{max(y1_10+11,yt-4):.1f}' font-size='9.5' font-weight='700' text-anchor='middle' fill='#dc2626'>{f1(rx[1])}</text>")
            rr_h, sn_h = float(rx[8] or 0), float(rx[9] or 0); cum_rr += rr_h + sn_h
            ysum = y2_10 + h2_10 - (min(sum_tot10, cum_rr) / max(1, sum_tot10)) * h2_10; p_sum10.append(f"{gx:.1f},{ysum:.1f}")
            if dt_x.hour == 12 and cum_rr > 0: svg10.append(f"<text x='{gx:.1f}' y='{max(y2_10+11,ysum-4):.1f}' font-size='9' font-weight='700' text-anchor='middle' fill='#1d4ed8'>{f1(cum_rr,0)}</text>")
            if dt_x.hour % 6 == 3 and (dk_x, (dt_x.hour // 6) * 6) in b6_rr:
                r6v, s6v = b6_rr[(dk_x, (dt_x.hour // 6) * 6)]
                if r6v > 0: svg10.append(f"<rect x='{gx-bw6/2:.1f}' y='{y2_10+h2_10-max(3.0,(min(r6_max,r6v)/max(1,r6_max))*h2_10):.1f}' width='{bw6:.1f}' height='{max(3.0,(min(r6_max,r6v)/max(1,r6_max))*h2_10):.1f}' fill='#2563eb' opacity='0.85' rx='2'/>")
                if s6v > 0: svg10.append(f"<rect x='{gx-bw6/2+1.5:.1f}' y='{y2_10+h2_10-max(3.0,(min(r6_max,s6v)/max(1,r6_max))*h2_10):.1f}' width='{bw6:.1f}' height='{max(3.0,(min(r6_max,s6v)/max(1,r6_max))*h2_10):.1f}' fill='#7dd3fc' opacity='0.9' rx='2'/>")
                if (r6v + s6v) >= 0.4: svg10.append(f"<text x='{gx:.1f}' y='{y2_10+h2_10-3}' font-size='8.5' font-weight='700' text-anchor='middle' fill='#0f172a'>{f1(r6v+s6v)}</text>")
            if rx[20] is not None:
                ysd = y2_10 + h2_10 - (min(sd10_max, float(rx[20])) / max(1, sd10_max)) * h2_10; p_sd10.append(f"{gx:.1f},{ysd:.1f}")
                if dt_x.hour == 12 and float(rx[20]) > 0: svg10.append(f"<text x='{gx:.1f}' y='{max(y2_10+11,ysd-5):.1f}' font-size='9' font-weight='700' text-anchor='middle' fill='#6d28d9'>{f1(rx[20],0)}cm</text>")
            if rx[5] is not None: p_fx10.append(f"{gx:.1f},{y3_10 + h3_10 - (min(f10_max, float(rx[5])) / max(1, f10_max)) * h3_10:.1f}")
            if dt_x.hour % 6 == 0 and rx[3] in ang_map: svg10.append(f"<g transform='translate({gx:.1f},{y3_10+h3_10-11}) rotate({ang_map[rx[3]]})'><path d='M0,-5 L3.5,4 L0,1.5 L-3.5,4 Z' fill='#1e3a8a'/></g>")
            if rx[6] is not None: p_pr10.append(f"{gx:.1f},{y4_10 + h4_10 - ((max(975.0, min(1025.0, float(rx[6]))) - 975.0) / 50.0) * h4_10:.1f}")
            if rx[16] is not None: p_cl10.append(f"{gx:.1f},{y5_10 + h5_10 - (max(0.0, min(100.0, float(rx[16]))) / 100.0) * h5_10:.1f}")
            pr_t = f" | Druck: {f1(rx[6])} hPa" if rx[6] is not None else ""
            sd_t = f" | Decke: {f1(rx[20])} cm" if rx[20] is not None else ""
            cl_t = f" | Wolken: {f1(rx[16],0)}%" if rx[16] is not None else ""
            pv_t = f" | PV: {f1(rx[19],2)} kW" if cfg["kwp"] > 0 else ""
            tips10.append(f"'{dt_x.strftime('%a %d.%m. %H:%M')} | Temp: {f1(rx[1])}\u00b0C | Wind: {rx[3]} {f1(rx[5],0)} km/h | Regen: {f1(rr_h+sn_h)} mm (Summe: {f1(cum_rr)} mm){sd_t}{pr_t}{cl_t}{pv_t}'")
        if len(p_cl10) >= 2:
            svg10.append(f"<polygon fill='#cbd5e1' opacity='0.48' points='{L10},{y5_10+h5_10} {' '.join(p_cl10)} {W10-R10},{y5_10+h5_10}'/>")
            svg10.append(f"<polyline fill='none' stroke='#475569' stroke-width='1.8' points='{' '.join(p_cl10)}'/>")
        for pts_l, col_l, w_l in [(p_sum10,'#1d4ed8','2'),(p_sd10,'#7c3aed','2'),(p_fx10,'#d97706','2'),(p_pr10,'#64748b','1.8'),(p_pv10,'#15803d','2.2'),(p_t10,'#dc2626','2.4')]:
            if len(pts_l) >= 2: svg10.append(f"<polyline fill='none' stroke='{col_l}' stroke-width='{w_l}' points='{' '.join(pts_l)}'/>")
        svg10.append(f"<line id='crs10' x1='{L10}' y1='{y1_10}' x2='{L10}' y2='{y5_10+h5_10}' stroke='#1e3a8a' stroke-width='1.4' stroke-dasharray='3,3' style='display:none'/></svg>")
        leg10 = "<div style='font-size:12.5px;margin-bottom:6px'><b style='color:#dc2626'>&#9473; Temp (&deg;C)</b> &nbsp; <b style='color:#2563eb'>&#9646; Regen 6h</b> &nbsp; <b style='color:#7dd3fc'>&#9646; Schnee 6h</b> &nbsp; <b style='color:#1d4ed8'>&#9473; Summe</b> &nbsp; <b style='color:#7c3aed'>&#9473; Decke (cm)</b> &nbsp; <b style='color:#d97706'>&#9473; B&ouml;en</b> &nbsp; <b style='color:#64748b'>&#9473; Druck (hPa)</b> &nbsp; <b style='color:#475569'>&#9473; Wolken (%)</b> &nbsp; <b style='color:#ca8a04'>&#9646; Sonne (Tag)</b>" + (" &nbsp; <b style='color:#15803d'>&#9473; PV (kWh)</b>" if cfg["kwp"]>0 else "") + "</div>"
        hv10 = f"<div id='hv10' style='background:#eff6ff;border:1px solid #93c5fd;padding:6px 10px;border-radius:6px;font-size:12.5px;font-weight:600;color:#1e3a8a;margin-bottom:12px;max-width:1100px'>Maus &uuml;ber 10-Tage-Grafik bewegen oder antippen f&uuml;r Stundenwerte...</div><script>const t10=[{','.join(tips10)}];function mv10(e){{const s=document.getElementById('svg10'),r=s.getBoundingClientRect(),cx=(e.touches?e.touches[0].clientX:e.clientX),x=(cx-r.left)*({W10}/r.width);let i=Math.round((x-{L10})/({pw10}/Math.max(1,t10.length-1)));i=Math.max(0,Math.min(t10.length-1,i));const gx={L10}+i*({pw10}/Math.max(1,t10.length-1)),c=document.getElementById('crs10');c.setAttribute('x1',gx);c.setAttribute('x2',gx);c.style.display='inline';document.getElementById('hv10').textContent=t10[i];}}</script>"
        g10_file = "grafik10_driedorf.html" if sid == "L409" else "grafik10_gmain.html"
        g10_body = f"{leg10}<div style='overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #cbd5e1;background:#fff;margin-bottom:6px;max-width:1100px'>{''.join(svg10)}</div>{hv10}"
        g10_page = f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>10-Tage-Grafik {cfg['name']}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;margin:12px;font-size:14px}}h2{{color:#1e3a8a;margin:0 0 8px}}</style></head><body><div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:5px 10px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:700;margin-right:6px'>&larr; Cockpit</a><a href='{os.path.basename(cfg['out'])}' style='display:inline-block;padding:5px 10px;background:#dbeafe;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:700'>MOSMIX_S</a></div><h2>Verlauf (10 Tage) &ndash; {cfg['name']}</h2><div style='margin-bottom:8px;color:#475569;font-size:12.5px'>DWD-Lauf: <b>{issue}</b> &bull; Abgerufen: <b>{now.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>{g10_body}</body></html>"
        for eg, gg in [("Mon ","Mo "),("Tue ","Di "),("Wed ","Mi "),("Thu ","Do "),("Fri ","Fr "),("Sat ","Sa "),("Sun ","So ")]:
            g10_page = g10_page.replace(eg, gg)
        open(f"site/{g10_file}", "w", encoding="utf-8").write(g10_page)
        gfx10 = f"<h3 style='display:flex;align-items:center;gap:10px;flex-wrap:wrap'><span>Verlauf (10 Tage)</span><a href='{g10_file}' target='_blank' rel='noopener' style='background:#1e3a8a;color:#fff;text-decoration:none;padding:2px 9px;border-radius:5px;font-size:12px;font-weight:700'>&#8599; In neuem Fenster &ouml;ffnen</a></h3>{g10_body}"
    d_tr = "".join(f"<tr><td><b>{v['l']}</b></td><td style='text-align:left'>{' &rarr; '.join(v['ww'][:4])}</td><td>{f1(v['min'])}&deg;</td><td>{f1(v['max'])}&deg;</td><td>{f1(v['fx'],0)}</td><td>{f1(v['rr'])}</td><td>{f1(v['sn'])}</td><td>{f1(v['sd'])}</td><td>{f1(v['so'])}</td>{'<td><b>'+f1(v['pv'])+'</b>'+(f" <span style='font-size:11px;color:#64748b'>({f1(v.get('pv_raw', 0.0))})</span>" if v.get('pv_raw', 0.0)-v['pv']>=0.3 else "")+'</td>' if cfg['kwp']>0 else ''}</tr>" for v in list(days.values())[:10])
    h_tr = "".join(f"<tr><td>{r[0].strftime('%a %d.%m. %H:%M')}</td><td style='text-align:left'>{r[18]}</td><td><b>{f1(r[1])}&deg;</b></td><td>{f1(r[2],0)}%</td><td>{r[3]} {f1(r[4],0)}/{f1(r[5],0)}</td><td>{f1(r[6],0)}</td><td>{f1(r[7],0)}</td><td>{f1(r[8])}</td><td>{f1(r[9])}</td><td>{f1(r[-1])}</td><td>{f1(r[15])}</td><td>{f1(r[16],0)}%</td><td>{f1(r[17],0)}%</td>{'<td><b>'+f1(r[19],2)+'</b></td>' if cfg['kwp']>0 else ''}</tr>" for r in fut)
    pvh = "<th>PV (kWh)</th>" if cfg["kwp"]>0 else ""
    warn_html = get_dwd_warn_html(sid, 'Driedorf' if sid == 'L409' else 'Bayerisch Gmain')
    pvh2 = "<th>PV (kW)</th>" if cfg["kwp"]>0 else ""
    html = f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>MOSMIX_S {cfg['name']}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;margin:10px;font-size:14px}}h2{{color:#1e3a8a;margin:0 0 4px}}table{{border-collapse:collapse;width:100%;max-width:1300px;background:#fff;font-size:12.5px;margin-bottom:14px}}th,td{{border:1px solid #cbd5e1;padding:4px 6px;text-align:right;white-space:nowrap}}th{{background:#e2e8f0;text-align:center}}td:first-child{{text-align:left}}@media(max-width:950px){{table{{display:block;overflow-x:auto}}}}</style></head><body>{nav}<h2>DWD MOSMIX_S (St&uuml;ndlich) &ndash; {cfg['name']}</h2><div style='margin-bottom:10px;color:#475569'>Station: <b>{meta.get(sid, "")}</b> &bull; DWD-Lauf: <b>{issue}</b> &bull; Abgerufen: <b>{now.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>{warn_html}{box}{gfx}{gfx10}<h3>10-Tage-&Uuml;bersicht</h3><table><thead><tr><th>Tag</th><th>Wetter</th><th>Min</th><th>Max</th><th>B&ouml;en</th><th>Regen</th><th>Schnee</th><th>Decke</th><th>Sonne</th>{pvh}</tr></thead><tbody>{d_tr}</tbody></table><h3>Stundenverlauf (72h)</h3><table><thead><tr><th>Zeit</th><th>Wetter</th><th>Temp</th><th>Feuchte</th><th>Wind</th><th>Druck</th><th>Sonne</th><th>Regen</th><th>Schnee</th><th>Decke</th><th>Sicht</th><th>Wolken</th><th>Tiefe W.</th>{pvh2}</tr></thead><tbody>{h_tr}</tbody></table></body></html>"
    for e,g in [("Mon ","Mo "),("Tue ","Di "),("Wed ","Mi "),("Thu ","Do "),("Fri ","Fr "),("Sat ","Sa "),("Sun ","So ")]: html=html.replace(e,g)
    open(cfg["out"], "w", encoding="utf-8").write(html)
    cur_r = fut[0] if fut else (rows[-1] if rows else None)
    if cur_r:
        pv_info = (f" &bull; Heute ca. <b>{f1(days[d_keys[0]]['pv'])} kWh PV</b> (ohne Schnee: {f1(days[d_keys[0]].get('pv_raw', 0.0))} kWh) &#10052;" if days[d_keys[0]].get("pv_raw", 0.0) - days[d_keys[0]]["pv"] >= 0.3 else f" &bull; Heute ca. <b>{f1(days[d_keys[0]]['pv'])} kWh PV</b>") if (cfg["kwp"] > 0 and d_keys) else ""
        line1 = f"<b>{f1(cur_r[1])} &deg;C</b> &bull; {cur_r[18]} &bull; Wind {cur_r[3]} {f1(cur_r[4],0)} km/h{pv_info}"
        alerts = []
        for idx_d, dk in enumerate(d_keys[:3]):
            lbl_d = "Heute" if idx_d == 0 else ("Morgen" if idx_d == 1 else "&Uuml;bermorgen")
            dr = [x for x in fut if x[0].strftime("%Y-%m-%d") == dk]
            if not dr: continue
            sn_d = round(sum(x[9] for x in dr), 1)
            rr_d = round(sum(x[8] for x in dr), 1)
            fx_d = max([x[5] for x in dr if x[5] is not None] + [0.0])
            tn_d = min([x[1] for x in dr if x[1] is not None] + [99.0])
            if any("Glatteis" in x[18] for x in dr): alerts.append((1, f"&#9888; {lbl_d} Gefahr durch gefrierenden Regen / Glatteis!"))
            if sn_d >= 5.0: alerts.append((2, f"&#9888; {lbl_d} Gefahr durch starken Schneefall ({f1(sn_d)} mm)!"))
            elif sn_d >= 1.5: alerts.append((4, f"&#10052; {lbl_d} Schneefall ({f1(sn_d)} mm)"))
            if fx_d >= 65: alerts.append((2, f"&#9888; {lbl_d} Sturmgefahr (B&ouml;en bis {f1(fx_d,0)} km/h)!"))
            elif fx_d >= 50: alerts.append((4, f"&#128168; {lbl_d} st&uuml;rmische B&ouml;en bis {f1(fx_d,0)} km/h"))
            if any("Gewitter" in x[18] for x in dr): alerts.append((3, f"&#9889; {lbl_d} Gewittergefahr!"))
            if rr_d >= 20.0: alerts.append((3, f"&#127783; {lbl_d} Dauerregen ({f1(rr_d)} mm)"))
            if tn_d <= -5.0: alerts.append((4, f"&#10052; {lbl_d} m&auml;&szlig;iger Frost bis {f1(tn_d)} &deg;C"))
            elif tn_d <= 0.0: alerts.append((5, f"&#10052; {lbl_d} leichter Frost bis {f1(tn_d)} &deg;C"))
        alerts.sort(key=lambda a: a[0])
        if alerts:
            top_a = alerts[0]
            bg_a = "#fef2f2;border-color:#fca5a5;color:#991b1b" if top_a[0] <= 3 else "#fffbeb;border-color:#fcd34d;color:#92400e"
            line2 = f"<div style='margin-top:5px;padding:4px 8px;border-radius:5px;border:1px solid;background:{bg_a};font-weight:700;font-size:12.5px'>{top_a[1]}</div>"
        else:
            line2 = "<div style='margin-top:5px;padding:4px 8px;border-radius:5px;background:#f0fdf4;border:1px solid #bbf7d0;color:#166534;font-size:12px'>N&auml;chste 72h: Keine besonderen Wettergefahren</div>"
        idx_boxes[cfg["name"]] = f"<div style='background:#f8fafc;border:1px solid #e2e8f0;border-radius:7px;padding:8px 10px;margin-bottom:10px;font-size:13px'>{line1}{line2}</div>"
    txt_out = cfg["out"].replace("mosmix_s_", "text_")
    def phase_report(title_lbl, sub_rows):
        if not sub_rows: return ""
        t_vals = [x[1] for x in sub_rows if x[1] is not None]
        rh_vals = [x[2] for x in sub_rows if x[2] is not None]
        pr_vals = [x[6] for x in sub_rows if x[6] is not None]
        vis_vals = [x[15] for x in sub_rows if x[15] is not None]
        cl_vals = [x[16] for x in sub_rows if x[16] is not None]
        cl_low_p = max([x[17] for x in sub_rows if x[17] is not None] + [0.0])
        tmin_p, tmax_p = (min(t_vals), max(t_vals)) if t_vals else (None, None)
        rh_avg = round(sum(rh_vals)/len(rh_vals)) if rh_vals else None
        cl_avg = round(sum(cl_vals)/len(cl_vals)) if cl_vals else None
        vis_min = min(vis_vals) if vis_vals else None
        rr_p = round(sum(x[8] for x in sub_rows), 1)
        sn_p = round(sum(x[9] for x in sub_rows), 1)
        so_p = round(sum(x[7] for x in sub_rows) / 60.0, 1)
        pv_p = round(sum(x[19] for x in sub_rows), 1)

        max_fx, max_fx_h, wd_c, w_list = 0.0, "", {}, []
        for x in sub_rows:
            if x[18] != "-" and x[18] not in w_list: w_list.append(x[18])
            if x[3] != "-": wd_c[x[3]] = wd_c.get(x[3], 0) + 1
            if x[5] is not None and x[5] > max_fx:
                max_fx, max_fx_h = x[5], x[0].strftime("%H:%M")

        top_w = max(wd_c, key=wd_c.get) if wd_c else ""
        w_desc = " &rarr; ".join(w_list[:4]).lower() if w_list else "wechselhaft"

        rr_700_p = {}
        for rx in sub_rows:
            if (rx[8] and rx[8] > 0.05) or (rx[9] and rx[9] > 0.05):
                d7 = w700_map.get(rx[0].strftime("%Y-%m-%dT%H:00"))
                if d7: rr_700_p[d7] = rr_700_p.get(d7, 0) + 1
        d7_p = f", aus {max(rr_700_p, key=rr_700_p.get)} heranziehend" if rr_700_p else ""
        if sn_p > 0 and rr_p > 0:
            n_desc = f"Es f&auml;llt verbreitet Schneeregen und Schnee (insgesamt rund {f1(rr_p)} mm Niederschlag, davon {f1(sn_p)} mm als Schnee{d7_p})."
        elif sn_p > 0:
            n_desc = f"Es f&auml;llt zeitweise leichter bis m&auml;&szlig;iger Schnee (Neuschneemenge um {f1(sn_p)} mm{d7_p})."
        elif rr_p >= 4.0:
            n_desc = f"Es zieht l&auml;nger anhaltender oder kr&auml;ftiger Regen durch (Regenmenge um {f1(rr_p)} mm{d7_p})."
        elif rr_p >= 0.8:
            n_desc = f"Es f&auml;llt zeitweise leichter bis m&auml;&szlig;iger Regen (Regenmenge um {f1(rr_p)} mm{d7_p})."
        elif rr_p > 0:
            n_desc = f"Vereinzelt f&auml;llt etwas leichter Regen oder Spr&uuml;hregen (geringe Menge um {f1(rr_p)} mm{d7_p})."
        elif cl_low_p >= 80:
            n_desc = "Es bleibt weitgehend trocken, aus einer geschlossenen tiefen Wolkendecke ist aber lokal leichter Spr&uuml;h- bzw. Nieselregen m&ouml;glich."
        else:
            n_desc = "Es bleibt durchweg trocken."

        sky_parts = []
        if cl_avg is not None: sky_parts.append(f"mittlere Bew&ouml;lkung um {cl_avg} %")
        if so_p >= 0.4: sky_parts.append(f"rund {f1(so_p)} Std. Sonnenschein")
        sky_desc = f" ({', '.join(sky_parts)})." if sky_parts else "."

        vis_desc = ""
        if vis_min is not None and vis_min < 1.5:
            vis_desc = f" Stellenweise tritt Nebel oder dichter Dunst auf (Sichtweite teils unter {f1(vis_min)} km)."
        elif rh_avg is not None and rh_avg >= 90:
            vis_desc = f" Die Luft ist mit rund {rh_avg} % relativer Feuchte sehr feucht."

        t_desc = ""
        if tmin_p is not None:
            frost_hint = " Es herrscht leichter bis m&auml;&szlig;iger Frost." if tmax_p <= 0 else (" Lokal ist leichter Boden- oder Luftfrost m&ouml;glich." if tmin_p <= 0 else "")
            t_desc = f" Die Temperaturen bewegen sich zwischen <b>{f1(tmin_p)} &deg;C</b> und <b>{f1(tmax_p)} &deg;C</b>.{frost_hint}"

        w_wind = ""
        if top_w:
            w_art = "st&uuml;rmischer" if max_fx >= 60 else ("frischer bis starker" if max_fx >= 40 else "schwacher bis m&auml;&szlig;iger")
            w_wind = f" Dazu weht {w_art} Wind aus <b>{top_w}</b> mit B&ouml;en bis <b>{f1(max_fx,0)} km/h</b> (Spitze gegen {max_fx_h} Uhr)."

        pr_desc = ""
        if len(pr_vals) >= 2:
            diff_p = pr_vals[-1] - pr_vals[0]
            trend_p = "steigend" if diff_p >= 2.0 else ("fallend" if diff_p <= -2.0 else "weitgehend gleichbleibend")
            pr_desc = f" Der Luftdruck liegt bei {f1(pr_vals[-1],0)} hPa ({trend_p})."

        pv_desc = f" Erwarteter PV-Ertrag in diesem Abschnitt: ca. <b>{f1(pv_p)} kWh</b>." if (cfg["kwp"] > 0 and pv_p >= 0.2) else ""

        return f"<div class='blk'><div class='btitle'>{title_lbl}</div><div>Wettercharakter: {w_desc}{sky_desc} {n_desc}{vis_desc}{t_desc}{w_wind}{pr_desc}{pv_desc}</div></div>"

    f48 = fut[:48]
    p_blocks, seen_days = [], []
    for r in f48:
        dk = r[0].strftime("%Y-%m-%d")
        if dk not in seen_days: seen_days.append(dk)
    for idx_d, dk in enumerate(seen_days):
        dr = [r for r in f48 if r[0].strftime("%Y-%m-%d") == dk]
        d_name = "Heute" if idx_d == 0 else ("Morgen" if idx_d == 1 else dr[0][0].strftime("%A, %d.%m."))
        early = [r for r in dr if r[0].hour < 6]
        morning = [r for r in dr if 6 <= r[0].hour < 12]
        afternoon = [r for r in dr if 12 <= r[0].hour < 18]
        evening = [r for r in dr if r[0].hour >= 18]
        if early: p_blocks.append(phase_report(f"{d_name} &ndash; Fr&uuml;hstunden (00 bis 06 Uhr)", early))
        if morning: p_blocks.append(phase_report(f"{d_name} &ndash; Vormittag (06 bis 12 Uhr)", morning))
        if afternoon: p_blocks.append(phase_report(f"{d_name} &ndash; Nachmittag (12 bis 18 Uhr)", afternoon))
        if evening: p_blocks.append(phase_report(f"{d_name} &ndash; Abend &amp; Nacht (18 bis 24 Uhr)", evening))

    txt_html = f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>48h Textbericht {cfg['name']}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;color:#0f172a;margin:14px;font-size:15.5px;line-height:1.62;max-width:800px}}h2{{color:#1e3a8a;margin:4px 0}}h3{{color:#1e40af;margin:18px 0 10px;font-size:16.5px}}.sum{{background:#fff;border:1px solid #cbd5e1;border-left:5px solid #1e4e8c;padding:11px 14px;border-radius:6px;margin-bottom:14px}}.blk{{background:#fff;border:1px solid #cbd5e1;border-left:4px solid #2563eb;padding:11px 14px;margin-bottom:10px;border-radius:6px}}.btitle{{font-weight:700;color:#1e3a8a;margin-bottom:4px;font-size:15.5px}}</style></head><body>{nav}<h2>Ausf&uuml;hrlicher 48h-Textbericht &ndash; {cfg['name']}</h2><div style='font-size:13px;color:#475569;margin-bottom:12px'>Station: <b>{meta.get(sid, '')}</b> &bull; DWD-Lauf: <b>{issue}</b> &bull; Stand: <b>{now.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>{warn_html}<div class='sum'>{s_gef}{s_kamin}{pv_box}</div><h3>Detaillierter Ablauf der n&auml;chsten 48 Stunden</h3>{''.join(p_blocks)}</body></html>"
    for e,g in [("Mon ","Mo "),("Tue ","Di "),("Wed ","Mi "),("Thu ","Do "),("Fri ","Fr "),("Sat ","Sa "),("Sun ","So "),("Monday","Montag"),("Tuesday","Dienstag"),("Wednesday","Mittwoch"),("Thursday","Donnerstag"),("Friday","Freitag"),("Saturday","Samstag"),("Sunday","Sonntag")]:
        txt_html = txt_html.replace(e, g)
    open(txt_out, "w", encoding="utf-8").write(txt_html)

if os.path.exists("site/index.html") and idx_boxes:
    idx_html = open("site/index.html", "r", encoding="utf-8").read()
    for st_name, b_html in idx_boxes.items():
        marker = f"<h2>{st_name}</h2>"
        if marker in idx_html:
            idx_html = idx_html.replace(marker, marker + "\n      " + b_html, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx_html)
