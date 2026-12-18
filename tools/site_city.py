"""Data of the website per region: site/city/rI_J/{terrain.f32,surf.bin,lite.json,drive.json} (and .gz beside them), site/city/index.json, search.json, CREDITS.json.
site_city.py [rI_J ...] [--force]: only regions whose sources changed are written; every file is replaced in one step; worker processes stay at nice 15+."""
import os, sys, json, gzip, math, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CITY, OUT = "/srv/krasno/city", "/srv/krasno/site/city"; VER = "1"; SRC = ("terrain.npy", "surfaces.pkl", "roadnet.pkl", "buildings.json", "meta.json", "cells.json")
CL = ["none", "building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement", "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed", "wood", "grass", "bare", "industrial", "yard"]
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode()

def put(p, b):
    for q, c in ((p, b), (p + ".gz", gzip.compress(b, 6, mtime=0))):
        open(q + ".new", "wb").write(c); os.replace(q + ".new", q)

def stamp(r):
    h = hashlib.sha1(VER.encode())
    for f in SRC: s = os.stat(f"{CITY}/regions/{r}/{f}"); h.update(f"{f}{s.st_size}{s.st_mtime_ns}".encode())
    h.update(open(ROOT + "/ks/roads.py", "rb").read()); return h.hexdigest()[:12]

def region(r):
    import numpy as np, rasterio.features as rf
    from rasterio.transform import Affine
    from ks.data import D, surfaces
    t = time.time(); D.use(r)
    from ks import roads as R
    o = f"{OUT}/{r}/"; os.makedirs(o, exist_ok=True); put(o + "terrain.f32", D.terrain.astype("<f4").tobytes()); st = .5; B = [v["bounds"] for v in D.cells.values()]; X0, Y0 = min(b[0] for b in B), min(b[1] for b in B); X1, Y1 = max(b[2] for b in B), max(b[3] for b in B); W, H = int(round((X1 - X0) / st)), int(round((Y1 - Y0) / st)); A = np.zeros((H, W), "u1")
    for c, v in D.cells.items():
        b = v["bounds"]; sh = [(g, CL.index(k)) for k, g in surfaces(c).items() if k in CL and g is not None and not g.is_empty]
        if sh:
            h, w = int(round((b[3] - b[1]) / st)), int(round((b[2] - b[0]) / st)); i, j = int(round((b[1] - Y0) / st)), int(round((b[0] - X0) / st)); A[i:i + h, j:j + w] = rf.rasterize(sh, (h, w), transform=Affine(st, 0, b[0], 0, st, b[1]), dtype="uint8")
    put(o + "surf.bin", A.tobytes()); bl = [dict(id=b.id, r=b.ring, h=b.height, l=b.levels, **({"a": b.addr} if b.addr else {}), **({"n": b.name} if b.name else {}), **({} if str(b.height_src).startswith("osm") else {"e": 1})) for b in D.buildings]
    put(o + "lite.json", J(dict(terrain=D.meta["terrain"], surf=dict(x0=X0, y0=Y0, step=st, cols=W, rows=H, classes=CL), attribution=D.meta.get("attribution"), buildings=bl))); put(o + "drive.json", J(R.drive_json())); return r, [X0, Y0, X1, Y1], len(bl), round(time.time() - t, 1)

def main():
    a = [x for x in sys.argv[1:] if x[0] != "-"]; os.makedirs(OUT, exist_ok=True); idx = json.load(open(CITY + "/index.json")); R = idx.get("regions", idx); p = OUT + "/index.json"; I = json.load(open(p)) if os.path.exists(p) else {"regions": {}}; st = {}
    for r in R:
        try: st[r] = stamp(r)
        except OSError: pass
    p = "/srv/krasno/site/focus.json"; b = (json.load(open(p)) if os.path.exists(p) else {}).get("bounds") or [-800, -600, 200, 400]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    def far(r): i, j = map(int, r[1:].split("_")); return math.hypot(-800 + 2000 * i - cx, -600 + 2000 * j - cy)
    todo = sorted([r for r in st if (not a or r in a) and ("--force" in sys.argv or I["regions"].get(r, {}).get("v") != st[r])], key=far); print(len(todo), "regions to write", flush=True)
    with ProcessPoolExecutor(int(os.environ.get("KS_WORKERS", 4)), mp_context=mp.get_context("spawn"), initializer=os.nice, initargs=(15,), max_tasks_per_child=1) as P:
        for q in as_completed([P.submit(region, r) for r in todo]):
            try: r, b, n, t = q.result()
            except Exception as e: print("FAILED", repr(e)[:400], flush=True); continue
            I["regions"][r] = dict(bounds=b, v=st[r], buildings=n); put(OUT + "/index.json", J(I)); print(r, n, "buildings", t, "s", flush=True)
    for f in ("search.json", "CREDITS.json"):
        if os.path.exists(f"{CITY}/{f}"): put(f"{OUT}/{f}", open(f"{CITY}/{f}", "rb").read())

if __name__ == "__main__": main()
