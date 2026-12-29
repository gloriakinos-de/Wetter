import os, re
from datetime import datetime
from zoneinfo import ZoneInfo

os.makedirs("site", exist_ok=True)
BOX_CACHE = "site/.reolink_box.html"
if os.path.exists(BOX_CACHE) and os.path.exists("site/index.html"):
    h = open(BOX_CACHE, "r", encoding="utf-8").read()
    idx = re.sub(r"<div class='reolink-box'.*?</div>\s*<!-- /REOLINK_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<!-- /RING_BOX -->" in idx:
        idx = idx.replace("<!-- /RING_BOX -->", "<!-- /RING_BOX -->\n      " + h, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)