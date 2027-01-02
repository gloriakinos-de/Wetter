import os, json, re, subprocess, tempfile, time

raw = os.environ.get("REOLINK_CAMS", "").strip()
if not raw:
    print("REOLINK_CAMS Secret ist leer!")
    raise SystemExit(1)

cams = []
try:
    data = json.loads(raw)
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict):
                cams.append({"name": v.get("name", k), "uid": v.get("uid", k), "user": v.get("user", "admin"), "pass": v.get("password") or v.get("pass", "")})
            else:
                cams.append({"name": k, "uid": k, "user": "admin", "pass": str(v)})
    elif isinstance(data, list):
        for v in data:
            cams.append({"name": v.get("name", v.get("uid", "?")), "uid": v.get("uid", ""), "user": v.get("user", "admin"), "pass": v.get("password") or v.get("pass", "")})
except Exception:
    for line in raw.splitlines():
        parts = [p.strip() for p in re.split(r"[;|,]", line) if p.strip()]
        if len(parts) >= 3:
            cams.append({"name": parts[0], "uid": parts[1], "user": "admin", "pass": parts[2]})
        elif len(parts) == 2:
            cams.append({"name": parts[0], "uid": parts[0], "user": "admin", "pass": parts[1]})

print(f"Gefundene Kameras in REOLINK_CAMS: {len(cams)}")
for c in cams:
    print(f" -> {c['name']} | UID={c['uid'][:6]}... | user={c['user']} | pass_len={len(c['pass'])}")

if not cams:
    raise SystemExit(1)

# Neolink-Binary (mit Baichuan-P2P/Battery-Support) herunterladen & testen
nl_bin = "/tmp/neolink"
if not os.path.exists(nl_bin):
    urls = [
        "https://github.com",
        "https://github.com"
    ]
    for u in urls:
        rc = subprocess.run(["curl", "-fsSL", "-L", u, "-o", nl_bin]).returncode
        if rc == 0 and os.path.getsize(nl_bin) > 1000000:
            os.chmod(nl_bin, 0o755)
            print("Neolink geladen von:", u)
            break

if not os.path.exists(nl_bin) or os.path.getsize(nl_bin) < 1000000:
    print("Konnte Neolink-Binary nicht laden.")
    raise SystemExit(1)

cfg_lines = ["bind = \"127.0.0.1\"", "bind_port = 8554", "[mqtt]", "broker_addr = \"127.0.0.1\"", "port = 1883", ""]
for c in cams:
    cfg_lines += [
        "[[cameras]]",
        f"name = \"{c['name']}\"",
        f"username = \"{c['user']}\"",
        f"password = \"{c['pass']}\"",
        f"uid = \"{c['uid']}\"",
        "pause_on_disconnect = false",
        ""
    ]

cfg_path = "/tmp/neolink_test.toml"
open(cfg_path, "w", encoding="utf-8").write("\n".join(cfg_lines))

proc = subprocess.Popen([nl_bin, "mqtt", "--config", cfg_path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
t_end = time.time() + 45
while time.time() < t_end:
    line = proc.stdout.readline()
    if not line:
        if proc.poll() is not None:
            break
        time.sleep(0.2)
        continue
    if any(k in line.lower() for k in ("battery", "connected", "uid", "error", "login", "state", "ziegen", "sleep", "wake")):
        print("NEOLINK:", line.strip())
proc.terminate()