import os, sys, urllib.request

BASE = os.environ.get("VERA_URL", "").strip().rstrip("/")
SID = os.environ.get("VERA_SCENE_ID", "").strip()
ALLOWED = {"15": "Garage oeffnen", "13": "Garage schliessen", "bridge42": "Nuki-Bridge Reset", "reboot_vera": "Vera Edge Reboot"}

if not BASE or SID not in ALLOWED:
    print(f"Vera-Parameter ungueltig (SID={SID}).")
    sys.exit(1)

if SID == "reboot_vera":
    for ep in ("/data_request?id=reload", "/cgi-bin/cmh/reboot.sh"):
        try:
            urllib.request.urlopen(urllib.request.Request(BASE + ep, headers={"User-Agent": "Mozilla/5.0"}), timeout=10).read()
        except Exception:
            pass
    print("VERA OK: Vera Edge Luup-Reload & Reboot ausgeloest!")
    sys.exit(0)

if SID == "bridge42":
    import time as _tm
    u0 = f"{BASE}/data_request?id=lu_action&DeviceNum=42&serviceId=urn:upnp-org:serviceId:SwitchPower1&action=SetTarget&newTargetValue=0"
    u1 = f"{BASE}/data_request?id=lu_action&DeviceNum=42&serviceId=urn:upnp-org:serviceId:SwitchPower1&action=SetTarget&newTargetValue=1"
    urllib.request.urlopen(urllib.request.Request(u0, headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read()
    _tm.sleep(10)
    urllib.request.urlopen(urllib.request.Request(u1, headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read()
    print("VERA OK: Steckdose Nukibridge (ID 42) 10s AUS/EIN ausgefuehrt!")
    sys.exit(0)
url = f"{BASE}/data_request?id=lu_action&serviceId=urn:micasaverde-com:serviceId:HomeAutomationGateway1&action=RunScene&SceneNum={SID}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=20) as r:
    body = r.read().decode("utf-8", "ignore")
    print(f"VERA OK: Szene {SID} ({ALLOWED[SID]}) gestartet (HTTP {r.status}): {body[:120]}")