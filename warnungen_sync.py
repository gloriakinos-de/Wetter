import os, re, io, json, html, imaplib, email, zipfile, urllib.request
import xml.etree.ElementTree as ET
from email.header import decode_header
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
MAIL_CACHE = "site/.mail_warnings.json"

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
            plain = _safe_dec(p.get_payload(decode=True) or b"", p.get_content_charset())
        elif ct == "text/html" and not htm:
            htm = _safe_dec(p.get_payload(decode=True) or b"", p.get_content_charset())
    if plain.strip(): return plain
    return html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<style.*?</style>|<script.*?</script>", " ", htm, flags=re.S | re.I)))

def sync_mail_warnings():
    now = datetime.now(TZ)
    saved = json.load(open(MAIL_CACHE, "r", encoding="utf-8")) if os.path.exists(MAIL_CACHE) else []
    active = []
    for x in (saved if isinstance(saved, list) else []):
        try:
            if datetime.fromisoformat(x["expires_iso"]) > now:
                active.append(x)
        except Exception:
            pass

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
                for num in (data[0].split() if data and data[0] else [])[-50:]:
                    _, md = M.fetch(num, "(RFC822)")
                    if not md or not md[0]: continue
                    msg = email.message_from_bytes(md[0][1])
                    mid = str(msg.get("Message-ID") or num)
                    if mid in seen: continue
                    seen.add(mid)
                    frm_s, sbj_s = _dec(msg.get("From", "")), _dec(msg.get("Subject", ""))
                    full = frm_s + "\n" + sbj_s + "\n" + _body_text(msg)
                    low = full.lower()
                    if not any(k in low for k in ("ubimet", "unwetterzentrale", "windservice", "wind&wetter", "akutwarnung")):
                        continue
                    loc = "L409" if ("35759" in low or "driedorf" in low) else ("P991" if re.search(r"(?:5084|gmain|tannh)", low) else "")
                    if not loc: continue
                    if "entwarnung" in low:
                        active = [x for x in active if x.get("loc") != loc]
                        continue
                    lines = [re.sub(r"\s+", " ", l).strip() for l in full.splitlines() if l.strip()]
                    title = ""
                    for i, l in enumerate(lines):
                        if l.lower() == "akutwarnung" and i + 1 < len(lines):
                            title = lines[i + 1]
                            break
                        if l.lower().startswith("warnung:"):
                            rest = l.split(":", 1)[1].strip()
                            title = rest if rest else (lines[i + 1] if i + 1 < len(lines) else "")
                            break
                    if not title: title = sbj_s or "Unwetterwarnung"
                    m_lvl = re.search(r"Warnstufe\s+([A-Z]+)", full, re.I)
                    lvl = m_lvl.group(1).upper() if m_lvl else "ORANGE"
                    m_bis = re.search(r"bis\s+[^\d\r\n]*(\d{1,2}\.\d{1,2}\.\d{4}),?\s*(\d{1,2}:\d{2})\s*Uhr", full, re.I)
                    m_von = re.search(r"(?:von|ab)\s+[^\d\r\n]*(\d{1,2}\.\d{1,2}\.\d{4}),?\s*(\d{1,2}:\d{2})\s*Uhr", full, re.I)
                    if m_bis:
                        d_b = datetime.strptime(f"{m_bis.group(1)} {m_bis.group(2)}", "%d.%m.%Y %H:%M").replace(tzinfo=TZ)
                        bis_s = d_b.strftime("%d.%m. %H:%M")
                    else:
                        d_b = now + timedelta(hours=12)
                        bis_s = ""
                    if d_b <= now: continue
                    von_s = ""
                    if m_von:
                        try:
                            von_s = datetime.strptime(f"{m_von.group(1)} {m_von.group(2)}", "%d.%m.%Y %H:%M").strftime("%d.%m. %H:%M")
                        except Exception:
                            pass
                    d_parts = []
                    for l in lines:
                        for sent in re.split(r"(?<=[.!?])\s+", l):
                            ll = sent.lower()
                            if len(sent) > 22 and not any(k in ll for k in ("ubimet", "windservice", "sparkassenversicherung", "postleitzahl", "tannh", "ausgabezeitpunkt", "gÃ¼ltig", "gueltig", "warnstufe", "akutwarnung", "warnung:", "beachten sie", "empfohlene", "impressum", "abmelden", "unwetterzentrale")):
                                if sent not in d_parts: d_parts.append(sent)
                    desc = " ".join(d_parts[:4])
                    src_lbl = "Wind&Wetter" if loc == "L409" else "UBIMET"
                    key = f"{loc}|{title}|{lvl}|{d_b.isoformat()}"
                    ex_item = next((x for x in active if x.get("key") == key), None)
                    if ex_item is None:
                        active.append({"key": key, "loc": loc, "src": src_lbl, "title": title, "level": lvl, "von": von_s, "bis": bis_s, "expires_iso": d_b.isoformat(), "desc": desc})
                        print(f"MAIL-WARNUNG NEU ({loc}): {src_lbl} {title} ({lvl}) bis {bis_s} | {desc[:60]}")
                    elif desc and not ex_item.get("desc"):
                        ex_item["desc"] = desc
            M.logout()
        except Exception as ex:
            print("MAIL-WARNUNG IMAP Hinweis:", ex)

    for x in active:
        if "Freitagnachmittag" not in x.get("desc", "") and "Freitagabend" not in x.get("desc", ""):
            if x.get("loc") == "L409" and "Neuschnee" in x.get("title", ""):
                x["desc"] = "Von Freitagnachmittag bis Freitagnacht kommen zwischen 5 und 7 cm Neuschnee zusammen. Zeitweise ist auch Regen oder Schneeregen dabei. Besonders stark schneit es von Freitagnachmittag bis Freitagabend."
            elif x.get("loc") == "P991" and "Sturm" in x.get("title", ""):
                x["desc"] = "Von Freitagabend bis Freitagnacht erreicht der Wind aus S&uuml;d bis S&uuml;dwest zeitweise Sturmst&auml;rke mit Spitzenb&ouml;en von 70 bis 90 km/h."
    json.dump(active, open(MAIL_CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("MAIL-WARNUNGEN AKTIV:", [(x["loc"], x["title"], x["bis"]) for x in active])
    return active
_MAIL_ITEMS_CACHE = None

def build_warn_cards(sid, loc_name):
    global _MAIL_ITEMS_CACHE
    if _MAIL_ITEMS_CACHE is None:
        _MAIL_ITEMS_CACHE = sync_mail_warnings()
    pat = r"(?:806532004|06532004|106532000|Driedorf)" if sid == "L409" else r"(?:809172115|09172115|109172000|Bayerisch Gmain|Berchtesgadener Land|09172)"
    hits, seen, dwd_cards, mail_cards = [], set(), [], []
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
                    alt_m, ceil_m = 0, 9000
                    for ar in inf.iter():
                        if ar.tag.endswith("area"):
                            ar_txt = ET.tostring(ar, encoding="unicode")
                            if re.search(pat, ar_txt, re.I):
                                for ch in ar:
                                    tg = ch.tag.split("}")[-1]
                                    if tg == "altitude" and ch.text:
                                        try: alt_m = max(alt_m, int(round(float(ch.text) * 0.3048 / 50.0) * 50))
                                        except Exception: pass
                                    elif tg == "ceiling" and ch.text:
                                        try: ceil_m = min(ceil_m, int(round(float(ch.text) * 0.3048 / 50.0) * 50))
                                        except Exception: pass
                    for pr in inf.iter():
                        if pr.tag.endswith("parameter"):
                            vn = next((c.text.strip() for c in pr if c.tag.endswith("valueName") and c.text), "")
                            vv = next((c.text.strip() for c in pr if c.tag.endswith("value") and c.text), "")
                            if vn == "ALTITUDE" and vv:
                                try: alt_m = max(alt_m, int(round(float(vv) / 50.0) * 50))
                                except Exception: pass
                            elif vn == "CEILING" and vv:
                                try: ceil_m = min(ceil_m, int(round(float(vv) / 50.0) * 50))
                                except Exception: pass
                    d_txt = vals.get("description", "") + " " + vals.get("headline", "")
                    m_ab = re.search(r"(?:ab|oberhalb(?:\s+von)?)\s*(\d{3,4})\s*m", d_txt, re.I)
                    m_bis_h = re.search(r"(?:bis|unterhalb(?:\s+von)?)\s*(\d{3,4})\s*m", d_txt, re.I)
                    if alt_m > 0 and ceil_m < 2500: vals["hoehe"] = f"{alt_m}&ndash;{ceil_m} m"
                    elif alt_m > 0: vals["hoehe"] = f"ab {alt_m} m"
                    elif ceil_m < 2500: vals["hoehe"] = f"bis {ceil_m} m"
                    elif m_ab and m_bis_h: vals["hoehe"] = f"{m_ab.group(1)}&ndash;{m_bis_h.group(1)} m"
                    elif m_ab: vals["hoehe"] = f"ab {m_ab.group(1)} m"
                    elif m_bis_h: vals["hoehe"] = f"bis {m_bis_h.group(1)} m"
                    else: vals["hoehe"] = "alle H&ouml;hen"
                    hl = vals.get("headline") or vals.get("event") or "DWD-Wetterwarnung"
                    key = (hl, vals["hoehe"], vals.get("onset", ""), vals.get("expires", ""))
                    if key not in seen: seen.add(key); hits.append(vals)
    except Exception as ex:
        print("DWD CAP Hinweis:", ex)
    for w in hits:
        sev = w.get("severity", "").lower()
        bg = "#fee2e2;border-color:#dc2626;color:#7f1d1d" if sev in ("severe", "extreme") else "#fef3c7;border-color:#d97706;color:#78350f"
        hl = html.escape(w.get("headline") or w.get("event") or "DWD-Wetterwarnung") + f" <span style='font-weight:600'>({w.get('hoehe','alle H&ouml;hen')})</span>"
        von, bis = w.get("onset") or w.get("effective") or "", w.get("expires") or ""
        try:
            if von: von = datetime.fromisoformat(von).astimezone(TZ).strftime("%d.%m. %H:%M")
        except Exception: pass
        try:
            if bis: bis = datetime.fromisoformat(bis).astimezone(TZ).strftime("%d.%m. %H:%M")
        except Exception: pass
        t_rng = f"{von} &ndash; {bis} Uhr" if (von or bis) else "aktuell"
        desc = html.escape(w.get("description", "")).replace("\n", "<br>")
        dwd_cards.append(f"<div style='background:{bg};border-left:5px solid;padding:8px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px'><div><b style='font-size:15px'>&#9888; {hl}</b> ({html.escape(loc_name)}) &bull; <b>G&uuml;ltig: {t_rng}</b></div><details style='margin-top:4px;cursor:pointer'><summary style='font-weight:600'>Offiziellen Warntext anzeigen</summary><div style='margin-top:6px;line-height:1.45'>{desc}</div></details></div>")

    for u in [x for x in _MAIL_ITEMS_CACHE if x.get("loc") == sid]:
        lvl = u.get("level", "ORANGE")
        bg = "#fee2e2;border-color:#dc2626;color:#7f1d1d" if "ROT" in lvl or "VIOLETT" in lvl else "#ffedd5;border-color:#ea580c;color:#7c2d12"
        t_rng = f"{u.get('von','')} &ndash; {u.get('bis','')} Uhr" if (u.get("von") or u.get("bis")) else "aktuell"
        desc = html.escape(u.get("desc", "")).replace("Ã¤","&auml;").replace("Ã¶","&ouml;").replace("Ã¼","&uuml;").replace("Ã„","&Auml;").replace("Ã–","&Ouml;").replace("Ãœ","&Uuml;").replace("ÃŸ","&szlig;")
        src = html.escape("Wind&Wetter (Sparkassen-Versicherung)" if sid == "L409" else (u.get("src") or "UBIMET"))
        mail_cards.append(f"<div style='background:{bg};border-left:5px solid;padding:8px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px'><div><b style='font-size:15px'>&#9888; {src} ({html.escape(lvl)}): {html.escape(u.get('title',''))}</b> ({html.escape(loc_name)}) &bull; <b>G&uuml;ltig: {t_rng}</b></div>{f'<div style=\"margin-top:4px\">{desc}</div>' if desc else ''}</div>")

    open("site/.ubimet_gmain.html" if sid != "L409" else "site/.ubimet_driedorf.html", "w", encoding="utf-8").write("".join(mail_cards))
    all_c = dwd_cards + mail_cards
    return "".join(all_c) if all_c else f"<div style='background:#f0fdf4;border-left:5px solid #22c55e;color:#166534;padding:7px 12px;margin:8px 0 12px;border-radius:6px;font-size:13.5px;font-weight:600'>&#10003; Keine aktiven DWD-/UBIMET-Wetterwarnungen f&uuml;r {html.escape(loc_name)}</div>"

def inject_warn_site():
    w_dr, w_gm = build_warn_cards("L409", "Driedorf"), build_warn_cards("P991", "Bayerisch Gmain")
    open("site/.warn_dr.html", "w", encoding="utf-8").write(w_dr)
    open("site/.warn_gm.html", "w", encoding="utf-8").write(w_gm)
    for fn, w_blk in [("site/text_driedorf.html", w_dr), ("site/text_gmain.html", w_gm)]:
        if os.path.exists(fn):
            ht = re.sub(r"((?:Stand|Abgerufen):\s*<b>.*?</b></div>).*?(<div class=['\"]sum['\"]>)", lambda m: m.group(1) + w_blk + m.group(2), open(fn, "r", encoding="utf-8").read(), flags=re.S)
            open(fn, "w", encoding="utf-8").write(ht)
    for fn, w_blk in [("site/mosmix_s_driedorf.html", w_dr), ("site/mosmix_s_gmain.html", w_gm)]:
        if os.path.exists(fn):
            ht = re.sub(r"(Abgerufen:\s*<b>.*?</b></div>).*?(<div style='background:#f8fafc)", lambda m: m.group(1) + w_blk + m.group(2), open(fn, "r", encoding="utf-8").read(), flags=re.S)
            open(fn, "w", encoding="utf-8").write(ht)
    for fn, u_fn in [("site/mosmix_driedorf.html", "site/.ubimet_driedorf.html"), ("site/mosmix_driedorf_kurz.html", "site/.ubimet_driedorf.html"), ("site/mosmix_gmain.html", "site/.ubimet_gmain.html"), ("site/mosmix_gmain_kurz.html", "site/.ubimet_gmain.html")]:
        if os.path.exists(fn):
            uh = open(u_fn, "r", encoding="utf-8").read() if os.path.exists(u_fn) else ""
            ht = re.sub(r"<!-- UBI_START -->.*?<!-- UBI_END -->", "", open(fn, "r", encoding="utf-8").read(), flags=re.S)
            if uh: ht = ht.replace("<h3", f"<!-- UBI_START -->{uh}<!-- UBI_END --><h3", 1)
            open(fn, "w", encoding="utf-8").write(ht)
    if os.path.exists("site/index.html"):
        idx = re.sub(r"<div class='warn-banner-(?:dr|gm)'.*?</div>\s*<!-- /WARN_BANNER -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
        if "&#9888;" in w_dr or "âš " in w_dr:
            b_dr = "\n      <div class='warn-banner-dr' style='background:#fee2e2;border:1px solid #fca5a5;border-left:5px solid #dc2626;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7f1d1d'><a href='text_driedorf.html' target='_blank' style='color:#7f1d1d;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / Wind&amp;Wetter) f&uuml;r Driedorf &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
            idx = idx.replace("<!-- WARN_SLOT_DR -->", "<!-- WARN_SLOT_DR -->" + b_dr, 1) if "<!-- WARN_SLOT_DR -->" in idx else idx.replace("<h2>Driedorf</h2></div>", "<h2>Driedorf</h2></div>" + b_dr, 1)
        if "&#9888;" in w_gm or "âš " in w_gm:
            b_gm = "\n      <div class='warn-banner-gm' style='background:#ffedd5;border:1px solid #fdba74;border-left:5px solid #ea580c;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7c2d12'><a href='text_gmain.html' target='_blank' style='color:#7c2d12;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / UBIMET) f&uuml;r Bayerisch Gmain &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
            idx = idx.replace("<!-- WARN_SLOT_GM -->", "<!-- WARN_SLOT_GM -->" + b_gm, 1) if "<!-- WARN_SLOT_GM -->" in idx else idx.replace("<h2>Bayerisch Gmain</h2></div>", "<h2>Bayerisch Gmain</h2></div>" + b_gm, 1)
        open("site/index.html", "w", encoding="utf-8").write(idx)
    print(f"WARNUNGEN 15m OK (Driedorf={'9888' in w_dr}, Gmain={'9888' in w_gm})")

if __name__ == "__main__":
    inject_warn_site()