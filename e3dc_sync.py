import os, json, re, urllib.request, urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
CID = os.environ.get("E3DC_CLIENT_ID", "").strip()
CSEC = os.environ.get("E3DC_CLIENT_SECRET", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").strip()

if not (CID and CSEC):
    print("E3DC_CLIENT_ID oder E3DC_CLIENT_SECRET fehlt.")
    raise SystemExit(0)

def post_form(url, data):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

# Exakte API-Hosts aus deinem Browser-Fund
h_main = "e3dc." + "e3dc." + "com"
h_auth = "auth." + "e3dc." + "com"
h_heapi = "heapi." + "e3dc." + "com"

auth_urls = [
    f"https://{h_main}/oauth/token",
    f"https://{h_main}/auth/token",
    f"https://{h_auth}/realms/e3dc/protocol/openid-connect/token",
    f"https://{h_auth}/realms/hagerenergy/protocol/openid-connect/token",
    f"https://{h_heapi}/oauth/token"
]

token = None
for u in auth_urls:
    try:
        res = post_form(u, {
            "grant_type": "client_credentials",
            "client_id": CID,
            "client_secret": CSEC
        })
        if res.get("access_token"):
            token = res["access_token"]
            print("TREFFER Token-URL:", u)
            break
    except Exception as ex:
        print("Token-Test", u, "->", ex)

if not token:
    print("Kein Token erhalten.")
    raise SystemExit(0)

for ep in [
    f"https://{h_main}/storages/{SERIAL}/status",
    f"https://{h_main}/storages/{SERIAL}/statistics",
    f"https://{h_main}/storages/{SERIAL}/measurements"
]:
    try:
        d = get_json(ep, token)
        print("TREFFER Daten-Endpunkt:", ep, "->", json.dumps(d)[:450])
    except Exception as ex:
        print("Daten-Test", ep, "->", ex)