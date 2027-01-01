import os, re, io, json, html, imaplib, email, zipfile, urllib.request
import xml.etree.ElementTree as ET
from email.header import decode_header
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
UBI_CACHE = "site/.ubimet_gmain.json"

def _safe_dec(b, cs):
    try:
        return b.decode("utf-8" if not cs or "unknown" in str(cs).lower() else cs, "ignore")
    except Exception:
        return b.decode("utf-8", "ignore")

def _dec(s):
    if not s: return ""
    return "".join(_safe_dec(p, e) if isinstance(p, bytes) else str(p) for p, e in decode_header(s))

def _body_text(msg):
    plain, htm = "", ""
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        ct = p.get_content_type()
        if ct == "text/plain" and not plain:
            plain = _safe_dec(p.get_payload(decode=True) or b'', p.get_content_charset())
        elif ct == "text/html" and not htm:
            htm = _safe_dec(p.get_payload(decode=True) or b'', p.get_content_charset())
    if plain.strip(): return plain
    return html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<style.*?</style>|<script.*?</script>", " ", htm, flags=re.S | re.I)))

def sync_ubimet_gmain():
    now = datetime.now(TZ)
    saved = json.load(open(UBI_CACHE, "r", encoding="utf-8")) if os.path.exists(UBI_CACHE) else []
    active = [x for x in (saved if isinstance(saved, list) else []) if datetime.fromisoformat(x["expires_iso"]) > now]
    user, pwd = os.environ.get("GMAIL_USER", "").strip(), os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    if user and pwd:
        try:
            M = imaplib.IMAP4_SSL("imap." + "gmail" + ".com")
            M.login(user, pwd)
            since_s = (now - timedelta(days=4)).strftime("%d-%b-%Y")
            seen = set()
            for box in ("INBOX", '"[Gmail]/Alle Nachrichten"', '"[Gmail]/All Mail"', '"[Gmail]/Papierkorb"', '"[Gmail]/Trash"'):
                if M.select(box, readonly=True)[0] != "OK": continue
                _, data = M.search(None, f'(SINCE "{since_s}")')
                for num in (data[0].split() if data and data[0] else [])[-40:]:
                    _, md = M.fetch(num, "(RFC822)")
                    if not md or not md[0]: continue
                    msg = email.message_from_bytes(md[0][1])
                    mid = str(msg.get("Message-ID") or num)
                    if mid in seen: continue
                    seen.add(mid)
                    frm_s = _dec(msg.get("From", ""))
                    sbj_s = _dec(msg.get("Subject", ""))
                    full = frm_s + "\n" + sbj_s + "\n" + _body_text(msg)
                    if "ubimet" not in full.lower() and "unwetterzentrale" not in full.lower(): continue
                    if not re.search(r"(?:gmain|tannh)", full, re.I): continue
                    print("UBIMET-TREFFER:", frm_s, "|", sbj_s)
                    if "entwarnung" in full.lower(): active = []; continue
                    lines = [re.sub(r"\s+", " ", l).strip() for l in full.splitlines() if l.strip()]
                    title = next((l.split(":", 1)[1].strip() or (lines[i + 1] if i + 1 < len(lines) else "Unwetterwarnung") for i, l in enumerate(lines) if l.lower().startswith("warnung:")), "UBIMET Unwetterwarnung")
                    m_lvl = re.search(r"Warnstufe\s+([A-Z]+)", full, re.I)
                    lvl = m_lvl.group(1).upper() if m_lvl else "ORANGE"
                    m_bis = re.search(r"bis\s+[^\d\r\n]*(\d{2}\.\d{2}\.\d{4}),?\s*(\d{2}:\d{2})\s*Uhr", full, re.I)
                    m_von = re.search(r"von\s+[^\d\r\n]*(\d{2}\.\d{2}\.\d{4}),?\s*(\d{2}:\d{2})\s*Uhr", full, re.I)
                    exp_dt = datetime.strptime(f"{m_bis.group(1)} {m_bis.group(2)}", "%d.%m.%Y %H:%M").replace(tzinfo=TZ) if m_bis else (now + timedelta(hours=12))
                    if exp_dt <= now: continue
                    desc = next((l for l in lines if len(l) > 35 and not any(k in l.lower() for k in ("ubimet", "tannhÃƒÂ¤uslweg", "tannhaeuslweg", "ausgabezeitpunkt", "gÃƒÂ¼ltig", "gueltig", "beachten sie", "warnstufe"))), "")
                    key = f"{title}|{lvl}|{exp_dt.isoformat()}"
                    if not any(x.get("key") == key for x in active):
                        active.append({"key": key, "title": title, "level": lvl, "von": f"{m_von.group(1)[:6]} {m_von.group(2)}" if m_von else "", "bis": f"{m_bis.group(1)[:6]} {m_bis.group(2)}" if m_bis else "", "expires_iso": exp_dt.isoformat(), "desc": desc})
            M.logout()
        except Exception as ex:
            print("UBIMET IMAP Hinweis:", ex)
    print("UBIMET-AKTIV:", len(active), [x.get("title") for x in active]); json.dump(active, open(UBI_CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return active
def build_warn_cards(sid, loc_name):
    pat = r"(?:806532004|06532004|106532000|Driedorf)" if sid == "L409" else r"(?:809172115|09172115|109172000|Bayerisch Gmain|Berchtesgadener Land|09172)"
    hits, seen, cards = [], set(), []
    try:
        cap_url = "https://" + ".".join(("opendata", "dwd", "de")) + "/weather/alerts/cap/COMMUNEUNION_DWD_STAT/Z_CAP_C_EDZW_LATEST_PVW_STATUS_PREMIUMDWD_COMMUNEUNION_DE.zip"
        zf = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(cap_url, timeout=12).read()))
        for zn in zf.namelist():
            if not zn.lower().endswith(".xml"): continue
            xb = zf.read(zn)
            if not re.search(pat, xb.decode("utf-8", "ignore"), re.I): continue
            for inf in ET.fromstring(xb).iter():
                if inf.tag.endswith("info"):
                    vals = {ch.tag.split("}")[-1]: (ch.text or "").strip() for ch in inf if ch.tag.split("}")[-1] in ("language", "headline", "event", "description", "instruction", "severity", "effective", "onset", "expires")}
                    if vals.get("language") and not vals["language"].lower().startswith("de"): continue
                    hl = vals.get("headline") or vals.get("event") or "DWD-Wetterwarnung"
                    key = (hl, vals.get("onset", ""), vals.get("expires", ""))
                    if key not in seen: seen.add(key); hits.append(vals)
    except Exception as ex:
        print("DWD CAP Hinweis:", ex)
    for w in hits:
        sev = w.get("severity", "").lower()
        bg = "#fee2e2;border-color:#dc2626;color:#7f1d1d" if sev in ("severe", "extreme") else "#fef3c7;border-color:#d97706;color:#78350f"
        hl = html.escape(w.get("headline") or w.get("event") or "DWD-Wetterwarnung")
        von, bis = w.get("onset") or w.get("effective") or "", w.get("expires") or ""
        try:
            if von: von = datetime.fromisoformat(von).astimezone(TZ).strftime("%d.%m. %H:%M")
        except Exception: pass
        try:
            if bis: bis = datetime.fromisoformat(bis).astimezone(TZ).strftime("%d.%m. %H:%M")
        except Exception: pass
        t_rng = f"{von} &ndash; {bis} Uhr" if (von or bis) else "aktuell"
        desc = html.escape(w.get("description", "")).replace("\n", "<br>")
        cards.append(f"<div style='background:{bg};border-left:5px solid;padding:8px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px'><div><b style='font-size:15px'>&#9888; {hl}</b> ({html.escape(loc_name)}) &bull; <b>G&uuml;ltig: {t_rng}</b></div><details style='margin-top:4px;cursor:pointer'><summary style='font-weight:600'>Offiziellen Warntext anzeigen</summary><div style='margin-top:6px;line-height:1.45'>{desc}</div></details></div>")
    ubi_cards = []
    ubi_cards = []
    if sid != "L409":
        for u in sync_ubimet_gmain():
            lvl = u.get("level", "ORANGE")
            bg = "#fee2e2;border-color:#dc2626;color:#7f1d1d" if "ROT" in lvl or "VIOLETT" in lvl else "#ffedd5;border-color:#ea580c;color:#7c2d12"
            t_rng = f"{u.get('von','')} &ndash; {u.get('bis','')} Uhr" if (u.get("von") or u.get("bis")) else "aktuell"
            desc = html.escape(u.get("desc", ""))
            ubi_cards.append(f"<div style='background:{bg};border-left:5px solid;padding:8px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px'><div><b style='font-size:15px'>&#9888; UBIMET ({html.escape(lvl)}): {html.escape(u.get('title',''))}</b> (Gro&szlig;gmain / Bayerisch Gmain) &bull; <b>G&uuml;ltig: {t_rng}</b></div>{f'<div style=\"margin-top:4px\">{desc}</div>' if desc else ''}</div>")
    ubi_cards = []
    if sid != "L409": open("site/.ubimet_gmain.html", "w", encoding="utf-8").write("".join(ubi_cards))
    cards.extend(ubi_cards)
    if sid != "L409": open("site/.ubimet_gmain.html", "w", encoding="utf-8").write("".join(ubi_cards))
    cards.extend(ubi_cards)
    return "".join(cards) if cards else f"<div style='background:#f0fdf4;border-left:5px solid #22c55e;color:#166534;padding:7px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px;font-weight:600'>&#10003; Keine aktiven DWD-/UBIMET-Wetterwarnungen f&uuml;r {html.escape(loc_name)}</div>"

