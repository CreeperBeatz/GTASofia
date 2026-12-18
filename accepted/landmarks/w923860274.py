"""Оливс Сити Хотел (Olives City Hotel), Проф. Христо Вакарелски 1А, Sofia (Dianabad).

A seven-storey city hotel (25.4 m to the eaves, 3.6 m storeys) in the data's
parallelogram block: two long facades of ~30 m free to the street (north-west,
Проф. Христо Вакарелски) and the yard, two short gable ends touching the neighbours
(data party = 1.0 - plain walls there, no openings). Clean modern hotel: light
warm-grey plaster, a stone plinth, thin slab bands at every floor line and a light
cornice under the parapet; a regular grid of 1.9 x 1.95 m punched windows (sill
+0.95 m) in dark frames - no balconies, central air, so no AC units either.

The street facade (edge 3) carries everything: the MAIN hotel entrance at data
"at" 8.04 - all-glass doors under a slim steel canopy with the name plate
"OLIVES CITY HOTEL" in off-white stroke lettering on a dark plate right above it -
and the ground-floor restaurant "Yamas" (data POI at 25.09, door at 25.43): a
full-width dark shop window with mullions, a glass door and its own fascia board
reading "YAMAS". Window bays the entrance, the canopy and the restaurant would
cover are skipped. Flat roof, 50 cm parapet, roof plant.

Params: wall_color, roof_color, height."""
import math
from shapely.geometry import Polygon
from ks import Wall, Opening
from arch.utility import _ccw, _tint, _Shim
from parts.windows import window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#d8d2c4"          # light warm grey plaster, modern hotel
PLINTH = "#8f8a80"        # stone base
BAND = "#c9c4b6"          # thin slab bands
CORNICE = "#e4ded0"
SIGN_BG = "#37474f"       # dark slate plate
SIGN_TX = "#e9e6da"
REST_BG = "#37474f"
ROOF = "#7d7a72"
APRON = "#9b968b"

GH = 3.8                  # ground-floor height
UH = 3.6                  # upper storey: 3.8 + 6 * 3.6 = 25.4 m (data height)
FLOORS = 7
SILL = 0.95
WW, WH = 1.9, 1.95
SIGN_H = 0.50             # letter cap height of "OLIVES CITY HOTEL"
SIGN_V = 2.78             # plate bottom above the ground floor, over the canopy
NAME = "OLIVES CITY HOTEL"
REST = "YAMAS"


