import sys, urllib.request, zipfile, io, json
from datetime import datetime
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

st = sys.argv.pop() if len(sys.argv) > 1 else "L409"
host = ".".join(("opendata", "dwd", "de"))
path = "/".join(("weather", "local_forecasts", "mos", "MOSMIX_L", "single_stations", st, "kml", f"MOSMIX_L_LATEST_{st}.kmz"))
u = "https://" + host + "/" + path
req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
data = urllib.request.urlopen(req, timeout=15).read()
z = zipfile.ZipFile(io.BytesIO(data))
kml_name = next(n for n in z.namelist() if n.endswith(".kml"))
root = ET.fromstring(z.read(kml_name))

tz = ZoneInfo("Europe/Berlin")
times = list()
for el in root.iter():
    if el.tag.endswith("TimeStep") and el.text:
        dt = datetime.fromisoformat(el.text.strip().replace("Z", "+00:00")).astimezone(tz)
        times.append(dt.strftime("%Y-%m-%d"))

vals = dict()
for el in root.iter():
    if el.tag.endswith("Forecast"):
        ename = None
        for k, v in el.attrib.items():
            if k.endswith("elementName"):
                ename = v
        if ename in ("TTT", "RR1c", "FF", "N", "Rad1h"):
            for c in el:
                if c.tag.endswith("value") and c.text:
                    vals[ename] = c.text.split()

days = dict()
for idx, dk in enumerate(times):
    d = days.setdefault(dk, {"tx": None, "tn": None, "rr": 0.0, "fx": 0.0, "n_sum": 0.0, "n_cnt": 0, "rad": 0.0})
    def get_v(key):
        arr = vals.get(key)
        if not arr or idx >= len(arr) or arr[idx] == "-": return None
        try: return float(arr[idx])
        except Exception: return None
    ttt = get_v("TTT")
    if ttt is not None:
        tc = ttt - 273.15
        if d["tx"] is None or tc > d["tx"]: d["tx"] = tc
        if d["tn"] is None or tc < d["tn"]: d["tn"] = tc
    rr = get_v("RR1c")
    if rr is not None: d["rr"] += max(0.0, rr)
    ff = get_v("FF")
    if ff is not None: d["fx"] = max(d["fx"], ff * 3.6)
    nn = get_v("N")
    if nn is not None:
        d["n_sum"] += nn
        d["n_cnt"] += 1
    rd = get_v("Rad1h")
    if rd is not None: d["rad"] += max(0.0, rd) / 3600.0

out = dict()
for dk in sorted(days.keys())[:12]:
    d = days[dk]
    if d["tx"] is not None:
        out[dk] = {
            "Tx": round(d["tx"], 1),
            "Tn": round(d["tn"], 1),
            "Rr": round(d["rr"], 1),
            "Fx": round(d["fx"], 1),
            "N": round(d["n_sum"] / d["n_cnt"], 1) if d["n_cnt"] else 50.0,
            "Rad": round(d["rad"], 2)
        }
print(json.dumps(out))