"""Shop fronts: aluminium glazing grid with a glass door, base panel, fascia light-box
sign, projecting sign, striped awning, roller shutter (sometimes closed), posters on
the glass, 1-2 steps and an outdoor AC unit. Texts go on the 'sign' material with
uv = signs.sign_uv(...); the sign quad is about 4:1 until the sign atlas arrives.

Sign graphics come from the sign atlas (gen/signs.py): the key is the POI kind,
else the shop name (when it resolves to a real sign word), else a curated mix of
generic cells (RETAIL), and the fascia board takes the cell's own background
colour so board + sign read as one light-box. Window posters use the atlas
square cells.

lod 0: full detail. lod 1: the same two cheap panels as before (glass + fascia).
lod 2: nothing.
"""
import signs
from signs import sign_uv

POST = .07           # aluminium mullion / rail width
FB = .085            # frame depth (how far the frame sticks out past the glass)
GL = .035            # glass plane, in front of the wall
PN = .055            # base panel plane
FN0, FN1 = .02, .26  # fascia board: from / to, outwards

FRAMES = ["#3c4043", "#565a5e", "#6b675f", "#4a4e52", "#5d6165", "#77716a"]
GLASS_DOOR = "#3e4e57"
GLOSSES = ("#46565f", "#3e4e57", "#4a5a62")        # dark reflective shop glass
BASES = ["#8f9294", "#33363a", "#9aa0a2", "#6d7073"]
AWS = [("#8f2f2a", "#e6dfcf"), ("#2e5f8a", "#e6dfcf"), ("#3f6d3f", "#e6dfcf"),
       ("#7a4a2c", "#e6dfcf"), ("#8a6a2a", "#e6dfcf"), ("#5a5f63", "#dcd8cc")]

# muted-but-bright board colours, only when a key resolves to a square atlas cell
BOARDS = ["#2f6bb0", "#7a4a2c", "#3a5aa0", "#c04a2e", "#3f7d3a", "#c07828"]
POSTER_CELLS = ("poster_sale", "poster_concert", "poster_loto", "notice", "hours")


# Ground-floor kinds the atlas KIND_MAP does not know; mapped here to a word
# that resolves to a real fascia cell, so these shops stop being generic.
KIND_EXTRA = {
    "computer": "КОМПЮТРИ", "electronics": "КОМПЮТРИ", "electrical": "КОМПЮТРИ", "tv": "КОМПЮТРИ",
    "mobile_phone": "МОБИЛНИ ТЕЛЕФОНИ", "telephone": "МОБИЛНИ ТЕЛЕФОНИ",
    "copyshop": "КАНЦЕЛАРСКИ", "dry_cleaning": "ПЕРАЛНЯ",
    "hvac": "РЕМОНТ", "language_school": "УЧИЛИЩЕ", "childcare": "УЧИЛИЩЕ",
    "flooring": "СТРОИТЕЛНИ МАТЕРИАЛИ", "bathroom_furnishing": "МЕБЕЛ",
    "kitchen": "МЕБЕЛ",
    "tattoo": "КРАСОТА", "piercing": "КРАСОТА",
}

# Anonymous shops (no kind, no name): a curated slice of the atlas, so a street
# gets its usual mix of Cyrillic light-boxes instead of one repeated cell.
RETAIL = ["магазин", "магазин 24/7", "хлебарница", "кафе", "бар", "дрогерия",
          "бутик", "хранителни стоки", "фризьор", "козметика", "цветя", "пекарна"]


# ---- small colour helpers (hex in, hex out) ------------------------------
def _hx(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

def _hex(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(x)))) for x in t)

def _mix(c1, c2, t):
    return _hex(tuple(x + (y - x) * t for x, y in zip(_hx(c1), _hx(c2))))

def _mul(c, f):
    return _hex(tuple(x * f for x in _hx(c)))

def _suv(key):
    """sign_uv that never explodes: None when the atlas has no cell for key."""
    try:
        return sign_uv(key)
    except Exception:
        return None

_KCACHE = {}
_GEN = None
def _cell(key):
    c = _KCACHE.get(key)
    if c is None:
        c = signs.resolve(key)
        _KCACHE[key] = c
    return c

def _generic_cells():
    global _GEN
    if _GEN is None:
        _GEN = {signs.TEXT_CELL["магазин"], signs.TEXT_CELL["магазин 24/7"]}
    return _GEN