# ------------------------------------------------------------------ stroke lettering
# Latin stencil hand in units of the cap height (same hand as the UTP plate next door).
GLYPHS = {
    "A": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "C": [((.52, .93), (.06, .93)), ((.06, .93), (.06, 0)), ((.06, 0), (.52, 0))],
    "E": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "H": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "I": [((.14, 0), (.14, .93))],
    "L": [((0, 0), (0, .93)), ((0, 0), (.5, 0))],
    "M": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .38)), ((.33, .38), (.66, .93))],
    "O": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "S": [((.06, .93), (.52, .93)), ((.06, .93), (.06, .52)), ((.06, .52), (.52, .52)),
          ((.52, .52), (.52, 0)), ((.52, 0), (.06, 0))],
    "T": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "V": [((0, .93), (.29, 0)), ((.58, .93), (.29, 0))],
    "Y": [((0, .93), (.29, .46)), ((.58, .93), (.29, .46)), ((.29, .46), (.29, 0))],
}
ADV = .74
NARROW = {"I": .45}


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the plane of wall w, from a to b (u, v metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


def name_plate(m, w, uc, v, text, bg, fg, h):
    """One-line plate standing 10 cm off the wall, lettering 2.5 cm in front of it."""
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .28
    m.block("plastic", w, u0, v, tw + .56, .93 * h + .36, .02, .10, bg)
    sign_text(m, w, uc - tw / 2, v + .18, h, text, fg, .125)
    return u0, u0 + tw + .56


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + float(P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                       # ground line in wall coords
    n_ring = len(R)
    E = {e["i"]: e for e in b.get("edges") or []}

    if lod == 2:
        m.prism("flat", R, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    # ---- the street facade: the edge that has the entrance records and faces a road
    street_i, ent_u = None, None
    for rec in b.get("entrances") or []:
        i = rec.get("edge")
        if i is None or not (0 <= i < n_ring):
            continue
        e = E.get(i) or {}
        if e.get("party", 0) > .5:
            continue
        L = math.dist(R[i], R[(i + 1) % n_ring])
        if street_i is None and rec.get("kind") != "restaurant":
            street_i = i
    if street_i is None:                                  # no records: longest free edge
        free = [e for e in E.values() if e.get("party", 0) < .5] or list(E.values())
        street_i = max(free, key=lambda e: e["len"])["i"]
    # entrance positions on the street wall, and the restaurant zone around its POI
    ents = sorted(rec["at"] for rec in (b.get("entrances") or [])
                  if rec.get("edge") == street_i and rec.get("at"))
    pois = [p for p in (b.get("pois") or []) if p.get("edge") == street_i]
    rest, rest_door = None, None
    if pois:
        c = min(p["at"] for p in pois)
        L = math.dist(R[street_i], R[(street_i + 1) % n_ring])
        rest = (max(.5, c - 4.6), min(L - .3, c + 4.8))
        # the entrance inside the zone is the restaurant door, not the hotel one
        inside = [u for u in ents if rest[0] - .5 <= u <= rest[1] + .5]
        rest_door = inside[0] if inside else (rest[0] + rest[1]) / 2
        ents = [u for u in ents if u not in inside]
    ent_u = ents[0] if ents else None

    for i in range(n_ring):
        w = Wall(R[i], R[(i + 1) % n_ring], z0, z1)
        e = E.get(i) or {}
        if w.L < 1.2:
            m.wall("plaster", w, color=_tint(wc, .96))
            continue
        if e.get("party", 0) > .5:                        # gable ends: neighbours touch
            m.wall("plaster", w, color=_tint(wc, .93))
            continue
        street = (i == street_i)
        n = max(1, round(w.L / 3.2))
        s = w.L / n
        ww = min(WW, s - .7)
        ops, wins = [], []
        if ww >= .9:
            for f in range(FLOORS):
                wwf = 2.3 if f == 0 else ww           # ground floor: wider, taller openings
                vvg = v0 + (.75 if f == 0 else GH + (f - 1) * UH + SILL)
                whg = 2.55 if f == 0 else WH
                for k in range(n):
                    u = k * s + (s - wwf) / 2
                    c = u + wwf / 2
                    if street and f == 0:
                        if ent_u is not None and abs(c - ent_u) < 2.55:
                            continue                      # doorway + canopy
                        if rest and rest[0] - .3 <= c <= rest[1] + .3:
                            continue                      # restaurant front
                    if street and f == 1 and rest and rest[0] - .3 <= c <= rest[1] + .3:
                        continue                          # nothing above the restaurant fascia
                    wins.append((u, vvg, wwf, whg))
                    if lod == 0:
                        ops.append(Opening(u, vvg, wwf, whg, .16))
        m.wall("plaster", w, ops if lod == 0 else (), wc)
        if lod == 0:
            for (u, vv, wh2, wh) in wins:
                st = "dark" if r.random() < .82 else r.choice(["white", "brown"])
                window(m, w, u, vv, wh2, wh, 0, st, r, sill=r.random() < .6,
                       blind=r.random() < .16 and r.uniform(.12, .5))
        elif lod == 1:
            for (u, vv, wh2, wh) in wins:
                m.panel("glass", w, u, vv, wh2, wh, .02, GLASS)
        if lod:
            # plinth (kept clear of the doorways), slab bands, cornice
            segs, prev = [], 0.0
            if street and ent_u is not None:
                segs = [(0.0, ent_u - 2.0)] if ent_u - 2.0 > .3 else []
                prev = ent_u + 2.0
            if rest:
                segs = [(a, bb) for (a, bb) in segs if bb <= rest[0]]
                prev = max(prev, rest[0])
            if prev < w.L - .1:
                segs.append((prev, w.L))
            for (a, bb) in segs:
                if bb - a > .3:
                    m.block("stone", w, a, 0, bb - a, v0 + .5, 0, .045, PLINTH)
            for f in range(1, FLOORS):
                m.block("concrete", w, 0, v0 + GH + (f - 1) * UH - .10, w.L, .14, 0, .04, BAND)
            m.block("plaster", w, 0, w.H - .55, w.L, .30, 0, .07, CORNICE)

    # ---- street-facade ground floor: hotel entrance + restaurant
    if street_i is not None:
        w = Wall(R[street_i], R[(street_i + 1) % n_ring], z0, z1)
        if ent_u is not None and w.L > 6:
            entrance(m, w, ent_u, v0, lod, "modern", r)
            if lod <= 1:
                name_plate(m, w, min(max(ent_u, 3.6), w.L - 3.6), v0 + SIGN_V,
                           NAME, SIGN_BG, SIGN_TX, SIGN_H)
        if rest:
            restaurant_front(m, w, rest[0], rest[1], v0, GH, lod, r, rest_door)

    # ---- apron + flat roof
    if lod == 0:
        m.drape("concrete", Polygon(R, holes).buffer(.7), .13, 2.0, APRON)
    flat_roof(m, _Shim(R, holes, rc), z1, lod, r, parapet=.5, color=rc, details=True)


def restaurant_front(m, w, u0, u1, v0, gh, lod, r, door_u):
    """Ground-floor restaurant: dark shop window with mullions, glass door, fascia
    board with the real name in stroke lettering. The door sits where the data puts
    the entrance record (inside the zone)."""
    W = u1 - u0
    if W < 2.0:
        return
    door_u = min(max(door_u, u0 + 1.0), u1 - 1.0)
    if lod == 0:
        m.panel("flat", w, u0, v0 + .05, W, gh - .80, .02, "#33363a")     # dark interior
        gz, ght = v0 + .18, gh - 1.12
        m.panel("glass_shop", w, u0 + .14, gz, W - .28, ght, .06, "#66757e")
        nb = max(2, round(W / 1.7))
        for k in range(1, nb):
            m.panel("metal", w, u0 + k * W / nb - .045, gz, .09, ght, .08, "#4c5054")
        m.block("metal", w, u0, gz + ght, W, .08, .02, .10, "#4c5054")     # head rail
        # glass door
        m.panel("glass", w, door_u - .55, v0 + .06, 1.1, 2.16, .10, "#39434b")
        for du in (door_u - .62, door_u + .55):
            m.block("metal_dark", w, du, v0, .07, 2.30, .06, .14, "#43474c")
        m.block("metal_dark", w, door_u - .62, v0 + 2.23, 1.24, .07, .06, .14, "#43474c")
        m.block("metal_dark", w, door_u - .10, v0 + .95, .05, .55, .10, .16, "#7d8286")   # handle
    else:
        m.panel("glass_shop", w, u0 + .14, v0 + .18, W - .28, gh - 1.12, .04, "#5d6c75")
    # fascia board with the name, at every lod < 2
    fh = .80
    fb = v0 + gh - .22 - fh
    m.block("plastic", w, u0 - .08, fb, W + .16, fh, .02, .16, REST_BG)
    if lod <= 1:
        h = .38
        tw = _text_width(REST, h)
        sign_text(m, w, (u0 + u1) / 2 - tw / 2, fb + (fh - .93 * h) / 2, h, REST, SIGN_TX, .185)