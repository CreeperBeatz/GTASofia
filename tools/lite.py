"""Data for the website: site/data/lite.json, terrain.f32, surf.bin, drive.json. Rerun after prep_roads.py. Every file is replaced in one step."""
import json, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks.data import D, ground, surfaces
from ks import roads as R
S = os.environ.get("KS_SITE_DATA") or ("/srv/krasno/site/data/" if os.path.dirname(os.path.dirname(os.path.abspath(__file__))) == "/srv/krasno/project" else os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/site/data/"); os.makedirs(S, exist_ok=True); r2 = lambda v: round(float(v), 2)
def put(n, b): open(S + n + ".new", "wb").write(b); os.replace(S + n + ".new", S + n); print(f"{n}: {len(b) / 1e6:.2f} MB")
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode()
put("terrain.f32", D.terrain.astype("<f4").tobytes())
# ---- what the wheels stand on, 1 m pixels, row 0 = south
import rasterio.features as rf; from rasterio.transform import Affine
X0, Y0, X1, Y1 = D.meta["extent"]; W, H = int(X1 - X0), int(Y1 - Y0); CL = ["none", "building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement", "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed", "wood", "grass", "bare", "industrial", "yard"]
A = np.zeros((H, W), "u1")
for c, v in D.cells.items():
    b = v["bounds"]; sh = [(g, CL.index(k)) for k, g in surfaces(c).items() if not g.is_empty and k in CL]
    if sh: h, w = int(b[3] - b[1]), int(b[2] - b[0]); A[int(b[1] - Y0):int(b[3] - Y0), int(b[0] - X0):int(b[2] - X0)] = rf.rasterize(sh, (h, w), transform=Affine(1, 0, b[0], 0, 1, b[1]), dtype="uint8")
put("surf.bin", A.tobytes())
put("lite.json", J(dict(terrain=D.meta["terrain"], surf=dict(x0=X0, y0=Y0, step=1, cols=W, rows=H, classes=CL), attribution=D.meta["attribution"], buildings=[dict(id=b.id, r=b.ring, h=b.height, l=b.levels, **({"a": b.addr} if b.addr else {}), **({"n": b.name} if b.name else {}), **({} if b.height_src.startswith("osm") else {"e": 1})) for b in D.buildings])))
# ---- what a car drives on and bumps into
put("drive.json", J(R.drive_json()))
