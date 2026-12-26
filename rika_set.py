import os, re, json, time, urllib.request, urllib.parse, http.cookiejar

EMAIL, PASSW = os.environ.get("RIKA_EMAIL", "").strip(), os.environ.get("RIKA_PASSWORD", "").strip()
OFEN, BETR = os.environ.get("RIKA_OFEN", "Como").strip(), os.environ.get("RIKA_BETRIEB", "keep").strip()
LEIST = int(os.environ.get("RIKA_LEISTUNG", "60") or "60")

base = "https://" + ".".join(("www", "rika-firenet", "com"))
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
opener.addheaders = (("User-Agent", "Mozilla/5.0"), ("X-Requested-With", "XMLHttpRequest"))

html = opener.open(base + "/web/login", data=urllib.parse.urlencode({"email": EMAIL, "password": PASSW}).encode("utf-8"), timeout=20).read().decode("utf-8", "ignore")
if "/web/stove/" not in html: html = opener.open(base + "/web/summary", timeout=20).read().decode("utf-8", "ignore")
found = dict()
for m in re.finditer(r'href=["\']/web/stove/([a-zA-Z0-9_-]+)["\'][^>]*>(.*?)</a>', html, flags=re.S | re.I):
    found.setdefault(m.group(1).strip(), re.sub(r"<[^>]+>", "", m.group(2)).strip())
for sid in set(re.findall(r'/web/stove/([a-zA-Z0-9_-]+)', html)): found.setdefault(sid, sid)

for sid, fb in found.items():
    st = json.loads(opener.open(f"{base}/api/client/{sid}/status", timeout=20).read().decode("utf-8", "ignore"))
    if OFEN.lower() in str(st.get("name") or fb).lower():
        ctrl = dict()
        for k, v in st.get("controls", dict()).items():
            if isinstance(v, bool):
                ctrl[k] = "true" if v else "false"
            elif v is not None:
                ctrl[k] = str(v)
        ctrl["heatingPower"] = str(max(30, min(100, LEIST)))
        if BETR == "on": ctrl["onOff"] = "true"
        elif BETR == "off": ctrl["onOff"] = "false"
        form_data = urllib.parse.urlencode(ctrl).encode("utf-8")
        res = opener.open(f"{base}/api/client/{sid}/controls", data=form_data, timeout=20).read().decode("utf-8", "ignore")
        print(f"RIKA Set OK ({OFEN}: {ctrl.get('heatingPower')}%, onOff={ctrl.get('onOff')}) -> {res}")
        time.sleep(3); break