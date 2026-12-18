"""Address lookup of the website: site/where/rI_J.json (+ .gz), one small file per region, read by web/ui/where.js on the first click.
Made once from the OpenStreetMap extract (raw/city/sofia.osm.pbf); no outside service. Run:
  nice -n 15 /srv/krasno/tools/py/bin/python tools/where_build.py OUT_DIR        (e.g. /srv/krasno/site/next/where)
File of a region (x east, y north, local metres, integers):
  n: names (Bulgarian), shared by streets, addresses and areas
  s: streets [[name, x0, y0, dx, dy, dx, dy ...], ...]  simplified polylines of named highways, region + 250 m around it
  a: addresses [[street or place name, "number", x, y], ...]  inside the region + 60 m
  q: area name per 25 m square, 80 x 80, rows from south to north, run-length [count, name or -1, ...]
"""
import gzip, json, os, shutil, subprocess, sys, tempfile
import numpy as np, pyproj, shapely
from shapely.geometry import LineString, Point, Polygon, shape
PBF, INDEX = "/srv/krasno/raw/city/sofia.osm.pbf", "/srv/krasno/site/city/index.json"
CRS = "+proj=tmerc +lat_0=42.6775 +lon_0=23.2885 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
fwd = pyproj.Transformer.from_crs(4326, CRS, always_xy=True).transform
RS, GX, GY, STEP, N = 2000, -1800, -1600, 25, 80
AREA_KIND = ("suburb", "quarter", "neighbourhood", "locality", "allotments", "village", "town", "hamlet")


def export(tmp, name, *flt):
    p, g = f"{tmp}/{name}.osm.pbf", f"{tmp}/{name}.geojsonseq"
    subprocess.run(["osmium", "tags-filter", "-O", "-o", p, PBF, *flt], check=True)
    subprocess.run(["osmium", "export", "-O", "-f", "geojsonseq", "-o", g, p], check=True)
    for line in open(g, encoding="utf-8"):
        f = json.loads(line.lstrip("\x1e"))
        yield f["properties"], f["geometry"]


def local(geom):
    """GeoJSON geometry -> shapely in local metres; closed lines become polygons."""
    g = shape(geom)
    g = shapely.transform(g, lambda a: np.column_stack(fwd(a[:, 0], a[:, 1])))
    if g.geom_type == "LineString" and g.is_closed and len(g.coords) >= 4:
        g = Polygon(g.coords)
    return g if g.is_valid else g.buffer(0)