def _key(kind, name, pick):
    """Atlas key: the POI kind, else a name that resolves to a real sign (a shop
    word inside it, or KIND_EXTRA), else a curated generic pick. Returns a cell
    name ("f00"...) when one resolved, else whatever pick(RETAIL) gives."""
    for k in (kind, name):
        if not k:
            continue
        kk = KIND_EXTRA.get(str(k).split("=")[-1].lower(), k)
        c = _cell(kk)
        if c[0] == "f" and c[1:].isdigit() and c not in _generic_cells():
            return c
    return pick(RETAIL)


def _board(key, pick):
    """Board colour = the atlas cell's own background, so the fascia reads as one
    light-box; a muted bright colour when the key resolves to a square cell."""
    cell = signs.resolve(key)
    if cell[0] == "f" and cell[1:].isdigit():
        return signs.FASCIAS[int(cell[1:])][2]
    return pick(BOARDS)


def _strip(m, w, u, v, wd, h, n0, n1, color, bot=False):
    """One aluminium frame member: front face + both sides (6 tris), + bottom (8)."""
    m.quad("metal", w.at(u, v, n1), w.at(u + wd, v, n1), w.at(u + wd, v + h, n1), w.at(u, v + h, n1), color)
    m.quad("metal", w.at(u, v, n0), w.at(u, v, n1), w.at(u, v + h, n1), w.at(u, v + h, n0), color)
    m.quad("metal", w.at(u + wd, v, n1), w.at(u + wd, v, n0), w.at(u + wd, v + h, n0), w.at(u + wd, v + h, n1), color)
    if bot: m.quad("metal", w.at(u, v, n0), w.at(u + wd, v, n0), w.at(u + wd, v, n1), w.at(u, v, n1), color)


def _shutter(m, w, u0, u1, v0, v1, col):
    """Closed roller shutter: a field of horizontal slats tinted from the shop's
    own fascia colour (never a bare white slab), a dark protruding bottom rail
    and metal side guides. Slat bodies sit at one plane, groove lines recessed
    2.4 cm behind them, so no two surfaces share a plane."""
    W = u1 - u0
    body = _mul(_mix(col, "#9aa0a4", .5), .95)       # dusty, faded metal
    groove = _mul(body, .5)
    n1 = GL + .03                                    # slat faces, proud of the glass line
    if v1 - v0 < .8:                                 # too short for slats: one plain panel
        m.panel("metal", w, u0, v0, W, v1 - v0, n1, body)
    else:
        vr = v0 + .11                                # top of the bottom rail
        ns = max(1, round((v1 - vr) / .26))          # slat cycle ~26 cm
        ch = (v1 - vr) / ns
        for i in range(ns):
            a = vr + i * ch
            f = .82 if i == ns - 1 else .91 if i == ns - 2 else (1. if i % 2 else .96)
            m.panel("metal", w, u0, a, W, ch - .045, n1, _mul(body, f))
            m.panel("metal", w, u0, a + ch - .045, W, .045, GL + .006, groove)
        m.block("metal", w, u0 - .02, v0, W + .04, .11, GL, n1 + .022, _mul(body, .7))
    for gu in (u0 - .05, u1):                        # side guide rails
        m.block("metal_dark", w, gu, v0, .05, v1 - v0, GL - .01, n1 + .01, "#43464a")


