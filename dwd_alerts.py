import sys, urllib.request, zipfile, io, re, json
import xml.etree.ElementTree as ET

pat = sys.argv[1] if len(sys.argv) > 1 else ""
u = "https://" + "opendata.dwd.de" + "/weather/alerts/cap/COMMUNEUNION_DWD_STAT/Z_CAP_C_EDZW_LATEST_PVW_STATUS_PREMIUMDWD_COMMUNEUNION_DE.zip"
req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
data = urllib.request.urlopen(req, timeout=12).read()
z = zipfile.ZipFile(io.BytesIO(data))
out = []
for name in z.namelist():
    xml_s = z.read(name).decode("utf-8", "ignore")
    if re.search(pat, xml_s):
        root = ET.fromstring(xml_s)
        for inf in root.findall(".//{*}info"):
            lang = (inf.findtext("{*}language") or "").lower()
            if lang.startswith("de"):
                out.append({t.tag.split("}")[-1]: (t.text or "").strip() for t in inf})
print(json.dumps(out, ensure_ascii=False))