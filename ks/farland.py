"""Landscape around the city as a few tiles: python -m ks.farland -> site/t/far*.bin + site/far.json. Heights: city/far_terrain.npy (Copernicus DEM), colours: ESA WorldCover 2021 (CC BY 4.0).
Squares of 1 km on the area grid; only the 200 m cells that the city does not have itself are filled, everything has a skirt, so no gaps show."""
import os, json, gzip, hashlib
import numpy as np
SITE, CITY = os.environ.get("KS_SITE", "/srv/krasno/site"), "/srv/krasno/city"; RAW = "/srv/krasno/raw/city/worldcover.tif"; N = 4; PX = 1280
CRS = "+proj=tmerc +lat_0=42.6775 +lon_0=23.2885 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m"
def landcover():
    """Class picture 10 m in the local frame, row 0 = south, origin -26000, -28000 (downloaded once)"""
    import rasterio
    from rasterio.warp import reproject, Resampling
    from rasterio.windows import from_bounds
    from rasterio.transform import Affine
    f = RAW[:-4] + ".npy"
    if not os.path.exists(f):
        with rasterio.Env(GDAL_HTTP_USERAGENT="Mozilla/5.0", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open("/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42E021_Map.tif") as s:
            w = from_bounds(22.93, 42.40, 23.75, 42.99, s.transform); a = s.read(1, window=w); o = np.zeros((6000, 6000), "u1"); reproject(a, o, src_transform=s.window_transform(w), src_crs=s.crs, dst_transform=Affine(10, 0, -26000, 0, 10, -28000), dst_crs=CRS, resampling=Resampling.nearest); np.save(f, o)
    return np.load(f)
def main():
    from scipy.ndimage import map_coordinates, gaussian_filter
    from PIL import Image
    from ks import bake as BK
    from ks.tile import Tile
    from ks.cells import gridindex
    M = json.load(open(CITY + "/far_terrain.json")); Z = np.load(CITY + "/far_terrain.npy").astype("f4"); cells = {tuple(map(int, c[1:].split("_"))) for r in json.load(open(CITY + "/index.json"))["regions"].values() for c in r["cells"]}; L = landcover()
    H = lambda x, y: map_coordinates(Z, [(np.asarray(y) - M["y0"]) / M["step"], (np.asarray(x) - M["x0"]) / M["step"]], order=1, mode="nearest")
    A = {(i // 5, j // 5) for i, j in cells}; a0 = np.array(sorted(A)); rng = np.random.default_rng(5); size = 60000 // N; out = []; K0, K1 = int((M["x0"] + 1800) // 1000) + 1, int((M["y0"] + 1600) // 1000) + 1; nb = 58 // N + 1; tot = [0, 0]
    noise = sum(w * np.asarray(Image.fromarray(rng.normal(size=(k, k)).astype("f4")).resize((6000, 6000), Image.BICUBIC)) for k, w in ((60, .5), (400, .6), (3000, .45)))
    COL = {10: (62, 79, 43), 20: (98, 104, 62), 30: (118, 123, 74), 40: (128, 126, 78), 50: (124, 117, 107), 60: (140, 131, 112), 70: (200, 200, 200), 80: (84, 104, 112), 90: (92, 108, 66), 95: (70, 90, 50), 100: (120, 122, 88), 0: (118, 120, 76)}; T = np.zeros((256, 3), "f4")
    for k, c in COL.items(): T[k] = c
    pic = T[L]; f = np.asarray(Image.fromarray(rng.random((260, 260)).astype("f4")).resize((6000, 6000), Image.NEAREST)); crop = L == 40; pic[crop] += ((f[crop] - .5)[:, None] * np.array([46, 24, 30])); gy, gx = np.meshgrid(np.arange(6000) * 10 - 28000 + 5, np.arange(6000) * 10 - 26000 + 5, indexing="ij"); z = H(gx.ravel(), gy.ravel()).reshape(6000, 6000) + 580; d = np.hypot(*np.gradient(gaussian_filter(z, 4), 10)); top = np.clip((z - 1750) / 250, 0, 1)[..., None]; pic = pic * (1 - top) + np.array([126, 130, 92]) * top; rock = np.clip((d - .55) / .25, 0, .7)[..., None] * (L != 10)[..., None]; pic = pic * (1 - rock) + np.array([132, 128, 118]) * rock
    pic = np.clip(pic + (noise * np.where(L == 10, 7, 8))[..., None] * (1, .95, .8), 0, 255).astype("u1")
    for pj in range(N):
        for pi in range(N):
            P, Nn, I, n0 = [], [], [], 0
            for bj in range(K1 + pj * nb, K1 + pj * nb + nb):
                for bi in range(K0 + pi * nb, K0 + pi * nb + nb):
                    x0, y0 = -1800 + 1000 * bi, -1600 + 1000 * bj
                    if x0 + 1000 > M["x0"] + 60000 or y0 + 1000 > M["y0"] + 60000: continue
                    dist = float(np.abs(a0 - (bi, bj)).max(1).min()); parts = [(x0, y0, 1000, 100 if dist < 7 else 200 if dist < 14 else 250)]
                    if (bi, bj) in A: parts = [(x0 + 200 * i, y0 + 200 * j, 200, 50) for i in range(5) for j in range(5) if (bi * 5 + i, bj * 5 + j) not in cells]
                    for x, y, s, st in parts:
                        n = s // st + 1; X, Y = np.meshgrid(x + np.arange(n) * st, y + np.arange(n) * st); h = H(X, Y) - .3; e = 60; g = np.stack([H(X - e, Y) - H(X + e, Y), H(X, Y - e) - H(X, Y + e), np.full(X.shape, 2. * e)], -1); g /= np.linalg.norm(g, axis=-1)[..., None]; V = np.stack([X, Y, h], -1).reshape(-1, 3); g = g.reshape(-1, 3); T1, S1, rim = gridindex(n)
                        P += [V, V[rim] - (0, 0, 15 + st * .15)]; Nn += [g, g[rim]]; I.append(np.vstack([T1, S1]) + n0); n0 += len(V) + len(rim)
            if not P: continue
            P = np.concatenate(P); g = np.concatenate(Nn); lo = P[:, :2].min(0); hi = P[:, :2].max(0); sz = float((hi - lo).max()); U = np.clip(np.round((P[:, :2] - lo) / sz * 65535), 0, 65535).astype("<u2"); a = ((lo - (M["x0"], M["y0"])) / 10); k = int(round(sz / 10)); q = np.zeros((k, k, 3), "u1"); i0, j0 = int(round(a[0])), int(round(a[1])); c = pic[j0:j0 + k, i0:i0 + k]; q[:c.shape[0], :c.shape[1]] = c
            q = np.asarray(Image.fromarray(q).resize((PX, PX), Image.LANCZOS)); t = Tile(); C = np.full((len(P), 4), 255, "u1"); C[:, 3] = 0; t.image("g", BK.webp(q, 76), PX, PX); t.add("fg", np.round(P * 1000).astype("<i4"), np.round(g * 127).astype("i1"), U, C, np.concatenate(I).reshape(-1).astype("<u4")); p = f"{SITE}/t/far_tmp.new"; r = t.done(p); h = hashlib.sha1(open(p, "rb").read()).hexdigest()[:14]; fn = f"t/far_{h}.bin"; os.replace(p, f"{SITE}/{fn}"); out.append(dict(f=[fn, int(t.tris), os.path.getsize(f"{SITE}/{fn}"), int(t.raw)], b=[*map(float, lo), *map(float, hi), round(float(P[:, 2].min()), 1), round(float(P[:, 2].max()), 1)])); tot[0] += t.tris; tot[1] += out[-1]["f"][2]
    s = json.dumps(dict(tiles=out), separators=(",", ":")).encode(); open(SITE + "/far.json.gz", "wb").write(gzip.compress(s)); open(SITE + "/far.json.new", "wb").write(s); os.replace(SITE + "/far.json.new", SITE + "/far.json"); print(len(out), "tiles", tot)
if __name__ == "__main__": os.nice(10); main()