def shopfront(m, w, u0, u1, v0, h, lod=0, r=None, name=None, kind=None):
    W = u1 - u0
    if W < 1.2 or h < 1.4: return
    if lod:
        if lod == 2: return
        col = _board(_key(kind, name, lambda L: L[0]), lambda L: L[0])
        m.panel("glass_shop", w, u0 + .1, v0 + .1, W - .2, h - .8, .03, "#6f7f88")
        m.block("plastic", w, u0, v0 + h - .65, W, .55, .02, .16, col)
        return
    r = r or _R()
    pick = lambda L: L[r.randrange(len(L))]
    frame = pick(FRAMES)
    skey = _key(kind, name, pick)
    col = _board(skey, pick)
    sh = min(.72, max(.40, h * .20))                 # sign height, 4:1 atlas cell
    fh2 = sh + .14                                   # fascia board around the sign
    ft = v0 + h - .14 - fh2                          # fascia bottom, .14 shadow gap above
    box = r.random() < .45                           # roller shutter box
    shut = box and r.random() < .4                   # ... and down
    base = 0. if r.random() < .35 else (.35 if r.random() < .5 else .55)
    gt = ft - (.32 if box else .02)                  # glass top
    if v0 + base + 2.15 > gt: base = 0.              # keep a real door height
    gb = v0 + base                                   # glass bottom
    gz = gt - gb
    glo = pick(GLOSSES)                              # per-shop glass tint

    # bays and the glass door
    n = max(1, round(W / 1.45)); bw = W / n
    db = n // 2 if n > 1 else (0 if bw > 1.7 else -1)
    dw = min(1.1, max(.9, bw - .25))
    du = u0 + db * bw + (bw - dw) / 2 if db >= 0 else 0
    vdh = gb + min(2.05, gz - .15)                   # transom line over the door
    rail = gz > 1.35 and W >= 3.2

    if shut:
        _shutter(m, w, u0, u1, v0 + .02, gt - .02, col)
    else:
        for k in range(n):
            bu0, bu1 = u0 + k * bw, u0 + (k + 1) * bw
            if k == db:
                lw, rw = du - bu0, bu1 - (du + dw)
                if lw >= .22: m.panel("glass_shop", w, bu0, gb, lw, gz, GL, glo)
                elif rw >= .22: m.panel("glass_shop", w, du + dw, gb, rw, gz, GL, glo)
                if lw >= .22 or rw >= .22:
                    jh = vdh - gb if rail else gz
                    if lw >= .22: _strip(m, w, du - POST, gb, POST, jh, GL, GL + FB, frame)
                    if rw >= .22: _strip(m, w, du + dw, gb, POST, jh, GL, GL + FB, frame)
                else: m.panel("glass_shop", w, bu0, gb, bw, gz, GL, GLASS_DOOR)
                _strip(m, w, du + dw - .16, gb + .75, .035, .85, GL + .01, GL + .09, "#c9ccce")
            elif gz > .9:
                m.panel("glass_shop", w, bu0, gb, bw, gz, GL, glo)
        for k in range(n + 1):                       # mullions over the seams (inner: front face only)
            mu = min(max(u0 + k * bw - POST / 2, u0), u1 - POST)
            if 0 < k < n: m.panel("metal", w, mu, gb, POST, gz, GL + FB, frame)
            else: _strip(m, w, mu, gb, POST, gz, GL, GL + FB, frame)
        if rail:                                     # transom rail, slightly proud of the mullions
            m.quad("metal", w.at(u0, vdh, GL + FB + .006), w.at(u1, vdh, GL + FB + .006),
                   w.at(u1, vdh + POST, GL + FB + .006), w.at(u0, vdh + POST, GL + FB + .006), frame)
            m.quad("metal", w.at(u0, vdh, GL), w.at(u1, vdh, GL), w.at(u1, vdh, GL + FB + .006), w.at(u0, vdh, GL + FB + .006), frame)
        if base > .15:
            m.panel("plastic", w, u0, v0, W, base - .02, PN, pick(BASES))
            m.panel("metal", w, u0, gb - POST, W, POST, GL + FB, frame)
        bays = [k for k in range(n) if k != db]
        if bays and r.random() < .55:                # posters on the glass (atlas square cells)
            cell = pick(POSTER_CELLS)
            pk = bays[r.randrange(len(bays))]
            for j in range(2 if len(bays) > 1 and r.random() < .5 else 1):
                pu = u0 + pk * bw + (bw - .46) / 2
                m.quad("sign", w.at(pu, gb + gz * .40, GL + .02), w.at(pu + .46, gb + gz * .40, GL + .02),
                       w.at(pu + .46, gb + gz * .40 + .46, GL + .02), w.at(pu, gb + gz * .40 + .46, GL + .02),
                       uv=sign_uv(cell))
                if j == 0: pk = bays[(bays.index(pk) + 1) % len(bays)]
        if r.random() < .3 and W > 2.2 and not box:  # projecting blade sign
            bu = u0 + .2 if r.random() < .5 else u1 - .26
            bt, bh = ft - .03, .55
            m.block("metal", w, bu, bt - bh, .06, bh, .05, .85, "#3f4245")
            vb, vt = bt - bh + .05, bt - .05
            bsuv = _suv(skey)
            bcol = "#54575b" if bsuv is None else None
            m.quad("sign", w.at(bu - .02, vb, .07), w.at(bu - .02, vb, .83),
                   w.at(bu - .02, vt, .83), w.at(bu - .02, vt, .07), bcol, uv=bsuv)
            m.quad("sign", w.at(bu + .08, vb, .83), w.at(bu + .08, vb, .07),
                   w.at(bu + .08, vt, .07), w.at(bu + .08, vt, .83), bcol, uv=bsuv)
        if r.random() < .22 and gz > 1.3:            # awning
            aw, va = pick(AWS), gt - .03
            vf, vd = va - min(.45, gz * .28), 1.1
            nst = max(4, round(W / .65))
            for i in range(nst):
                a, b2 = u0 + i * W / nst, u0 + (i + 1) * W / nst
                c1 = aw[0] if aw[0] == aw[1] or i % 2 == 0 else aw[1]
                m.quad("fabric", w.at(a, va, .03), w.at(a, vf, vd), w.at(b2, vf, vd), w.at(b2, va, .03), c1)
                m.quad("fabric", w.at(a, vf - .16, vd), w.at(b2, vf - .16, vd), w.at(b2, vf, vd), w.at(a, vf, vd), c1)
        if r.random() < .25:                         # outdoor AC unit standing on the pavement
            pav = v0 - (.32 if v0 > .55 else .16 if v0 > .35 else 0.)
            m.block("plastic", w, u0 + .1, pav, .78, .55, .06, .42, "#d8d6d0")
    if box:
        m.block("metal_dark", w, u0, ft - .3, W, .28, .02, .24, "#4a4d50")
    fb, ft2 = FN0, FN1                               # fascia board, no top face (wall above)
    m.quad("plastic", w.at(u0, ft, ft2), w.at(u1, ft, ft2), w.at(u1, ft + fh2, ft2), w.at(u0, ft + fh2, ft2), col)
    m.quad("plastic", w.at(u0, ft, fb), w.at(u1, ft, fb), w.at(u1, ft, ft2), w.at(u0, ft, ft2), col)
    m.quad("plastic", w.at(u0, ft, fb), w.at(u0, ft, ft2), w.at(u0, ft + fh2, ft2), w.at(u0, ft + fh2, fb), col)
    m.quad("plastic", w.at(u1, ft, ft2), w.at(u1, ft, fb), w.at(u1, ft + fh2, fb), w.at(u1, ft + fh2, ft2), col)
    m.quad("plastic", w.at(u0, ft, ft2 + .012), w.at(u1, ft, ft2 + .012), w.at(u1, ft + .06, ft2 + .012), w.at(u0, ft + .06, ft2 + .012), _mul(col, .72))
    m.quad("plastic", w.at(u0, ft + fh2 - .05, ft2 + .012), w.at(u1, ft + fh2 - .05, ft2 + .012), w.at(u1, ft + fh2, ft2 + .012), w.at(u0, ft + fh2, ft2 + .012), _mix(col, "#e8e6e0", .3))
    sw = min(4 * sh, W - .30)
    if sw > .5:
        su, sv = u0 + (W - sw) / 2, ft + (fh2 - sh) / 2
        suv = _suv(skey)
        if suv:
            m.quad("sign", w.at(su, sv, FN1 + .02), w.at(su + sw, sv, FN1 + .02),
                   w.at(su + sw, sv + sh, FN1 + .02), w.at(su, sv + sh, FN1 + .02), uv=suv)
        else:                                        # no atlas cell: dark unlit light-box, never a white slab
            m.panel("metal", w, su, sv, sw, sh, FN1 + .02, "#54575b")
    if v0 > .35:                                     # 1-2 wide granite steps down to the pavement
        swd = (dw + .9) if db >= 0 else min(W - .4, 2.4)
        su = (du - .45) if db >= 0 else u0 + (W - swd) / 2
        m.block("concrete", w, su, v0 - .16, swd, .16, 0, .34, "#b7b3aa")
        if v0 > .55: m.block("concrete", w, su - .08, v0 - .32, swd + .16, .16, 0, .62, "#aca89f")


class _R:
    """Fallback rng when the caller passed none (deterministic, no global random)."""
    def randrange(self, n): return 0
    def random(self): return .42


def demo(m):
    from ks import Wall, rng
    w = Wall((0, 0), (37, 0), 0, 5.4); m.wall("plaster", w, color="#cfc4ac")
    # seeds 10 and 14 are shops whose roller shutter is down (for visual checks)
    shops = ((None, None, 0), ("shop=bakery", "Беломорчани", 1), ("amenity=pharmacy", "Марешки", 2),
             ("shop=supermarket", None, 3), ("shop=hairdresser", "Фризьорски салон Любим", 4),
             ("shop=vacant", None, 5), (None, None, 10), (None, None, 14))
    for i, (kind, name, seed) in enumerate(shops):
        shopfront(m, w, .3 + i * 5.1, 4.9 + i * 5.1, .9, 3.4, 0, rng("shopdemo", seed), name, kind)