def main(out):
    os.makedirs(out, exist_ok=True)
    regions = {k: r["bounds"] for k, r in json.load(open(INDEX))["regions"].items()}
    tmp = tempfile.mkdtemp(prefix="where_")
    nm = lambda p: p.get("name")                                # Bulgarian; the page writes it in Latin letters itself, like everywhere else
    # ---- streets
    streets = []
    for p, g in export(tmp, "hw", "w/highway"):
        n = nm(p)
        if not n or p.get("highway") in ("proposed", "construction", "platform", "bus_stop", "elevator"): continue
        L = local(g)
        if L.geom_type == "Polygon": L = L.exterior
        if L.geom_type != "LineString": continue
        streets.append((n, L.simplify(1.5)))
    tree_s = shapely.STRtree([s[1] for s in streets])
    # ---- addresses
    addrs = []
    for p, g in export(tmp, "addr", "nwr/addr:housenumber"):
        st = p.get("addr:street") or p.get("addr:place")
        if not st or not p.get("addr:housenumber"): continue
        G = local(g)
        if G.is_empty: continue
        q = G if G.geom_type == "Point" else G.point_on_surface()
        addrs.append((st, p["addr:housenumber"].strip(), q.x, q.y))
    seen, A = set(), []
    for a in addrs:                                              # same address mapped twice (node + building): keep one
        k = (a[0], a[1], round(a[2] / 30), round(a[3] / 30))
        if k not in seen: seen.add(k); A.append(a)
    ax, ay = np.array([a[2] for a in A]), np.array([a[3] for a in A])
    # ---- areas: smallest named place polygon, else the nearest place point within 1.5 km, else the city district
    polys, pts, dist = [], [], []
    for p, g in export(tmp, "pl", "nwr/place", "r/boundary=administrative"):
        n = nm(p)
        if not n: continue
        G = local(g)
        if p.get("place") in AREA_KIND:
            if G.geom_type in ("Polygon", "MultiPolygon") and G.area > 2000: polys.append((n, G))
            elif G.geom_type == "Point": pts.append((n, G))
        elif p.get("boundary") == "administrative" and p.get("admin_level") == "6" and G.geom_type in ("Polygon", "MultiPolygon"):
            dist.append((n, G))
    polys.sort(key=lambda q: q[1].area)
    for _, G in polys + dist: shapely.prepare(G)
    px, py = np.array([q[1].x for q in pts]), np.array([q[1].y for q in pts])
    total = 0
    for k, (x0, y0, x1, y1) in sorted(regions.items()):
        names, ix = [], {}
        def ni(n):
            if n not in ix:
                ix[n] = len(names); names.append(n)
            return ix[n]
        box = shapely.box(x0 - 250, y0 - 250, x1 + 250, y1 + 250)
        S = []
        for i in tree_s.query(box):
            n, L = streets[i]
            c = shapely.clip_by_rect(L, x0 - 250, y0 - 250, x1 + 250, y1 + 250)
            for part in getattr(c, "geoms", [c]):
                if part.is_empty or part.geom_type != "LineString": continue
                xy = np.round(np.asarray(part.coords)).astype(int)
                if len(xy) < 2: continue
                d = np.vstack([xy[:1], np.diff(xy, axis=0)]).ravel().tolist()
                S.append([ni(n)] + d)
        sel = np.flatnonzero((ax > x0 - 60) & (ax < x1 + 60) & (ay > y0 - 60) & (ay < y1 + 60))
        Aout = [[ni(A[i][0]), A[i][1], int(round(A[i][2])), int(round(A[i][3]))] for i in sel]
        cx, cy = np.meshgrid(x0 + STEP / 2 + STEP * np.arange(N), y0 + STEP / 2 + STEP * np.arange(N))
        cx, cy = cx.ravel(), cy.ravel(); lab = np.full(N * N, -1)
        rb = shapely.box(x0, y0, x1, y1)
        for n, G in polys:                                       # smallest first: only fill what is still empty
            if not G.intersects(rb): continue
            free = lab < 0
            if not free.any(): break
            inn = shapely.contains_xy(G, cx[free], cy[free])
            if inn.any(): j = np.flatnonzero(free)[inn]; lab[j] = ni(n)
        free = np.flatnonzero(lab < 0)
        if len(free) and len(pts):
            d2 = (cx[free, None] - px[None]) ** 2 + (cy[free, None] - py[None]) ** 2
            j = d2.argmin(1); ok = d2[np.arange(len(free)), j] < 1500 ** 2
            for f, jj in zip(free[ok], j[ok]): lab[f] = ni(pts[jj][0])
        free = np.flatnonzero(lab < 0)
        for n, G in dist:
            if not len(free): break
            inn = shapely.contains_xy(G, cx[free], cy[free])
            if inn.any(): lab[free[inn]] = ni(n); free = free[~inn]
        rle, run = [], None
        for v in lab.tolist():
            if run and run[1] == v: run[0] += 1
            else: run = [1, v]; rle.append(run)
        out_d = dict(b=[x0, y0, x1, y1], n=names, s=S, a=Aout, q=[v for r in rle for v in r])
        raw = json.dumps(out_d, ensure_ascii=False, separators=(",", ":")).encode()
        z = gzip.compress(raw, 9); total += len(z)
        open(f"{out}/{k}.json", "wb").write(raw); open(f"{out}/{k}.json.gz", "wb").write(z)
    shutil.rmtree(tmp, ignore_errors=True)
    print("regions", len(regions), "streets", len(streets), "addresses", len(A), "area polygons", len(polys), "points", len(pts), "districts", len(dist), "gz MB total", round(total / 1e6, 2))


if __name__ == "__main__":
    main(sys.argv[1])
