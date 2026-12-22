import os, json, re, urllib.request, urllib.parse, http.cookiejar

USER = os.environ.get("E3DC_USER", "").strip()
PASS = os.environ.get("E3DC_PASS", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").replace("S10-", "").strip()

if not (USER and PASS):
    print("E3DC_USER oder E3DC_PASS fehlt.")
    raise SystemExit(0)

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
opener.addheaders = [
    ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"),
    ("Accept", "application/json, text/plain, */*")
]

h_portal = "my." + "e3dc." + "com"
h_api = "e3dc." + "e3dc." + "com"

# 1. Config / Login-Endpunkte von https://e3dc.com pruefen
for cfg_u in [f"https://{h_portal}/config.json", f"https://{h_portal}/env.js", f"https://{h_api}/users/login", f"https://{h_api}/auth/login"]:
    try:
        with opener.open(cfg_u, timeout=15) as r:
            txt = r.read().decode("utf-8", errors="ignore")
            print("GET", cfg_u, "->", txt[:300])
    except Exception as ex:
        print("GET", cfg_u, "->", ex)

# 2. Direkter HTTPS-Login gegen https://e3dc.com / https://e3dc.com testen
for login_u in [
    f"https://{h_api}/users/login",
    f"https://{h_api}/auth/login",
    f"https://{h_api}/login",
    f"https://{h_portal}/api/login"
]:
    for payload in [
        {"email": USER, "password": PASS},
        {"username": USER, "password": PASS}
    ]:
        try:
            req = urllib.request.Request(login_u, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            with opener.open(req, timeout=15) as r:
                resp_txt = r.read().decode("utf-8", errors="ignore")
                print("TREFFER Login:", login_u, "->", resp_txt[:300])
                data = json.loads(resp_txt)
                tok = data.get("token") or data.get("access_token") or data.get("jwt")
                if tok:
                    s_req = urllib.request.Request(f"https://{h_api}/storages/{SERIAL}/status", headers={"Authorization": f"Bearer {tok}"})
                    with opener.open(s_req, timeout=15) as sr:
                        print("TREFFER STATUS:", sr.read().decode("utf-8")[:500])
                break
        except Exception as ex:
            print("POST", login_u, "->", ex)