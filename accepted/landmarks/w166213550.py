"""Дом на Москва в София (House of Moscow), Георги С. Раковски 92 / Оборище.

A 1920s eclectic villa (811 m2, 2 levels, data 7.5 m to the eaves) on the corner of
Rakovski and Oborishte (photos w166213550_1..4):
  - pale yellow plaster facade rusticated in horizontal bands, cream trim,
  - rough grey stone plinth ~1 m high, string course between floors, denteled cornice,
  - regular bay rhythm (7 per street facade), tall first-floor windows with wide cream
    surrounds, grilled ground-floor windows,
  - chamfered corner bay with the entrance: dark maroon double door with fanlight,
    stone portal, balcony with stone balusters above, red emblem plaque over it,
  - shallow hipped zinc-grey roof, several red brick chimneys.

Params: wall_color, roof_color, accent."""
import math
from ks import Wall, Opening
from parts.roofs import pitched_roof, Bld
from parts.windows import window

WALL = "#ddd2a0"        # pale sun-faded yellow
WALL_D = "#c9bd8b"      # rustication grooves
TRIM = "#efe9d6"        # cream surrounds / cornices
PLINTH = "#9b9484"      # rough grey-tan stone base
ROOF = "#5b6470"        # zinc-grey
BRICK = "#a35b45"
DOOR = "#5a2c22"        # dark maroon-brown
DOOR_D = "#47221b"
STONE_T = "#b3a88f"     # portal trim
RED = "#8e2f26"         # emblem plaque
GLASS = "#6c7f90"
GLASS_D = "#39424c"

PLINTH_H = 0.95         # stone base height
STR_V0, STR_V1 = 3.45, 3.68      # string course
COR_V0 = 6.95                       # dentil course under the cornice
GROOVE = 0.42              # rustication band spacing
BAY = 4.5               # target bay width


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _arms(ring):
    """Convex parts of an outline, cut through its reflex vertex along the notch edge's line.

    The roof part's lower envelope leaks a notch edge's plane over the far arm of an L-plan (the
    arm's own eave plane is culled as "always higher than the notch plane"), which sinks the roof
    2 m into the wall there. Roofing each convex arm instead gives two hips meeting in a valley."""
    import shapely
    from shapely.geometry import LineString
    parts = [_ccw(ring)]
    for _ in range(4):
        out = []
        for P in parts:
            n = len(P)
            ref = None
            for i in range(n):
                a, b, c = P[(i - 1) % n], P[i], P[(i + 1) % n]
                if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-6:
                    ref = (b, c)
                    break
            if ref is None:
                out.append(P)
                continue
            v, w = ref
            d = (w[0] - v[0], w[1] - v[1])
            l = math.hypot(*d) or 1.0
            d = (d[0] / l, d[1] / l)
            line = LineString([(v[0] - d[0] * 200, v[1] - d[1] * 200),
                               (v[0] + d[0] * 200, v[1] + d[1] * 200)])
            got = [q for q in shapely.get_parts(shapely.split(shapely.Polygon(P), line))
                   if shapely.area(q) > 4]
            if len(got) != 2:
                out.append(P)
                continue
            out += [_ccw(list(q.exterior.coords)[:-1]) for q in got]
        if len(out) == len(parts):
            break
        parts = out
    return parts


def _surround(m, w, u, v, ww, hh, t=.14, out=.05, col=TRIM):
    m.block("plaster", w, u - t, v, t, hh + t, 0, out, col)
    m.block("plaster", w, u + ww, v, t, hh + t, 0, out, col)
    m.block("plaster", w, u - t, v + hh, ww + 2 * t, t, 0, out + .02, col)
    m.block("concrete", w, u - t - .05, v - .10, ww + 2 * t + .10, .10, 0, out + .04, "#b8b2a4")


def _grooves(m, w, v0, v1, col, skips=()):
    """Rustication: thin shaded horizontal strips across the wall. skips: (u0, u1) spans
    (openings) the strips must not cross."""
    segs = [(.04, w.L - .04)]
    for u0, u1 in skips:
        nxt = []
        for a, b in segs:
            if u1 <= a or u0 >= b:
                nxt.append((a, b))
                continue
            if u0 > a:
                nxt.append((a, u0))
            if u1 < b:
                nxt.append((u1, b))
        segs = nxt
    v = v0
    while v < v1 - .08:
        for a, b in segs:
            if b - a > .1:
                m.panel("plaster", w, a, v, b - a, .055, .02, col)
        v += GROOVE