def inject_warn_site():
    w_dr, w_gm = build_warn_cards("L409", "Driedorf"), build_warn_cards("P991", "Bayerisch Gmain")
    open("site/.warn_dr.html", "w", encoding="utf-8").write(w_dr)
    open("site/.warn_gm.html", "w", encoding="utf-8").write(w_gm)
    for fn, w_blk in [("site/text_driedorf.html", w_dr), ("site/text_gmain.html", w_gm)]:
        if os.path.exists(fn):
            ht = re.sub(r"(Stand:\s*<b>.*?</b></div>).*?(<div class=['"']sum['"']>)", lambda m: m.group(1) + w_blk + m.group(2), open(fn, "r", encoding="utf-8").read(), flags=re.S)
            open(fn, "w", encoding="utf-8").write(ht)
    for fn, w_blk in [("site/mosmix_s_driedorf.html", w_dr), ("site/mosmix_s_gmain.html", w_gm)]:
        if os.path.exists(fn):
            ht = re.sub(r"(Abgerufen:\s*<b>.*?</b></div>).*?(<div style='background:#f8fafc)", lambda m: m.group(1) + w_blk + m.group(2), open(fn, "r", encoding="utf-8").read(), flags=re.S)
            open(fn, "w", encoding="utf-8").write(ht)
    ubi_h = open("site/.ubimet_gmain.html", "r", encoding="utf-8").read() if os.path.exists("site/.ubimet_gmain.html") else ""
    for fn in ("site/mosmix_gmain.html", "site/mosmix_gmain_kurz.html"):
        if os.path.exists(fn):
            ht = re.sub(r"<!-- UBI_START -->.*?<!-- UBI_END -->", "", open(fn, "r", encoding="utf-8").read(), flags=re.S)
            if ubi_h:
                ht = ht.replace("<h3", f"<!-- UBI_START -->{ubi_h}<!-- UBI_END --><h3", 1)
            open(fn, "w", encoding="utf-8").write(ht)
    ubi_h = open("site/.ubimet_gmain.html", "r", encoding="utf-8").read() if os.path.exists("site/.ubimet_gmain.html") else ""
    for fn in ("site/mosmix_gmain.html", "site/mosmix_gmain_kurz.html"):
        if os.path.exists(fn):
            ht = re.sub(r"<!-- UBI_START -->.*?<!-- UBI_END -->", "", open(fn, "r", encoding="utf-8").read(), flags=re.S)
            if ubi_h:
                ht = ht.replace("<h3", f"<!-- UBI_START -->{ubi_h}<!-- UBI_END --><h3", 1)
            open(fn, "w", encoding="utf-8").write(ht)
    if os.path.exists("site/index.html"):
        idx = re.sub(r"<div class='warn-banner-(?:dr|gm)'.*?</div>\s*<!-- /WARN_BANNER -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
        if "&#9888;" in w_dr or "âš " in w_dr:
            b_dr = "\n      <div class='warn-banner-dr' style='background:#fee2e2;border:1px solid #fca5a5;border-left:5px solid #dc2626;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7f1d1d'><a href='text_driedorf.html' target='_blank' style='color:#7f1d1d;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung f&uuml;r Driedorf &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
            idx = re.sub(r"(<h2[^>]*>(?:(?!</h2>).)*?Driedorf(?:(?!</h2>).)*?</h2>)", lambda m: m.group(1) + b_dr, idx, count=1, flags=re.S)
        if "&#9888;" in w_gm or "âš " in w_gm:
            b_gm = "\n      <div class='warn-banner-gm' style='background:#ffedd5;border:1px solid #fdba74;border-left:5px solid #ea580c;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7c2d12'><a href='text_gmain.html' target='_blank' style='color:#7c2d12;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / UBIMET) f&uuml;r Bayerisch Gmain &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
            idx = re.sub(r"(<h2[^>]*>(?:(?!</h2>).)*?Bayerisch Gmain(?:(?!</h2>).)*?</h2>)", lambda m: m.group(1) + b_gm, idx, count=1, flags=re.S)
        if "&#9888;" in w_gm or "âš " in w_gm:
            idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      <div class='warn-banner-gm' style='background:#ffedd5;border:1px solid #fdba74;border-left:5px solid #ea580c;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7c2d12'><a href='text_gmain.html' target='_blank' style='color:#7c2d12;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / UBIMET) f&uuml;r Bayerisch Gmain &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->", 1)
        open("site/index.html", "w", encoding="utf-8").write(idx)
    print(f"WARNUNGEN 15m OK (Driedorf={'9888' in w_dr}, Gmain={'9888' in w_gm})")

if __name__ == "__main__":
    inject_warn_site()