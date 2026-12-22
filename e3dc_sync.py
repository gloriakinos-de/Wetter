import os, json, urllib.request, urllib.parse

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

def post_json(url, data, auth_hdr=None):
    body = json.dumps(data).encode("utf-8")
    hdrs = {"Content-Type": "application/json", "Accept": "application/json"}
    if auth_hdr: hdrs["Authorization"] = auth_hdr
    req = urllib.request.Request(url, data=body, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

h_main = "e3dc." + "e3dc." + "com"
base_hager = f"https://{h_main}/hager-energy-api"

token_paths = [
    f"{base_hager}/oauth/token",
    f"{base_hager}/v1/oauth/token",
    f"{base_hager}/auth/token",
    f"{base_hager}/token"
]

token = None
for u in token_paths:
    for mode in ["form", "json"]:
        try:
            payload = {"grant_type": "client_credentials", "client_id": CID, "client_secret": CSEC}
            res = post_form(u, payload) if mode == "form" else post_json(u, payload)
            t_val = res.get("access_token") or res.get("token")
            if t_val:
                token = t_val
                print("TREFFER Token:", u, mode)
                break
        except Exception as ex:
            print("Test", u, mode, "->", ex)
    if token:
        break

if not token:
    print("Token unter /hager-energy-api/ noch nicht gefunden.")
    raise SystemExit(0)

for ep in [
    f"{base_hager}/storages/{SERIAL}/status",
    f"{base_hager}/v1/storages/{SERIAL}/status",
    f"https://{h_main}/storages/{SERIAL}/status",
    f"{base_hager}/storages"
]:
    try:
        d = get_json(ep, token)
        print("TREFFER Daten:", ep, "->", json.dumps(d)[:500])
    except Exception as ex:
        print("Daten-Test", ep, "->", ex)