def build(b, m, lod, r, P):
    wall = P.get("wall_color", WALL)
    roof = P.get("roof_color", ROOF)
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    V = lambda h: gv + h
    R = _ccw(b.ring)
    E = {e["i"]: e for e in b.edges}

    # chamfer corner bay between the two street facades (short edge with a road tag)
    pe = None
    for e in b.edges:
        if e["len"] < 4 and e.get("road"):
            pe = e["i"]
    if pe is None:
        pe = min(b.edges, key=lambda e: e["len"])["i"]

    if lod == 2:
        m.prism("flat", R, z0, z1, color=wall)
        m.polygon("flat", R, z1 + .05, color=roof)
        return

    # ---------------------------------------------------------------- walls
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        if w.L < 1.2:
            continue
        cham = (i == pe)
        uc0 = w.L / 2
        ops = []
        if not cham:
            n = max(1, round(w.L / BAY))
            s = w.L / n
            for k in range(n):
                u = (k + .5) * s
                ops.append(Opening(u - .65, V(1.15), 1.30, 1.75, .16))     # ground floor
                ops.append(Opening(u - .675, V(4.35), 1.35, 2.15, .16))    # first floor
        else:
            ops.append(Opening(w.L / 2 - .75, V(.05), 1.5, 2.45, .18))     # door
            ops.append(Opening(w.L / 2 - .75, V(2.55), 1.5, .55, .18))     # fanlight
            ops.append(Opening(w.L / 2 - .55, V(4.55), 1.10, 1.90, .18))   # bay window over the balcony
        m.wall("plaster", w, ops, color=wall)
        if cham:                                                # stone base, interrupted at the portal
            m.panel("stone", w, 0, 0, uc0 - 1.05, gv + PLINTH_H, .04, PLINTH)
            m.panel("stone", w, uc0 + 1.05, 0, w.L - uc0 - 1.05, gv + PLINTH_H, .04, PLINTH)
        else:
            m.panel("stone", w, 0, 0, w.L, gv + PLINTH_H, .04, PLINTH)
        if lod == 0 and not cham:                      # band rustication on the ground floor only
            n = max(1, round(w.L / BAY)); s = w.L / n
            _grooves(m, w, V(PLINTH_H + .06), V(STR_V0 - .05), WALL_D,
                     [((k + .5) * s - .9, (k + .5) * s + .9) for k in range(n)])
        if lod == 0 and not cham:                      # windows and surrounds
            n = max(1, round(w.L / BAY)); s = w.L / n
            for k in range(n):
                u = (k + .5) * s
                window(m, w, u - .65, V(1.15), 1.30, 1.75, 0, "white", r, sill=False)
                _surround(m, w, u - .65, V(1.15), 1.30, 1.75)
                for j in range(4):                                          # ground-floor grille
                    m.panel("metal_dark", w, u - .55 + j * .36, V(1.2), .035, 1.65, .05, "#3a3d40")
                m.panel("metal_dark", w, u - .6, V(1.95), 1.2, .035, .05, "#3a3d40")
                window(m, w, u - .675, V(4.35), 1.35, 2.15, 0, "white", r, sill=False)
                _surround(m, w, u - .675, V(4.35), 1.35, 2.15, t=.18, out=.07)
        elif lod == 1 and not cham:
            n = max(1, round(w.L / BAY)); s = w.L / n
            for k in range(n):
                u = (k + .5) * s
                m.panel("glass", w, u - .65, V(1.15), 1.30, 1.75, .02, GLASS)
                m.panel("glass", w, u - .675, V(4.35), 1.35, 2.15, .02, GLASS)

    # cornices + string course (skip the chamfer, the balcony reads there)
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        if w.L < 1.2 or i == pe:
            continue
        m.block("plaster", w, 0, V(STR_V0), w.L, STR_V1 - STR_V0, 0, .09, TRIM)
        if lod == 0:
            u = .3
            while u < w.L - .3:                                              # dentils
                m.block("plaster", w, u, V(COR_V0), .18, .17, 0, .10, TRIM)
                u += .75
        m.block("plaster", w, 0, V(COR_V0 + .17), w.L, .26, 0, .13, TRIM)
        m.block("plaster", w, -.04, V(z1 - zg - .12), w.L + .08, .12, 0, .18, TRIM)

    # corner pilaster strips at the street corners
    for i in (pe, (pe - 1) % len(R), (pe + 1) % len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        if w.L < 3:
            continue
        for u in (.15, w.L - .55):
            m.block("plaster", w, u, V(PLINTH_H), .40, COR_V0 - PLINTH_H, 0, .05, TRIM)

    # ---------------------------------------------------------------- corner portal
    w = Wall(R[pe], R[(pe + 1) % len(R)], z0, z1)
    uc = w.L / 2
    if lod == 0:
        m.block("stone", w, uc - 1.05, V(.0), .30, 3.15, 0, .10, STONE_T)   # portal jambs
        m.block("stone", w, uc + .75, V(.0), .30, 3.15, 0, .10, STONE_T)
        m.block("stone", w, uc - 1.05, V(3.15), 2.10, .22, 0, .12, STONE_T)  # lintel
        m.block("plaster", w, uc - 1.2, V(3.37), 2.4, .14, 0, .16, TRIM)     # little cornice
        m.panel("door", w, uc - .75, V(.05), 1.5, 2.42, -.14, DOOR)
        m.block("door", w, uc - .035, V(.05), .07, 2.42, -.14, -.08, DOOR_D)
        for up0 in (uc - .62, uc + .12):
            for v0, hh in ((.3, .95), (1.5, .7)):
                m.panel("door", w, up0, V(v0), .5, hh, -.13, DOOR_D)
        m.panel("glass", w, uc - .75, V(2.55), 1.5, .55, -.10, GLASS_D)
        m.block("plaster", w, uc - .82, V(2.5), .07, .62, 0, .04, TRIM)      # fanlight frame
        m.block("plaster", w, uc + .75, V(2.5), .07, .62, 0, .04, TRIM)
        m.block("plaster", w, uc - .82, V(3.06), 1.64, .06, 0, .04, TRIM)
        # ---- balcony over the door
        m.block("plaster", w, uc - 1.15, V(3.42), 2.3, .16, 0, .95, TRIM)    # slab
        for s in (-1, 1):                                                     # consoles
            u0 = uc + s * 1.05
            m.tri("plaster", [w.at(u0, V(3.42), .03), w.at(u0 - s * .22, V(3.42), .03),
                              w.at(u0, V(2.85), .03)], None, TRIM)
            m.tri("plaster", [w.at(u0, V(3.42), .90), w.at(u0, V(3.42), .03),
                              w.at(u0, V(2.85), .03)], None, TRIM)
        m.block("plaster", w, uc - 1.15, V(3.58), .22, .78, .73, .95, TRIM)  # end piers
        m.block("plaster", w, uc + .93, V(3.58), .22, .78, .73, .95, TRIM)
        m.block("plaster", w, uc - 1.15, V(4.36), 2.3, .10, .73, .95, TRIM)  # handrail
        m.block("plaster", w, uc - .93, V(3.58), 1.86, .09, .78, .90, TRIM)  # base rail
        nb = 7
        for k in range(nb):                                                   # balusters
            x = uc - .84 + k * (1.68 / (nb - 1))
            p = w.at(x, V(3.67), .84)
            m.revolve("plaster", [(.055, 0), (.085, .16), (.05, .40), (.08, .62), (.05, .69)],
                      (p[0], p[1], p[2]), sides=6, color=TRIM)
        # ---- tall window over the balcony, plaque in the frieze under the cornice
        window(m, w, uc - .55, V(4.55), 1.10, 1.90, 0, "white", r, sill=False)
        _surround(m, w, uc - .55, V(4.55), 1.10, 1.90)
        for u in (.06, w.L - .36):                                            # bay quoins
            m.block("plaster", w, u, V(PLINTH_H), .30, COR_V0 - PLINTH_H, 0, .05, TRIM)
        m.block("flat", w, uc - .21, V(6.49), .42, .42, 0, .07, RED)
        m.panel("flat", w, uc - .15, V(6.55), .30, .30, .075, "#3a2420")
    else:
        m.panel("door", w, uc - .75, V(.05), 1.5, 3.0, -.05, DOOR)
        m.block("plaster", w, uc - 1.15, V(3.42), 2.3, .95, 0, .95, TRIM)
        m.panel("glass", w, uc - .55, V(4.55), 1.10, 1.90, .02, GLASS)
        m.block("flat", w, uc - .21, V(6.49), .42, .42, 0, .07, RED)

    # ---------------------------------------------------------------- roof
    # One L-shaped hip roof over the whole plan sinks (see _arms); roof the two convex arms
    # separately and let their hips meet in a valley along the cut.
    arms = _arms(R)
    arms.sort(key=lambda q: -abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1]
                                     for i in range(len(q)))))
    for k, part in enumerate(arms):
        rb = Bld(part, z0=z0, z1=z1, zg=zg)
        xs = [p[0] for p in part]; ys = [p[1] for p in part]
        rb.box = [max(xs) - min(xs), max(ys) - min(ys)]
        pitched_roof(m, rb, z1, lod, r, "hipped", 17, .35, roof, chimneys=(3 if k == 0 else 2))