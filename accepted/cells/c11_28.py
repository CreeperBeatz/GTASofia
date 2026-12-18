"""Cell c11_28 (Sveta Troitsa, south band of the freight-rail quarter): the
ballast beds, sleepers and rails of the freight tracks that cross the yard (no
ground module builds rail_rail track), two rusty goods wagons standing on the
long through tracks, concrete loading aprons in front of the big hall and the
small warehouse along "Крум Хр. Стоянов", and the yard's dirt paths between the
1950s houses and the sheds.  Nothing tall goes into a traffic lane or into a
building footprint."""
import math
import shapely
from shapely.geometry import LineString, box as SBox
from ks import D, ground, rng, cell_box

# ---------------------------------------------------------------- constants
PAVE_Z = 0.13        # paved path / apron top above terrain
UNPAVE_Z = 0.10      # dirt track: above the 0.06 yard, below the pavement
GAUGE_OFF = 0.7175   # rail centre from track centre (1435 gauge)
SLEEP_STEP = 0.85    # sleeper pitch, m
RUST = ("#6f4a38", "#66443a", "#71503f", "#5f4a3e", "#575049")   # sun-bleached rust, kept grey-brown
DIRT_DARK = ("#a89a80", "#9d9184", "#b0a48e")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- helpers (copied, cell files stand alone)
def _near_box(cell):
    return SBox(*cell_box(cell).bounds)


