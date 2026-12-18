"""c24_15 — Centre / Triaditsa: the quiet pocket behind the Graf Ignatiev rows.

Street life on top of the mapped ground:
* the low iron fence of the 6. ОУ "Граф Игнатиев" school yard along its
  plot edge (real data, no fence is mapped there), with gates where the
  footways, pavements and the public alley cross it,
* summer café terraces (tables, chairs, parasols) on the pavements in front
  of the recorded cafes, bars and restaurants,
* nothing else: the park to the south and its points (trees, benches, the
  Димитър Гичев memorial) already come from the map data.
"""
import math

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from ks import D, Wall, ground, rng, surfaces
from ks import roads as R


# ---------------------------------------------------------------- helpers
def _out_normal(ring, i):
    """Outward unit normal of ring[i] -> ring[i+1] for a CCW ring."""
    a, b = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L, dy / L, -dx / L          # ux, uy, nx, ny (CCW: right is out)


def _in(g, x, y):
    return g is not None and g.contains(Point(x, y))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:                       # a 1 m fence and parasols vanish with distance
        return
    sur = surfaces(cell)
    pav, path = sur.get('pavement'), sur.get('path_paved')
    tram, road = sur.get('tram_bed'), sur.get('carriageway')
    pitch = sur.get('pitch')

    def foot(x, y):
        return _in(pav, x, y) or _in(path, x, y)

    def traffic(x, y):
        return _in(tram, x, y) or _in(road, x, y)

    def clear_of_lane(x, y, r=.85):
        """No corner of a ~1.7 m wide table group may stand in a traffic lane."""
        return not any(R.in_lane(x + r * math.cos(a), y + r * math.sin(a))
                       for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2,
                                 math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4))

    # ---------------- 1. school yard fence --------------------------------
    sch = next((a for a in D.in_cell('areas', cell)
                if a.get('kind') == 'amenity=school'), None)
    buildings = D.in_cell('buildings', cell)
    if sch is None or not buildings:
        return
    ring = [tuple(p[:2]) for p in sch['ring']]
    if len(ring) < 3:
        return

    plots = unary_union([Polygon(b['ring']) for b in buildings
                         if b['id'] != sch['id']])
    roadish = unary_union([g for g in (road, tram, path, pitch) if g is not None])

    step = 2.6
    posts = []
    for i in range(len(ring)):
        ax, ay = ring[i]
        bx, by = ring[(i + 1) % len(ring)]
        ux, uy, nx, ny = _out_normal(ring, i)
        seg = math.hypot(bx - ax, by - ay)
        if seg < 0.5:
            continue
        t = 0.0
        while t < seg:
            px, py = ax + ux * t, ay + uy * t
            gate = (roadish.distance(Point(px + nx * 1.5, py + ny * 1.5)) < 0.7 or
                    foot(px + nx * 1.5, py + ny * 1.5) or
                    plots.distance(Point(px, py)) < 0.6 or
                    traffic(px + nx * 1.5, py + ny * 1.5))
            if not gate and _in(sur.get('building'), px + nx * 0.6, py + ny * 0.6):
                gate = True
            if not gate:
                posts.append((px + nx * 0.35, py + ny * 0.35))
            t += step

    if posts:
        zs = [(x, y, ground(x, y)) for x, y in posts
              if not traffic(x, y) and not R.in_lane(x, y)]
        iron = '#3a3f3d'
        for (x, y, z) in zs:
            m.box('metal_dark', (x, y, z + 0.5), (0.07, 0.07, 1.05), bottom=False, color=iron)
        for k in range(len(zs) - 1):
            x1, y1, z1 = zs[k]
            x2, y2, z2 = zs[k + 1]
            if math.hypot(x2 - x1, y2 - y1) > step * 1.8:      # across a gate
                continue
            zt = max(z1, z2)
            m.wall('metal_dark', Wall((x1, y1), (x2, y2), zt + 0.45, zt + 0.52), color=iron)
            m.wall('metal_dark', Wall((x1, y1), (x2, y2), zt + 0.92, zt + 0.99), color=iron)

    # ---------------- 2. café terraces on the pavements -------------------
    kinds = ('cafe', 'bar', 'pub', 'restaurant', 'fast_food', 'ice_cream')
    parasol_cols = ['#9c4b40', '#c9b98a', '#5d6b52']       # faded red, cream, green
    chair_col = ['#8b8f8a', '#a8a294', '#6f7a74']          # grey, beige, green plastic
    for b in buildings:
        cafes = [p for p in (b.get('pois') or [])
                 if any(k in (p.get('kind') or '') for k in kinds)]
        if not cafes:
            continue
        rr = rng(b['id'], 'terrace')
        poly = b.poly()
        br = [tuple(q[:2]) for q in b['ring']]
        for p in cafes[:2]:
            ei = p.get('edge')
            if ei is None or ei >= len(b['edges']):
                continue
            i = b['edges'][ei]['i']
            ax, ay = br[i]
            bx, by = br[(i + 1) % len(br)]
            L = math.hypot(bx - ax, by - ay)
            if L < 2.0:
                continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            nx, ny = uy, -ux
            at = min(p.get('at') or L / 2, L - 0.5)
            fx, fy = ax + ux * at, ay + uy * at
            if poly.contains(Point(fx + nx, fy + ny)):     # normal points inward?
                nx, ny = -nx, -ny
            # tables 1.5 m out from the facade: the POI one plus neighbours every 2.6 m
            for da in (0.0, -2.6, 2.6):
                s = min(L - 1.0, max(1.0, at + da))
                tx = ax + ux * s + nx * 1.5
                ty = ay + uy * s + ny * 1.5
                if not (foot(tx, ty) and not traffic(tx, ty)):
                    continue
                if not clear_of_lane(tx, ty):
                    continue
                if _in(sur.get('building'), tx, ty):
                    continue
                z = ground(tx, ty)
                rot = math.degrees(math.atan2(uy, ux))
                m.box('metal_dark', (tx, ty, z + 0.36), (0.10, 0.10, 0.72), bottom=False, color='#4a4e4c')
                m.box('wood', (tx, ty, z + 0.74), (0.75, 0.75, 0.05), rot=rr.uniform(0, 90), color='#96754f')
                for side in (-1, 1):                       # chairs face the table from the street side
                    cx, cy = tx + ux * 0.58 * side, ty + uy * 0.58 * side
                    col = chair_col[int(rr.random() * 3) % 3]
                    m.box('plastic', (cx, cy, z + 0.22), (0.42, 0.42, 0.44), rot=rot, color=col)
                    m.box('plastic', (cx + ux * 0.18 * side, cy + uy * 0.18 * side, z + 0.55),
                          (0.07, 0.44, 0.30), rot=rot, color=col)
                if rr.random() < 0.5:                      # parasol
                    m.box('metal_dark', (tx, ty, z + 1.5), (0.05, 0.05, 1.6), bottom=False, color='#4a4e4c')
                    m.revolve('fabric', [(0.03, 0.0), (1.15, -0.32)], (tx, ty, z + 2.25),
                              sides=8, color=parasol_cols[int(rr.random() * 3) % 3])