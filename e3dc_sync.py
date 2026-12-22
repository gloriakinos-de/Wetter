import os, json, base64, urllib.request, urllib.parse

CID = os.environ.get("E3DC_CLIENT_ID", "").strip()
CSEC = os.environ.get("E3DC_CLIENT_SECRET", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").strip()

h_main = "e3dc." + "e3dc." + "com"
base_hager = f"https://{h_main}/hager-energy-api"
b64 = base64.b64encode(f"{CID}:{CSEC}".encode("utf-8")).decode("ascii")

# 1. Test: Direktzugriff mit Basic Auth auf /hager-energy-api/
for ep in [
    f"{base_hager}/storages/{SERIAL}/status",
    f"{base_hager}/v1/storages/{SERIAL}/status",
    f"{base_hager}/storages",
    f"{base_hager}/v1/storages"
]:
    try:
        req = urllib.request.Request(ep, headers={"Authorization": f"Basic {b64}", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            print("TREFFER Basic-Auth:", ep, "->", r.read().decode("utf-8")[:400])
    except Exception as ex:
        print("Basic-Test", ep, "->", ex)

# 2. Test: Token-Endpunkte rund um /client/token und /clients/token
for tu in [
    f"{base_hager}/client/token",
    f"{base_hager}/clients/token",
    f"{base_hager}/v1/client/token",
    f"{base_hager}/auth/client/token"
]:
    for hdrs, body in [
        ({"Authorization": f"Basic {b64}", "Content-Type": "application/x-www-form-urlencoded"}, b"grant_type=client_credentials"),
        ({"Content-Type": "application/json"}, json.dumps({"clientId": CID, "clientSecret": CSEC}).encode("utf-8")),
        ({"Content-Type": "application/json"}, json.dumps({"client_id": CID, "client_secret": CSEC}).encode("utf-8"))
    ]:
        try:
            req = urllib.request.Request(tu, data=body, headers=hdrs)
            with urllib.request.urlopen(req, timeout=15) as r:
                print("TREFFER Token-Endpoint:", tu, "->", r.read().decode("utf-8")[:300])
        except Exception as ex:
            print("Token-Test", tu, "->", ex)