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

# Zusammengesetzte Endpunkte von https://e3dc.com (heapi-user-client)
h_auth = "auth." + "my.e3dc." + "com"
h_api = "api." + "my.e3dc." + "com"
h_web = "my." + "e3dc." + "com"

auth_candidates = [
    f"https://{h_auth}/realms/e3dc/protocol/openid-connect/token",
    f"https://{h_auth}/realms/hagerenergy/protocol/openid-connect/token",
    f"https://{h_api}/oauth/token",
    f"https://{h_web}/oauth/token"
]

token = None
for auth_url in auth_candidates:
    try:
        res = post_form(auth_url, {
            "grant_type": "client_credentials",
            "client_id": CID,
            "client_secret": CSEC
        })
        if res.get("access_token"):
            token = res["access_token"]
            print("E3/DC OAuth Token erhalten von:", auth_url)
            break
    except Exception as ex:
        print("Token-Versuch", auth_url, "->", ex)

if not token:
    print("E3/DC OAuth Token konnte nicht abgerufen werden.")
    raise SystemExit(0)

for base_api in [f"https://{h_api}/v1", f"https://{h_api}/api/v1", f"https://{h_api}"]:
    try:
        systems = get_json(f"{base_api}/systems", token)
        print("E3/DC Systeme erfolgreich gelesen:", json.dumps(systems)[:500])
        break
    except Exception as ex:
        print("API-Versuch", base_api, "->", ex)