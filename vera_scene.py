import os, sys, urllib.request

BASE = os.environ.get("VERA_URL", "").strip().rstrip("/")
SID = os.environ.get("VERA_SCENE_ID", "").strip()
ALLOWED = {"15": "Garage oeffnen", "13": "Garage schliessen"}

if not BASE or SID not in ALLOWED:
    print(f"Vera-Parameter ungueltig (SID={SID}).")
    sys.exit(1)

url = f"{BASE}/data_request?id=lu_action&serviceId=urn:micasaverde-com:serviceId:HomeAutomationGateway1&action=RunScene&SceneNum={SID}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=20) as r:
    body = r.read().decode("utf-8", "ignore")
    print(f"VERA OK: Szene {SID} ({ALLOWED[SID]}) gestartet (HTTP {r.status}): {body[:120]}")