def _blocked(cell):
    """Traffic lanes (as the checker measures them, plus room for the 2.5 m
    sleepers) and building footprints (plus room for the ballast): track
    centrelines stop 1.75 m clear of both."""
    near = _near_box(cell).buffer(30)
    from ks import roads as R
    lanes = [R.line(r).buffer(r["width"] / 2 - .1 + 1.6, cap_style=2)
             for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    b = shapely.union_all(lanes) if lanes else SBox(1e9, 1e9, 1e9 + 1, 1e9 + 1)
    hs = [p.poly().buffer(1.5) for p in D.buildings if p.poly().intersects(near)]
    if hs:
        b = b.union(shapely.union_all(hs))
    return b.buffer(.25)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _wagon(m, ln, t, lod, r, blocked, cb):
    """One rusty covered goods wagon standing on the rails at fraction t of ln.
    Skipped when the 13 x 3 m footprint would stand in a lane, against a wall
    or past the cell edge."""
    L = ln.length
    p = ln.interpolate(t * L)
    a = ln.interpolate(max(0.0, t * L - 1.0))
    b = ln.interpolate(min(L, t * L + 1.0))
    ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    foot = shapely.affinity.rotate(shapely.affinity.translate(SBox(-6.7, -1.6, 6.7, 1.6), p.x, p.y),
                                   ang, origin=(p.x, p.y))
    if foot.intersects(blocked) or not cb.contains(foot):
        return False
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    gz = ground(p.x, p.y)
    def put(dx, dy, dz):
        return (p.x + dx * ca - dy * sa, p.y + dx * sa + dy * ca, gz + dz)
    body = r.choice(RUST)
    m.box("metal_dark", put(0, 0, .78), (12.6, 2.9, .3), ang, "#43464a")            # underframe
    for s in (-1, 1):                                                                 # bogies
        m.box("metal_dark", put(s * 4.3, 0, .55), (2.3, 2.2, .5), ang, "#3a3d40")
    m.box("metal", put(0, 0, 2.15), (12.2, 2.85, 2.4), ang, body)                    # body
    m.box("metal", put(0, 0, 3.42), (12.4, 2.95, .16), ang, "#5c564c")               # roof
    for s in (-1, 1):                                                                 # sliding doors
        m.box("metal", put(s * 1.2, 1.45 * (1 if s > 0 else -1), 2.05), (2.1, .07, 2.2), ang,
              r.choice(RUST), bottom=False)
    if lod == 0:
        for s in (-1, 1):                                                             # buffer beams + stanchions
            m.box("metal_dark", put(s * 6.35, 0, .95), (.18, 2.9, .5), ang, "#3a3d40")
        for u in (-4.5, -1.5, 1.5, 4.5):
            for s in (-1, 1):
                m.box("metal_dark", put(u, s * 1.46, 2.15), (.14, .08, 2.4), ang, "#4a4438", bottom=False)
    return True


def _tracks(m, cell, lod, r, blocked, cb):
    """Ballast, sleepers and rails for every rail_rail road piece inside the cell.
    Pieces are cut where they cross a road or enter a building; near-duplicates
    (the same track listed by two roads) are drawn once."""
    taken = []
    for rd in D.roads:
        if rd["kind"] != "rail_rail" or rd.get("tunnel") or len(rd["pts"]) < 2:
            continue
        ln = LineString([p[:2] for p in rd["pts"]])
        if not ln.intersects(cb):
            continue
        cut = ln.intersection(cb).difference(blocked)
        for g in getattr(cut, "geoms", [cut]):
            if not isinstance(g, LineString) or g.length < 6:
                continue
            mid = shapely.Point(g.interpolate(.5 * g.length))
            if any(t.distance(mid) < .35 for t in taken):
                continue
            taken.append(g)
            _track_piece(m, g, lod, r)
    return taken


def _track_piece(m, ln, lod, r):
    L = ln.length
    if lod >= 1:                                       # far: a flat ballast band only
        m.drape("ballast", ln.buffer(1.6, cap_style=2, join_style=2), .10, 8)
        return
    n = max(2, int(L / 3.0) + 1)
    pts = [(ln.interpolate(L * i / (n - 1)).x, ln.interpolate(L * i / (n - 1)).y) for i in range(n)]
    # open path (closed=True would wrap the polyline into a loop and spike the
    # mitres 4.5 m past the ends); the cross-sections stay open below
    m.sweep("ballast", [(-1.8, 0.0), (-1.15, .22), (1.15, .22), (1.8, 0.0)], pts, z=ground, closed=False, caps=True)
    for s in (-GAUGE_OFF, GAUGE_OFF):
        m.sweep("rail", [(s - .035, .30), (s + .035, .30), (s + .035, .47), (s - .035, .47)],
                pts, z=ground, closed=False, caps=True, color="#8e8b85")   # weathered steel, not chrome
    k = 0
    while k * SLEEP_STEP + .3 < L:
        t = k * SLEEP_STEP + .3
        p = ln.interpolate(t)
        a = ln.interpolate(max(t - .3, 0.0))
        b = ln.interpolate(min(t + .3, L))
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1.0
        ang = math.degrees(math.atan2(dy / d, dx / d)) + 90   # long axis across the track
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hx, hy, ax, ay = ca * 1.25, sa * 1.25, -sa * .12, ca * .12   # half length, half thickness
        z = ground(p.x, p.y) + .36
        m.quad("wood", (p.x - hx - ax, p.y - hy - ay, z), (p.x + hx - ax, p.y + hy - ay, z),
               (p.x + hx + ax, p.y + hy + ay, z), (p.x - hx + ax, p.y - hy + ay, z), "#6b5c49")
        k += 1


# ---------------------------------------------------------------- ground plan
# worn dirt paths through the yard (drape at 0.10: below the pavement, tracks may cross)
PATHS = [
    ([(556, 4024), (556, 4056), (551, 4086)], 3.5),                 # up the east side, past the houses
    ([(530, 4026), (514, 4033), (507, 4043)], 2.5),                 # houses -> north-east corner of the hall
    ([(445, 4152), (424, 4152.1), (402.5, 4152.3)], 4.5),           # along the south face of the big shed
    ([(470, 4003.5), (470, 4000.8)], 3.0),                          # hall apron -> cell edge (warehouse apron is next door)
]
# concrete loading apron on the open (south) side of the big hall
APRONS = [
    ((440.0, 3998.2), (506.0, 4003.9)),    # w166922652, the big hall by the road
]


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    blocked = _blocked(cell)
    cb = _near_box(cell)
    pieces = _tracks(m, cell, lod, r, blocked, cb)
    if fine:
        for pts, w in PATHS:
            _ribbon(m, pts, w, "gravel", "#c3b9a3", UNPAVE_Z, step, r, True, DIRT_DARK + DIRT_LIGHT)
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
            for _ in range(2):                                # oil stains, patched pours
                cx = r.uniform(min(x0, x1) + .4, max(x0, x1) - .4)
                cy = r.uniform(min(y0, y1) + .4, max(y0, y1) - .4)
                s = r.uniform(.3, .8)
                m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                        PAVE_Z + .02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        # up to two wagons on the two longest straight pieces
        long = sorted(pieces, key=lambda g: -g.length)[:2]
        for i, ln in enumerate(long):
            if ln.length < 30:
                continue
            for t in (.5, .3, .7):
                if _wagon(m, ln, t, lod, r, blocked, cb):
                    break


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("vehicles/ducato", 462.0, 4053.5, 268),               # work van between the hall and the track
        ("vehicles/compact", 540.0, 4024.0, 92),               # between the two 1950s houses
        ("furniture/bin_steel", 468.0, 4001.5, 20),            # by the hall doors
        ("furniture/bin_steel", 472.0, 4001.5, 200),
        ("furniture/bin_steel", 545.0, 4022.5, 65),            # by the houses
        ("furniture/container", 559.0, 4078.0, 95),            # yard entrance, east path
        ("furniture/cabinet", 531.0, 4055.5, 180),             # switch cabinet by the houses
        ("furniture/bollard", 446.0, 3998.5, 0),               # apron edge, hall
        ("furniture/bollard", 460.0, 3998.5, 0),
    ):
        yield n, x, y, ground(x, y) + (.13 if y < 4005 else 0.0), rot + r.uniform(-6, 6), 0.95 + .1 * r.random()