"""Surroundings of the city (mountains, plain) as two coarse height grids for the website: site/data/far.bin + far.json."""
import json, os, glob, numpy as np, rasterio
from rasterio.warp import transform as tf
from scipy.ndimage import uniform_filter
S = "/srv/krasno/site/data/"; CRS = "+proj=tmerc +lat_0=42.6775 +lon_0=23.2885 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m"
F = [rasterio.open(f) for f in sorted(glob.glob("/srv/krasno/raw/city/cop_N42*.tif"))]
def grid(x0, y0, step, cols, rows):
    X, Y = np.meshgrid(x0 + step * np.arange(cols), y0 + step * np.arange(rows)); lo, la = tf(CRS, "EPSG:4326", X.ravel(), Y.ravel()); H = np.full(X.size, np.nan); lo, la = np.array(lo), np.array(la)
    for f in F:
        b = f.bounds; k = (lo >= b.left) & (lo < b.right) & (la >= b.bottom) & (la < b.top); a = f.read(1)
        if step >= 500: a = uniform_filter(a, 7)                      # single tall houses do not matter
        r, c = rasterio.transform.rowcol(f.transform, lo[k], la[k]); H[k] = a[np.clip(r, 0, a.shape[0] - 1), np.clip(c, 0, a.shape[1] - 1)]
    H = np.nan_to_num(H, nan=700) - 580; return dict(x0=x0, y0=y0, step=step, cols=cols, rows=rows), np.clip(H * 10, -32000, 32000).astype("<i2").tobytes()
P = [grid(-36000, -42000, 500, 157, 145), grid(-16000, -20000, 125, 209, 129)]                      # whole basin; Vitosha and Lyulin finer
open(S + "far.bin", "wb").write(b"".join(p[1] for p in P)); json.dump({"grids": [p[0] for p in P], "unit": .1}, open(S + "far.json", "w"))
h = np.frombuffer(P[1][1], "<i2") / 10; print("max", h.max() + 580, "min", np.frombuffer(P[0][1], "<i2").min() / 10 + 580, os.path.getsize(S + "far.bin"))
