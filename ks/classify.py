"""Which archetype builds which building. Fixed here so agents don't compete; a cell override {"arch": "..."} wins."""
from .data import rng
UT = {"garage", "garages", "carport", "shed", "warehouse", "industrial", "hangar", "roof", "guardhouse", "construction", "greenhouse", "static_caravan", "toilets", "parking", "abandoned", "annexe"}
PU = {"hospital", "school", "kindergarten", "church", "chapel", "temple", "government", "civic", "public", "university", "college", "clinic", "sports_centre", "sports_hall", "stadium"}
RE = {"retail", "kiosk", "supermarket", "restaurant", "bus_station"}
# Sofia's building register (b.cad): use code -> archetype. 100 one-family house, 110/120/190 flats, 180/470 outbuildings and garages, 2xx public and shops, 3xx offices, 4xx industry
USE = {**{u: "utility" for u in (180, 320, 400, 410, 420, 430, 440, 450, 460, 470, 480)}, **{u: "retail" for u in (200, 210, 220)}, **{u: "public" for u in (230, 240, 250, 260, 280, 290, 340)}, **{u: "office" for u in (160, 270, 300, 330, 360)}}
def arch(b):
    k, c = b["kind"], b.get("cad") or {}
    if c and k not in UT and k not in PU and k not in RE and k not in ("office", "hotel", "commercial", "house", "detached", "semidetached_house", "bungalow"):
        a = _register(b, k, c)
        if a: return a
    return _shape(b)
def _register(b, k, c):
    L, A, (l, w), u, y, r = b["levels"], b["area"], b["box"], c.get("use"), c.get("year") or b.get("year_est"), rng(b["id"], "cls").random(); n = (b["name"] or "").lower()
    if c.get("series"): return "tower" if L >= 10 and l < 2.3 * w else "panel"
    if any(t in n for t in ("училище", "градина", "храм", "болница", "църква", "колеж", "стадион")) and L < 9: return "public"
    if u in USE: return "utility" if u == 200 and A < 12 else "retail" if u in (210, 220) and A < 900 else USE[u]
    if u == 490: return "retail" if L <= 2 else None
    if u not in (100, 110, 120, 130, 150, 190): return None
    if L <= 3 and A < 320 or u == 100 and L <= 3: return "house" if A >= 22 else "utility"
    new = y and y >= 1993
    if L >= 12 or L >= 9 and l < 2.3 * w and not new: return "tower"
    if not new and (y is None or y >= 1960) and L >= 6 and 8.5 < w < 17 and l > 26 and len(b["ring"]) < 22: return "panel"
    return "modern" if new else "brick" if y else None
def _shape(b):
    k, L, A, (l, w), n = b["kind"], b["levels"], b["area"], b["box"], (b["name"] or "").lower(); r = rng(b["id"], "cls").random(); free = all(e["party"] < .5 for e in b["edges"]); shape = (b["roof"] or {}).get("shape")
    if k in UT: return "utility"
    if k in PU or any(t in n for t in ("училище", "градина", "храм", "болница", "сбал", "дкц", "църква", "колеж", "стадион", "клиника")): return "public"
    if k in RE or k == "commercial" and L <= 2: return "retail"
    if k in ("office", "hotel", "commercial"): return "office"
    if k == "service": return "utility" if A < 500 else "retail"
    if k in ("house", "detached", "semidetached_house", "bungalow") and L <= 5: return "house"      # "house" with 6 floors or more is a block of flats
    if k != "apartments":
        if A < 40 and L <= 2: return "utility"
        if L <= 2 and A > 420: return "utility" if r < .5 else "retail"
        if L <= 3 and A < 280: return "house"
        if n and A > 350 and k == "yes": return "office"
    if L <= 2 and A < 260: return "house"
    if L >= 12 or L >= 9 and l < 2.3 * w: return "tower"
    if 8.5 < w < 17 and l > 24 and L >= 7 or free and 9 < w < 15 and l > 45 and L >= 4 or L == 8 and len(b["ring"]) < 14: return "panel"
    if shape in ("gabled", "hipped"): return "brick"
    if shape == "mansard" or L >= 8: return "modern"
    y = b.get("year_est")
    if y: return "modern" if y >= 1993 else "brick"
    return "brick" if r < (.45 if free else .6) else "modern"
