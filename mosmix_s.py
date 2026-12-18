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
WW = {0:"Klar",1:"Heiter",2:"Wolkig",3:"Bedeckt",10:"Dunst",11:"Bodennebel",45:"Nebel",48:"Reifnebel",51:"Spr&uuml;hregen",61:"Leichter Regen",63:"Regen",65:"Starkregen",66:"Glatteis",68:"Schneeregen",71:"Leichter Schnee",73:"Schnee",75:"Starker Schnee",80:"Regenschauer",85:"Schneeschauer",95:"Gewitter"}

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
urllib.request.urlretrieve(URL, KMZ)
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
for sid, cfg in STATIONS.items():
    if sid not in found: continue
    d = found[sid]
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
        pv = pv_kw(dt, t2, rad, rr, wi, cfg["lat"], cfg["lon"], cfg["kwp"])
        rows.append((dt,t2,rh,wd,ff,fx,pr,so,rr,sn,wp,ws,wt,wz,wm,vis,cl,cl_low,wt_txt,pv))
        dk = dt.strftime("%Y-%m-%d")
        days.setdefault(dk, {"l":dt.strftime("%a %d.%m."),"min":99,"max":-99,"rr":0,"sn":0,"so":0,"pv":0,"fx":0,"wp":0,"ww":[]})
        dy = days[dk]
        if t2 is not None: dy["min"], dy["max"] = min(dy["min"],t2), max(dy["max"],t2)
        if fx is not None: dy["fx"] = max(dy["fx"],fx)
        if wp is not None: dy["wp"] = max(dy["wp"],wp)
        dy["rr"] += rr; dy["sn"] += sn; dy["so"] += so/60; dy["pv"] += pv
        if wt_txt != "-" and wt_txt not in dy["ww"]: dy["ww"].append(wt_txt)

    fut = [r for r in rows if r[0] >= now.replace(minute=0,second=0,microsecond=0)][:72]
    d_keys = sorted(days.keys())
    d0 = days[d_keys[0]] if len(d_keys) > 0 else None
    d1 = days[d_keys[1]] if len(d_keys) > 1 else None
    def sum_txt(dy, lbl):
        if not dy: return ""
        w_s = " &rarr; ".join(dy["ww"][:4]) if dy["ww"] else "wechselhaft"
        return f"<div><b>{lbl} ({dy['l']}):</b> {w_s} &bull; <b>{f1(dy['min'])}&deg; bis {f1(dy['max'])}&deg;C</b> &bull; B&ouml;en bis <b>{f1(dy['fx'],0)} km/h</b> &bull; Regen <b>{f1(dy['rr'])} mm</b> &bull; Sonne <b>{f1(dy['so'])} Std.</b></div>"
    pv_box = ""
    if cfg["kwp"] > 0 and d0 and d1:
        bat_pct = min(100, round((d1["pv"] / 18.0) * 100))
        pv_box = f"<div style='margin-top:4px;color:#15803d'><b>PV-Prognose:</b> Heute ca. <b>{f1(d0['pv'])} kWh</b>, morgen ca. <b>{f1(d1['pv'])} kWh</b> (~<b>{bat_pct} %</b> Speicherladung).</div>"
    box = f"<div style='background:#fff;border:1px solid #cbd5e1;border-left:5px solid #1e4e8c;padding:9px 12px;margin:8px 0 12px;max-width:1100px;border-radius:4px;font-size:13px;line-height:1.55'>{sum_txt(d0,'Heute')}{sum_txt(d1,'Morgen')}{pv_box}</div>"
    nav = "<div style='margin-bottom:8px'><a href='index.html' style='display:inline-block;padding:5px 10px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600;font-size:13px'>&larr; Wetter-Cockpit</a></div>"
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
    pt, pcl, ppv, pff, pfx, tips = [], [], [], [], [], []; sx = pw / max(1, len(g48)-1)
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
        if r[8] > 0:
            bh = min(h2, (r[8]/rrm)*h2); svg.append(f"<rect x='{gx-6:.1f}' y='{y2+h2-bh:.1f}' width='12' height='{bh:.1f}' fill='#3b82f6' opacity='0.8'/>")
        if r[16] is not None: pcl.append(f"{gx:.1f},{y2+h2-(r[16]/100)*h2:.1f}")
        if r[4] is not None: pff.append(f"{gx:.1f},{y3+h3-(min(wmax,r[4])/wmax)*h3:.1f}")
        if r[5] is not None:
            fy = y3+h3-(min(wmax,r[5])/wmax)*h3; pfx.append(f"{gx:.1f},{fy:.1f}")
            if r[5] >= 40 and r[0].hour % 3 == 0: svg.append(f"<text x='{gx:.1f}' y='{max(y3+13,fy-4):.1f}' font-size='10' font-weight='700' text-anchor='middle' fill='#b45309'>{f1(r[5],0)}</text>")
        if cfg["kwp"] > 0:
            pvy = y3+h3-(r[19]/pvm)*h3; ppv.append(f"{gx:.1f},{pvy:.1f}")
            if r[19] >= 0.4 and r[0].hour % 2 == 0: svg.append(f"<text x='{gx:.1f}' y='{max(y3+14,pvy-4):.1f}' font-size='10.5' font-weight='700' text-anchor='middle' fill='#15803d'>{f1(r[19])}kW</text>")
        pvs = f" | PV: {f1(r[19],2)} kW" if cfg["kwp"]>0 else ""
        tips.append(f"'{r[0].strftime('%a %d.%m. %H:%M')} | {r[18]} | Temp: {f1(r[1])}\u00b0| Feuchte: {f1(r[2],0)}% | Wind: {r[3]} {f1(r[4],0)}/{f1(r[5],0)} km/h | Regen: {f1(r[8])} mm | Sonne: {f1(r[7],0)} Min | Wolken: {f1(r[16],0)}%{pvs}'")
    if pt: svg.append(f"<polyline fill='none' stroke='#dc2626' stroke-width='2.5' points='{' '.join(pt)}'/>")
    if pcl: svg.append(f"<polyline fill='none' stroke='#64748b' stroke-width='1.8' points='{' '.join(pcl)}'/>")
    if pff: svg.append(f"<polyline fill='none' stroke='#0284c7' stroke-width='1.8' points='{' '.join(pff)}'/>")
    if pfx: svg.append(f"<polyline fill='none' stroke='#d97706' stroke-width='2.0' stroke-dasharray='4,2' points='{' '.join(pfx)}'/>")
    if ppv: svg.append(f"<polyline fill='none' stroke='#16a34a' stroke-width='2.5' points='{' '.join(ppv)}'/>")
    svg.append(f"<line id='crs' x1='0' y1='{y1-10}' x2='0' y2='{y3+h3}' stroke='#0f172a' stroke-width='1.3' stroke-dasharray='3,3' style='display:none'/>")
    svg.append("<g id='ttG' style='display:none;pointer-events:none'><rect id='ttR' x='0' y='36' width='225' height='108' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text id='tt1' x='8' y='54' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text id='tt2' x='8' y='71' font-size='11' fill='#0f172a'></text><text id='tt3' x='8' y='87' font-size='11' fill='#0f172a'></text><text id='tt4' x='8' y='103' font-size='11' fill='#0f172a'></text><text id='tt5' x='8' y='119' font-size='11' fill='#0f172a'></text><text id='tt6' x='8' y='135' font-size='11' font-weight='700' fill='#15803d'></text></g>")
    svg.append(f"<rect x='{L}' y='{y1-10}' width='{pw}' height='{y3+h3-y1+10}' fill='transparent' style='cursor:crosshair' onmousemove='mvS(evt)' ontouchmove='mvS(evt)' onmouseleave='document.getElementById(\"crs\").style.display=\"none\";document.getElementById(\"ttG\").style.display=\"none\"'/></svg>")
    leg = "<div style='font-size:12.5px;margin-bottom:6px'><b style='color:#dc2626'>&#9473; Temp (&deg;C)</b> &nbsp; <b style='color:#ca8a04'>&#9646; Sonne (Min)</b> &nbsp; <b style='color:#2563eb'>&#9646; Regen (mm)</b> &nbsp; <b style='color:#64748b'>&#9473; Wolken (%)</b> &nbsp; <b style='color:#0284c7'>&#9473; Wind</b> &nbsp; <b style='color:#d97706'>&#9476; B&ouml;en (km/h)</b>" + (" &nbsp; <b style='color:#16a34a'>&#9473; PV (kW)</b>" if cfg["kwp"]>0 else "") + "</div>"
    hv = f"<div id='hvS' style='background:#eff6ff;border:1px solid #93c5fd;padding:7px 10px;border-radius:6px;font-size:13px;margin-bottom:12px;color:#1e3a8a'>Maus &uuml;ber Grafik bewegen oder antippen f&uuml;r Stundenwerte...</div><script>const tS=[{','.join(tips)}];function mvS(e){{const s=document.getElementById('svgS'),r=s.getBoundingClientRect(),cx=(e.touches?e.touches[0].clientX:e.clientX),x=(cx-r.left)*(1100/r.width);let i=Math.round((x-62)/({pw}/Math.max(1,tS.length-1)));i=Math.max(0,Math.min(tS.length-1,i));const gx=62+i*({pw}/Math.max(1,tS.length-1)),c=document.getElementById('crs');c.setAttribute('x1',gx);c.setAttribute('x2',gx);c.style.display='block';const txt=tS[i];const d=document.createElement('textarea');d.innerHTML=txt;const cl=d.value;document.getElementById('hvS').textContent=cl;const pts=cl.split(' | '),g=document.getElementById('ttG'),bx=(gx>800?gx-235:gx+10);g.setAttribute('transform','translate('+bx+',0)');g.style.display='block';document.getElementById('tt1').textContent=(pts[0]||'')+' \u2013 '+(pts[1]||'');document.getElementById('tt2').textContent=(pts[2]||'')+' | '+(pts[3]||'');document.getElementById('tt3').textContent=pts[4]||'';document.getElementById('tt4').textContent=(pts[5]||'')+' | '+(pts[6]||'');document.getElementById('tt5').textContent=pts[7]||'';document.getElementById('tt6').textContent=pts[8]||'';}}</script>"
    gfx = f"{leg}<div style='overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #cbd5e1;background:#fff;margin-bottom:6px'>{''.join(svg)}</div>{hv}"
    d_tr = "".join(f"<tr><td><b>{v['l']}</b></td><td style='text-align:left'>{' &rarr; '.join(v['ww'][:4])}</td><td>{f1(v['min'])}&deg;</td><td>{f1(v['max'])}&deg;</td><td>{f1(v['fx'],0)}</td><td>{f1(v['rr'])}</td><td>{f1(v['sn'])}</td><td>{f1(v['so'])}</td>{'<td><b>'+f1(v['pv'])+'</b></td>' if cfg['kwp']>0 else ''}</tr>" for v in list(days.values())[:10])
    h_tr = "".join(f"<tr><td>{r[0].strftime('%a %d.%m. %H:%M')}</td><td style='text-align:left'>{r[18]}</td><td><b>{f1(r[1])}&deg;</b></td><td>{f1(r[2],0)}%</td><td>{r[3]} {f1(r[4],0)}/{f1(r[5],0)}</td><td>{f1(r[6],0)}</td><td>{f1(r[7],0)}</td><td>{f1(r[8])}</td><td>{f1(r[9])}</td><td>{f1(r[15])}</td><td>{f1(r[16],0)}%</td><td>{f1(r[17],0)}%</td>{'<td><b>'+f1(r[19],2)+'</b></td>' if cfg['kwp']>0 else ''}</tr>" for r in fut)
    pvh = "<th>PV (kWh)</th>" if cfg["kwp"]>0 else ""
    pvh2 = "<th>PV (kW)</th>" if cfg["kwp"]>0 else ""
    html = f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>MOSMIX_S {cfg['name']}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;margin:10px;font-size:14px}}h2{{color:#1e3a8a;margin:0 0 4px}}table{{border-collapse:collapse;width:100%;max-width:1300px;background:#fff;font-size:12.5px;margin-bottom:14px}}th,td{{border:1px solid #cbd5e1;padding:4px 6px;text-align:right;white-space:nowrap}}th{{background:#e2e8f0;text-align:center}}td:first-child{{text-align:left}}@media(max-width:950px){{table{{display:block;overflow-x:auto}}}}</style></head><body>{nav}<h2>DWD MOSMIX_S (St&uuml;ndlich) &ndash; {cfg['name']}</h2><div style='margin-bottom:10px;color:#475569'>Station: <b>{meta.get(sid, "")}</b> &bull; DWD-Lauf: <b>{issue}</b> &bull; Abgerufen: <b>{now.strftime('%d.%m.%Y %H:%M Uhr')}</b></div>{box}{gfx}<h3>10-Tage-&Uuml;bersicht</h3><table><thead><tr><th>Tag</th><th>Wetter</th><th>Min</th><th>Max</th><th>B&ouml;en</th><th>Regen</th><th>Schnee</th><th>Sonne</th>{pvh}</tr></thead><tbody>{d_tr}</tbody></table><h3>Stundenverlauf (72h)</h3><table><thead><tr><th>Zeit</th><th>Wetter</th><th>Temp</th><th>Feuchte</th><th>Wind</th><th>Druck</th><th>Sonne</th><th>Regen</th><th>Schnee</th><th>Sicht</th><th>Wolken</th><th>Tiefe W.</th>{pvh2}</tr></thead><tbody>{h_tr}</tbody></table></body></html>"
    for e,g in [("Mon ","Mo "),("Tue ","Di "),("Wed ","Mi "),("Thu ","Do "),("Fri ","Fr "),("Sat ","Sa "),("Sun ","So ")]: html=html.replace(e,g)
    open(cfg["out"], "w", encoding="utf-8").write(html)