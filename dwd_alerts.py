import sys, urllib.request, zipfile, io, re, json
import xml.etree.ElementTree as ET

pat = sys.argv.pop() if len(sys.argv) > 1 else ""
host = ".".join(("opendata", "dwd", "de"))
path = "/".join(("weather", "alerts", "cap", "COMMUNEUNION_DWD_STAT", "Z_CAP_C_EDZW_LATEST_PVW_STATUS_PREMIUMDWD_COMMUNEUNION_DE.zip"))
u = "https://" + host + "/" + path
req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
data = urllib.request.urlopen(req, timeout=12).read()
z = zipfile.ZipFile(io.BytesIO(data))
out = list()
for name in z.namelist():
    xml_s = z.read(name).decode("utf-8", "ignore")
    if re.search(pat, xml_s):
        root = ET.fromstring(xml_s)
        for inf in root.iter():
            if inf.tag.endswith("info"):
                langs = list((c.text or "").strip().lower() for c in inf if c.tag.endswith("language"))
                if not langs or any(l.startswith("de") for l in langs):
                    out.append({t.tag.split("}").pop(): (t.text or "").strip() for t in inf})
print(json.dumps(out))