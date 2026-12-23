import os, ssl, hashlib, urllib.request, urllib.parse
import xml.etree.ElementTree as ET

FB_URL = os.environ.get("FB_GMAIN_URL", "").strip().rstrip("/")
FB_USER = os.environ.get("FB_GMAIN_USER", "").strip()
FB_PASS = os.environ.get("FB_GMAIN_PASS", "").strip()
TARGET_AIN = os.environ.get("TARGET_AIN", "").strip()
TARGET_TEMP = os.environ.get("TARGET_TEMP", "").strip()

if not (FB_URL and FB_USER and FB_PASS and TARGET_AIN and TARGET_TEMP):
    raise SystemExit("Fehlende Parameter fuer FRITZ!Box Sollwert.")
if not FB_URL.startswith("http"):
    FB_URL = "https://" + FB_URL

CTX = ssl._create_unverified_context()
def req_fb(url, data=None):
    b = urllib.parse.urlencode(data).encode() if data else None
    r = urllib.request.Request(url, data=b, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=25, context=CTX) as f:
        return f.read().decode("utf-8", "ignore")

root = ET.fromstring(req_fb(f"{FB_URL}/login_sid.lua?version=2"))
sid = (root.findtext("SID") or "").strip()
if not sid or sid == "0000000000000000":
    chal = (root.findtext("Challenge") or "").strip()
    if chal.startswith("2$"):
        p = chal.split("$")
        h1 = hashlib.pbkdf2_hmac("sha256", FB_PASS.encode(), bytes.fromhex(p[2]), int(p[1]))
        h2 = hashlib.pbkdf2_hmac("sha256", h1, bytes.fromhex(p[4]), int(p[3]))
        resp = f"{p[4]}${h2.hex()}"
    else:
        resp = f"{chal}-{hashlib.md5(f'{chal}-{FB_PASS}'.encode('utf-16le')).hexdigest()}"
    sid = (ET.fromstring(req_fb(f"{FB_URL}/login_sid.lua?version=2", {"username": FB_USER, "response": resp})).findtext("SID") or "").strip()

try:
    param = "253" if TARGET_TEMP.upper().startswith("AUS") else str(int(round(float(TARGET_TEMP.replace(",", ".")) * 2)))
    ain_q = urllib.parse.quote(TARGET_AIN)
    res = req_fb(f"{FB_URL}/webservices/homeautoswitch.lua?switchcmd=sethkrtsoll&ain={ain_q}&param={param}&sid={sid}")
    print(f"FRITZ!Box Sollwert gesetzt (AIN={TARGET_AIN} -> {TARGET_TEMP}, param={param}):", res.strip())
finally:
    try: req_fb(f"{FB_URL}/login_sid.lua?logout=1&sid={sid}")
    except Exception: pass