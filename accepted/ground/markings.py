"""Road markings: worn white paint on the carriageway, from the real lane network.

Everything comes from ks.roads: lane lines are laid between the lanes of R.lanes(r)
(dashed between lanes driving the same way, solid - double when wide - across oncoming
traffic), solid edge lines on motorways, trunks and wide
carriageways, stop lines from R.stop_lines(), zebras from
R.crossings(). Nothing is painted inside R.junctions() except the stop lines and the
zebras at their edge: the paint stops at the junction boxes. Arrows before a junction
follow the turn:lanes tag when it is given and readable, otherwise straight arrows on
roads with three lanes or more per way. Bridges, underpasses and passages are left to
structures.py, which paints their own decks; cobbled residential alleys get zebras only.
Bus-stop boxes and parking bays stay on the bigger roads. Everything is clipped to the
carriageway surface of the cell so no paint runs over the pavement. Boxes and stop lines
keep out of the junction boxes too (an arm whose data drops the stop into the box, or a
bus point at a junction mouth, would otherwise paint white across the crossing); bands
are buffered with a round join so a kink in the road cannot throw a spike of paint out
of the line; and the paint sits 2 cm above the terrain so it never cuts through the
asphalt surface or the manhole layer below it.

Colour rule (streets re-checked 12/2026 after a report of "red cycleway strips on
narrow residential streets"): this module paints worn white ONLY - every piece goes
out through add() with the chalky TINTS below, there is no other colour path. The red
cycleway surfaces of the boulevards are the "cycleway" ground class, painted as
clinker by paths.py from the frozen surface data; they exist only where the map says
cycleway, never beside a plain 6 m residential street. Narrow streets stay plain
asphalt by the width rules below (no centre line under CENTER_MIN, no edge lines under
EDGE_AT, nothing on one-way streets that fit a single lane), so paint never suggests a
extra lane where there is none. An orange strip seen along a small street is dirt or
gravel (path_unpaved / yard surfaces), not paint - check the surface class before
reporting it here.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, rng, surfaces, cell_box
from ks import roads as R

MAT = "marking"
Z = 0.02                                         # paint height above the terrain: 2 cm, so the
                                                  # paint never cuts through the asphalt (6 mm)
                                                  # or the detail layer (12.5 mm) on slopes
PAINT = R.DRIVE - {"service", "living_street"}   # what gets lane lines at all
OTHER = ("bridge", "underpass", "passage")       # structures.py paints those decks
COBBLE = {"cobble", "pavers", "sett", "paving_stones", "cobblestone", "cobblestone:flattened"}
COBBLE_RES = {"residential", "unclassified"}     # only cobbled *residential* alleys stay bare
PARK = ("lane", "yes", "half_on_kerb")           # parking tag values that get painted bays
LINE_W = 0.13                                    # width of a line (same as the bridge paint)
DASH, GAP = 3.0, 6.0                             # lane-line dash / gap
CENTER_MIN = 6.5                                 # width where oncoming traffic gets a centre line
DOUBLE_AT = 10.0                                 # width where the centre becomes a double solid
EDGE_KINDS = ("motorway", "motorway_link", "trunk", "trunk_link")   # roads with a solid edge line
EDGE_AT = 9.5                                    # any wider carriageway gets one too
EDGE_IN = 0.22                                   # edge line inset from the carriageway edge
ZEB_W, ZEB_GAP, ZEB_LEN = 0.5, 0.62, 4.0        # zebra bar width / gap / length
STOP_W = 0.40                                    # stop line width
ARROW_L, ARROW_W = 3.0, 0.8                      # arrow length / head width
ARROW_BACK = 5.0                                 # arrow centre behind the stop line
BUS_L, BUS_W, STROKE = 10.0, 2.0, 0.12           # bus-stop box, outline stroke
BAY_L, BAY_W = 5.0, 2.2                          # parking bay length / width
TINTS = ("#b7b7b1", "#c4c4be", "#d0cfc9", "#dbdad4")     # chalky, sun-bleached white
TURNS = {"left": "left", "right": "right", "through": "straight", "": "straight",
         "slight_left": "slight_left", "slightleft": "slight_left", "slightly_left": "slight_left",
         "slight_right": "slight_right", "slightright": "slight_right", "slightly_right": "slight_right",
         "merge_to_left": "straight", "merge_to_right": "straight", "straight": "straight"}
_CROSS = _STOP = None                            # cached per process: crossings, stop lines


def bare_cobble(kind, tags):
    return (tags.get("surface") or "") in COBBLE and kind in COBBLE_RES


def crossings():
    global _CROSS
    if _CROSS is None:
        _CROSS = R.crossings()
    return _CROSS


def stop_lines():
    global _STOP
    if _STOP is None:
        _STOP = R.stop_lines()
    return _STOP


def _xy(p):
    """numpy xy of a shapely point."""
    return np.array(p.coords[0], float)


def _dir(a):
    a = math.radians(a)
    return (math.cos(a), math.sin(a))


def _sub(line, a, b):
    """Part of a LineString between arc lengths a..b, keeping its vertices."""
    a, b = max(0.0, a), min(line.length, b)
    if b - a < 1e-6:
        return None
    P, s = [line.interpolate(a)], 0.0
    pts = list(line.coords)
    for i in range(len(pts) - 1):
        s += math.dist(pts[i], pts[i + 1])
        if a < s < b:
            P.append(pts[i + 1])
    P.append(line.interpolate(b))
    return LineString(P)


def _band(line, width, offset=0.0):
    """Flat-ended band polygon along a line, offset to the left."""
    p = np.asarray(line.coords, float)
    if abs(offset) > 1e-9:
        d = np.diff(p, axis=0)
        d = d / np.maximum(np.hypot(*d.T)[:, None], 1e-9)
        n = np.column_stack([-d[:, 1], d[:, 0]])
        q = [p[0] + offset * n[0]]
        for i in range(1, len(p) - 1):
            k = n[i - 1] + n[i]
            q.append(p[i] + offset * k / max(1e-9, np.linalg.norm(k)))
        q.append(p[-1] + offset * n[-1])
        p = np.array(q)
    # round join, not mitre: at a kink in the road the mitre throws a long thin
    # spike of paint out of the line (a little white flag); the round join cannot
    return LineString(p).buffer(width / 2, cap_style=1, join_style=1)


def _rect(c, u, v, lu, lv):
    """Rectangle centred on c: lu along u, lv along v."""
    c, u, v = np.asarray(c, float), np.asarray(u, float), np.asarray(v, float)
    p = [c + u * (a * lu / 2) + v * (b * lv / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return Polygon(p)


def _outline(poly, stroke):
    """Ring of width stroke inside a polygon (bays, bus boxes)."""
    return poly.difference(poly.buffer(-stroke, join_style=2))


_JBOX = {}                                          # junction polygons, memoised per junction


def _jbox(j):
    """The junction box of j, computed once per process (draw_spans and the clip tests share it)."""
    k = id(j)
    q = _JBOX.get(k)
    if q is None:
        q = _JBOX[k] = R.junction_polygon(j)
    return q


def _rot(u, a):
    """Unit vector u rotated by a radians."""
    c, s = math.cos(a), math.sin(a)
    return np.array([u[0] * c - u[1] * s, u[0] * s + u[1] * c])


class Cell:
    def __init__(self, cell, lod):
        self.cell, self.lod = cell, lod
        self.cb = cell_box(cell)
        x0, y0, x1, y1 = self.cb.bounds
        self.rng = rng(cell, "mark")
        self.wx = self.rng.random() * 6.283               # wear-noise phase (per cell)
        self.wy = self.rng.random() * 6.283
        self.drng = {}                                    # per-road dash rhythms
        cw = surfaces(cell).get("carriageway")
        self.clip = cw.intersection(self.cb) if cw is not None and not cw.is_empty else None
        self.pieces = []
        self.roads, self.arms, self.spans = {}, {}, {}
        for r in D.roads:
            if r["kind"] not in PAINT or R.kind(r) in OTHER or len(r.get("pts") or []) < 2:
                continue
            if "_bb" not in r:
                P = np.asarray(r["pts"])
                r["_bb"] = (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
            b = r["_bb"]
            if b[2] < x0 - 45 or b[0] > x1 + 45 or b[3] < y0 - 45 or b[1] > y1 + 45:
                continue
            self.roads.setdefault(r["id"], r)
        self.jbox = None                                       # junction boxes near the cell
        jb = []
        for j in R.junctions():
            if not (x0 - 60 <= j["x"] <= x1 + 60 and y0 - 60 <= j["y"] <= y1 + 60):
                continue
            jb.append(_jbox(j))
            for a in j["arms"]:
                if a["road"] in self.roads:
                    self.arms.setdefault(a["road"], []).append((j, a))
        if jb:
            self.jbox = unary_union(jb)
        for k, r in self.roads.items():
            self.spans[k] = self.draw_spans(r)

    # ---- where the road is interrupted ------------------------------------
    def draw_spans(self, r):
        """Draw intervals of the centre line outside every junction box: LineStrings."""
        line = R.line(r)
        js = [j for j, _ in self.arms.get(r["id"], [])]
        if js:
            q = line.difference(unary_union([_jbox(j) for j in js]).buffer(0.6))
            return [g for g in getattr(q, "geoms", [q]) if g.geom_type == "LineString" and g.length > 0.5]
        return [line] if line.length > 0.5 else []

    # ---- collecting paint -------------------------------------------------
    def add(self, poly):
        if poly is not None and not poly.is_empty:
            # wear varies smoothly over the cell (never confetti within one line)
            cx, cy = poly.centroid.coords[0]
            v = 0.5 + 0.22 * math.sin(cx * 0.13 + self.wx) * math.sin(cy * 0.11 + self.wy)
            v += (self.rng.random() - 0.5) * 0.10
            self.pieces.append((poly, min(0.999, max(0.0, v))))

    def dashrng(self, k):
        if k not in self.drng:
            self.drng[k] = rng(self.cell + "|" + k, "dash")
        return self.drng[k]

    def add_band(self, line, a, b, width=LINE_W):
        s = _sub(line, a, b)
        if s is not None:
            self.add(_band(s.simplify(0.05), width))   # straighten: draping costs per vertex

    def dashes(self, line, a, b, width=LINE_W, k=None):
        """Dashed line with a per-road rhythm: jittered dashes, gaps, occasional misses."""
        dr = self.dashrng(k) if k else self.rng
        phase = dr.random() * (DASH + GAP)                # each road starts out of sync
        s = a - ((a - phase) % (DASH + GAP))
        while s < b:
            dl = DASH * (0.80 + 0.40 * dr.random())
            s0, s1 = max(s, a), min(s + dl, b)
            if s1 - s0 > 0.3 and dr.random() > 0.10:      # ~1 in 10 dashes worn away
                self.add_band(line, s0, s1, width)
            s += dl + GAP * (0.80 + 0.40 * dr.random())

    @staticmethod
    def at(prof, s):
        """One row of the profile at s metres."""
        return np.array([np.interp(s, prof[:, 5], prof[:, x]) for x in range(6)])

    def span_s(self, line, g):
        """Arc-length interval of the road centre line covered by a draw span."""
        return line.project(Point(g.coords[0])), line.project(Point(g.coords[-1]))

    def boundary(self, prof, line, g, o):
        """Lane-boundary line of left-offset o over one draw span g."""
        a, b = self.span_s(line, g)
        p = prof[(prof[:, 5] >= a - 1e-6) & (prof[:, 5] <= b + 1e-6)]
        if len(p) < 2:
            return None
        return LineString(np.column_stack([p[:, 0] - p[:, 4] * o, p[:, 1] + p[:, 3] * o]))

    # ---- per feature ------------------------------------------------------
    def draw(self):
        for k, r in self.roads.items():
            self.road(r)
        cb = self.cb
        for x, y, ang, w, rid in crossings():
            if cb.contains(Point(x, y)):
                self.zebra(x, y, ang, w)
        for p, q, rid, why in stop_lines():
            if rid in self.roads and cb.intersects(LineString([p, q])):
                self.stopline(p, q, why)
        if self.lod == 0:
            for p in D.points.get("bus_stop", []):
                if p["cell"] == self.cell:
                    self.busbox(p)

    def road(self, r):
        k, t = r["id"], r["tags"] or {}
        if bare_cobble(r["kind"], t):
            return                                    # cobbled alleys: zebras only
        w, ls = r["width"], R.lanes(r)
        if w < 3.0 or len(ls) < 2 and r["kind"] not in EDGE_KINDS:
            return                                    # one-way street that fits one lane: plain asphalt
        line, prof = R.line(r), R.profile(r, 2)
        lines = []
        for a, b in zip(ls, ls[1:]):
            same = a[1] == b[1]
            if not same and w < CENTER_MIN:
                continue                              # narrow two-way street (6-6.4 m): no centre line
            lines.append(((a[0] + b[0]) / 2, same, same is False and (w >= DOUBLE_AT or len(ls) >= 4)))
        if r["kind"] in EDGE_KINDS or w >= EDGE_AT:
            lines += [(s * (w / 2 - EDGE_IN), False, False) for s in (1, -1)]   # solid edge lines
        for c, same, double in lines:
            for o in ((c - 0.14, c + 0.14) if double else (c,)):
                for g in self.spans[k]:
                    bl = self.boundary(prof, line, g, o)
                    if bl is None:
                        continue
                    if same:
                        self.dashes(bl, 0.0, bl.length, k=k)
                    else:
                        self.add_band(bl, 0.0, bl.length)
        if self.lod == 0:
            self.bays(r)
            self.arrows(r)

    # ---- arrows before a junction -----------------------------------------
    def arrows(self, r):
        k, t = r["id"], r["tags"] or {}
        ls = R.lanes(r)
        groups = [x.strip().lower() for x in t["turn:lanes"].split(";")] if t.get("turn:lanes") else None
        d_tag = -1 if t.get("oneway") == "-1" else 1        # the way the turn:lanes tag describes
        per = max(sum(1 for _, d in ls if d == dd) for dd in (1, -1))
        if groups is None and per < 3:
            return
        flat = [x for g in groups for x in g.split("|")] if groups else None
        line, prof = R.line(r), R.profile(r, 2)
        for j, a in self.arms.get(k, []):
            if groups is not None and a["sign"] != -d_tag:
                continue                              # the tag describes one way only
            appr = [od for od in ls if od[1] == -a["sign"]]
            if not appr:
                continue
            order = appr if a["sign"] > 0 else appr[::-1]     # driver's left to right
            use = flat
            if use is not None and len(use) != len(order):
                use = next((g for g in groups if len(g) == len(order)), None)
            s = a["s"] + a["sign"] * (a["clear"] + 1.2 + ARROW_BACK)
            q = self.at(prof, s)
            if not any(g.project(Point(q[0], q[1])) > 1.5 and g.length - g.project(Point(q[0], q[1])) > 1.5
                       for g in self.spans[k]):
                continue                              # arrow would fall in a junction or off the road
            ap = np.array([-a["sign"] * q[3], -a["sign"] * q[4]])       # way of travel towards the junction
            side = np.array([-ap[1], ap[0]])
            for i, (o, _) in enumerate(order):
                kind = "straight" if use is None else TURNS.get(use[i], "skip")
                if kind == "skip":
                    continue
                self.add(self.arrow(np.array([q[0] - q[4] * o, q[1] + q[3] * o]), ap, side, kind))

    @staticmethod
    def arrow(c, ap, side, kind):
        """Painted arrow: shaft plus head; kind = straight, left, right, slight_left, slight_right."""
        L, W, t = ARROW_L, ARROW_W, 0.17
        if kind == "straight":
            hd = 0.42 * L
            return Polygon([c - ap * L / 2 - side * t / 2, c + ap * (L / 2 - hd) - side * t / 2,
                            c + ap * (L / 2 - hd) - side * W / 2, c + ap * L / 2,
                            c + ap * (L / 2 - hd) + side * W / 2, c + ap * (L / 2 - hd) + side * t / 2,
                            c - ap * L / 2 + side * t / 2])
        sgn = 1.0 if kind in ("left", "slight_left") else -1.0
        hv = side * sgn
        bend = 0.5 if kind in ("left", "right") else 0.3
        hd = hv if bend == 0.5 else _rot(ap, math.radians(40) * sgn)
        m = c + hv * (L * bend / 2)
        tail = c - ap * (L / 2 - L * bend / 2)
        shaft = _rect(tail + ap * (L * (0.5 - bend / 2)) / 2 + ap * 0, ap, side, L * (0.5 + bend / 2), t)
        shaft = _rect((tail + m) / 2, ap, side, math.dist(tail, m) + t, t)
        el = _rect((m + m + hv * (L * bend / 2)) / 2, hv, ap, L * bend / 2 + t, t)
        tri = Polygon([m + hv * (L * bend / 2) - ap * W / 2, m + hv * (L * bend / 2) + ap * W / 2,
                       m + hv * (L * bend / 2) + hd * (L * 0.34)])
        return unary_union([shaft, el, tri])

    # ---- zebras, stop lines, boxes ----------------------------------------
    def zebra(self, x, y, ang, w):
        u = np.asarray(_dir(ang))
        v = np.array([-u[1], u[0]])
        n = max(3, round(w / (ZEB_W + ZEB_GAP)))
        c = np.asarray([x, y], float)
        for i in range(n):
            if self.rng.random() < 0.08:                # a few bars chipped away
                continue
            self.add(_rect(c + v * ((i - (n - 1) / 2) * (ZEB_W + ZEB_GAP)), u, v, ZEB_LEN, ZEB_W))

    def stopline(self, p, q, why):
        line = LineString([p, q])
        # a stop line waits BEFORE the junction: if the arm data drops it into the box
        # (fillet corners, stub roads) the paint would sit in the middle of the crossing
        if self.jbox is not None and self.jbox.intersection(line).length > 0.15 * line.length:
            return
        if why == "yield":
            self.dashes(line, 0.0, line.length, STOP_W)
        else:
            self.add(_band(line, STOP_W))

    def bays(self, r):
        t = r["tags"] or {}
        w = r["width"]
        sides = [s for tag, s in (("parking:left", 1.0), ("parking:right", -1.0)) if (t.get(tag) or "") in PARK]
        if not sides and (t.get("parking:both") or "") in PARK:
            sides = [1.0, -1.0]
        if not sides:
            return
        line, prof = R.line(r), R.profile(r, 2)
        for s in sides:
            o = s * (w / 2 - 0.35 - BAY_W / 2)     # clear of the edge line at w/2 - 0.22
            for g in self.spans[r["id"]]:
                a, b = self.span_s(line, g)
                s0 = a + 1.0
                while s0 + BAY_L <= b - 0.5:
                    q0, q1 = self.at(prof, s0), self.at(prof, s0 + BAY_L)
                    c0 = np.array([q0[0] - q0[4] * o, q0[1] + q0[3] * o])
                    c1 = np.array([q1[0] - q1[4] * o, q1[1] + q1[3] * o])
                    u = c1 - c0
                    u /= max(1e-9, np.linalg.norm(u))
                    self.add(_outline(_rect((c0 + c1) / 2, u, np.array([-u[1], u[0]]), BAY_L, BAY_W), STROKE))
                    s0 += BAY_L + 0.5

    def busbox(self, p):
        near = None
        for k, r in self.roads.items():
            d = R.line(r).distance(Point(p["x"], p["y"]))
            if d < 14 and (near is None or d < near[0]):
                near = (d, k)
        if near is None:
            return
        r = self.roads[near[1]]
        if bare_cobble(r["kind"], r["tags"] or {}):
            return
        prof = R.profile(r, 2)
        c = np.asarray([p["x"], p["y"]], float)
        q = self.at(prof, float(R.line(r).project(Point(c))))
        d = np.array([q[3], q[4]])
        v = np.array([-d[1], d[0]])
        lat = float(np.dot(c - np.array([q[0], q[1]]), v))
        mid = np.array([q[0], q[1]]) + v * (1.0 if lat >= 0 else -1.0) * (r["width"] / 2 - 0.42 - BUS_W / 2)
        rect = _rect(mid, d, v, BUS_L, BUS_W)
        # a bus stop never stands in the junction: the box (and the scrap of it the
        # carriageway clip leaves on the apron) would paint across the crossing
        if self.jbox is not None and self.jbox.intersection(rect).area > 0.5:
            return
        self.add(_outline(rect, STROKE))

    # ---- output -----------------------------------------------------------
    def flush(self, m):
        if not self.pieces:
            return
        step = 8 if self.lod == 0 else 16
        buckets = {}
        for poly, v in self.pieces:
            q = poly.intersection(self.clip)
            if not q.is_empty:
                q = q.simplify(0.04)               # the clip border is jagged; paint need not be
            if q.is_empty or q.area < 1e-4:
                continue
            buckets.setdefault(min(3, int(v * 4)), []).append(q)
        for lv, polys in buckets.items():
            m.drape(MAT, unary_union(polys), Z, step, TINTS[lv])


def build(cell, m, lod):
    c = Cell(cell, lod)
    if c.clip is None or c.clip.is_empty:
        return
    c.draw()
    c.flush(m)