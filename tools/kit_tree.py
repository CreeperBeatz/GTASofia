"""Trees of the kit: grows a branch skeleton into a species' crown shape and hangs leaf cards (pictures of real branch ends, see kit_twigs.py) on it.
kit_tree.py OUTDIR [name,...]   writes OUTDIR/NAME_LOD.npz for lod 0, 1: material names and arrays (P, N, UV, C). z up, foot at the origin."""
import sys, math, json, numpy as np
from scipy.spatial import cKDTree
norm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
S = 16.0                                                                 # UVs are stored times 16 (material size 16), because tiles keep 3 decimals
G = 3; CELL = {}                                                         # leaf atlases: 3 x 3 pictures of 1/3 each
for a, names in (("kit_leaf", "small0 small1 small2 isl0 isl1 isl2 jac0 jac1 jac2".split()), ("kit_leaf2", "fir0 fir1 fir2 pine0 pine1 pine2 sea0 sea1 thu0".split()), ("kit_leaf3", "Bsmall0 Bsmall1 Bisl0 Bisl1 Bjac0 Bjac1 Bsea0 Bpine0 Bfir0".split())):
    for i, n in enumerate(names): CELL[n] = (a, (i % G) / G, (i // G) / G)
# profile: crown radius (share of r) from the lowest branch (0) to the top (1)
SP = {
 "lime":     dict(h=16, base=2.6, r=4.6, prof=[(0, .55), (.12, .9), (.3, 1), (.55, .86), (.8, .52), (1, .08)], tw="small", sz=1.75, n=503, bark="#6d6459", tr=.23, tint=(.92, .97, .84), up=.25),
 "lime_b":   dict(h=14, base=2.4, r=4.3, prof=[(0, .5), (.15, .88), (.4, 1), (.65, .84), (.88, .45), (1, .12)], tw="small", sz=1.7, n=491, bark="#6d6459", tr=.2, tint=(.94, .98, .84), up=.2, seed=5),
 "chestnut": dict(h=15, base=2.8, r=5.2, prof=[(0, .6), (.15, .95), (.4, 1), (.7, .82), (.9, .48), (1, .1)], tw="small", sz=2.15, n=468, bark="#5d5348", tr=.27, tint=(.82, .9, .76), up=.15),
 "plane":    dict(h=21, base=5.0, r=7.0, prof=[(0, .45), (.2, .9), (.45, 1), (.7, .85), (.9, .5), (1, .15)], tw="isl", sz=2.7, n=503, bark="#9b9180", tr=.36, tint=(.98, .98, .88), up=.3),
 "maple":    dict(h=12, base=2.5, r=4.0, prof=[(0, .5), (.18, .92), (.45, 1), (.72, .8), (.92, .42), (1, .1)], tw="isl", sz=1.75, n=479, bark="#6b6054", tr=.18, tint=(.86, .95, .82), up=.3),
 "oak":      dict(h=17, base=3.4, r=6.2, prof=[(0, .5), (.2, .95), (.5, 1), (.75, .82), (.93, .5), (1, .2)], tw="isl", sz=2.3, n=514, bark="#57504a", tr=.34, tint=(.8, .88, .74), up=.1, seed=3),
 "ash":      dict(h=15, base=4.0, r=4.8, prof=[(0, .3), (.2, .75), (.5, 1), (.75, .85), (.93, .48), (1, .15)], tw="jac", sz=2.3, n=432, bark="#776d60", tr=.22, tint=(.86, .95, .8), up=.35),
 "ash_b":    dict(h=12, base=3.4, r=4.2, prof=[(0, .35), (.25, .85), (.55, 1), (.8, .7), (1, .2)], tw="jac", sz=2.1, n=386, bark="#6a5f52", tr=.18, tint=(.92, 1, .86), up=.25, seed=8, lean=.5),
 "birch":    dict(h=14, base=2.8, r=2.9, prof=[(0, .55), (.2, 1), (.45, .95), (.7, .66), (.9, .3), (1, .06)], tw="small", sz=1.35, n=468, bark="#dcd8cf", tr=.13, tint=(.94, 1, .9), up=-.25, leader=1),
 "poplar":   dict(h=24, base=1.6, r=2.1, prof=[(0, .5), (.1, .85), (.3, 1), (.6, .88), (.85, .52), (1, .1)], tw="isl", sz=1.7, n=520, bark="#6f675b", tr=.27, tint=(.84, .95, .8), up=1.6, leader=1),
 "poplar_b": dict(h=24, base=5.0, r=5.6, prof=[(0, .45), (.2, .85), (.45, 1), (.7, .86), (.9, .5), (1, .12)], tw="sea", sz=2.2, n=520, bark="#857c6e", tr=.34, tint=(.84, .9, .78), up=.5, leader=1),
 "willow":   dict(h=11, base=2.4, r=5.0, prof=[(0, .75), (.2, 1), (.5, .98), (.75, .8), (.93, .45), (1, .15)], tw="small", sz=1.7, n=503, bark="#675d50", tr=.28, tint=(.92, .98, .86), up=-.9),
 "fruit":    dict(h=5, base=1.3, r=2.1, prof=[(0, .5), (.2, .95), (.5, 1), (.8, .7), (1, .25)], tw="sea", sz=1.0, n=315, bark="#5f554a", tr=.1, tint=(.82, .92, .76), up=.3),
 "street":   dict(h=6.5, base=2.2, r=1.7, prof=[(0, .5), (.2, .95), (.5, 1), (.8, .65), (1, .2)], tw="small", sz=1.0, n=292, bark="#7b7063", tr=.07, tint=(.95, 1, .86), up=.5, leader=1, stake=1),
 "pine":     dict(h=17, base=6.5, r=4.1, prof=[(0, .4), (.15, .8), (.45, 1), (.7, .9), (.9, .6), (1, .25)], tw="pine", sz=2.0, n=491, bark="#85624a", tr=.23, tint=(.95, 1, .9), up=.2, leader=1, flat=1),
 "spruce":   dict(h=18, base=.9, r=3.3, conic=1, tw="fir", sz=1.9, n=520, bark="#5c4f43", tr=.2, tint=(.84, .94, .88)),
 "spruce_b": dict(h=11, base=.5, r=2.5, conic=1, tw="fir", sz=1.6, n=468, bark="#5c4f43", tr=.13, tint=(.84, .96, .97), seed=4),
 "thuja":    dict(h=5.5, base=.1, r=1.0, prof=[(0, .75), (.15, 1), (.5, .92), (.8, .55), (1, .05)], tw="fir", sz=.95, n=386, bark="#5c4f43", tr=.07, tint=(.8, .92, .78), up=2.2, leader=1),
 "shrub":    dict(h=1.7, base=.08, r=1.15, prof=[(0, .6), (.25, 1), (.6, .9), (.85, .55), (1, .2)], tw="sea", sz=.7, n=234, bark="#5f554a", tr=.03, tint=(.8, .9, .74), up=.6, multi=1),
 "shrub_b":  dict(h=2.6, base=.1, r=1.3, prof=[(0, .5), (.25, .9), (.6, 1), (.85, .65), (1, .25)], tw="small", sz=.8, n=269, bark="#5f554a", tr=.035, tint=(.88, .95, .8), up=.8, multi=1, seed=2),
}
def grow(s, r):
    """Space colonisation: nodes (xyz), parents."""
    h, b, R = s["h"], s["base"], s["r"]; pz, pr = zip(*s["prof"]); R = max(R - s["sz"] * .5, R * .45); h = h - s["sz"] * (.45 if s.get("up", 0) >= 0 else .1); b = b + s["sz"] * .25; Rz = lambda t: np.interp(t, pz, pr) * R; n = 900; t = r.uniform(0, 1, n * 6); keep = r.random(n * 6) < (Rz(t) / R) ** 2; t = t[keep][:n]; f = r.random(len(t)) ** .36; a = r.uniform(0, 2 * math.pi, len(t))
    lobes = 1 + .16 * np.cos(2 * a + r.uniform(0, 6) + 3 * t) + .13 * np.cos(3 * a + r.uniform(0, 6) - 4 * t) + .08 * np.cos(5 * a + 7 * t + r.uniform(0, 6)); rr = Rz(t) * f * lobes; A = np.column_stack([rr * np.cos(a), rr * np.sin(a), b + (h - b) * t])
    st = max(.16, h / 34); P = [np.array([0, 0, 0.])]; par = [-1]; top = b + (h - b) * (.93 if s.get("leader") else .3); d = np.array([s.get("lean", .04 if s.get("leader") else .12) * r.normal() * .3, s.get("lean", .04 if s.get("leader") else .12) * r.normal() * .3, 1.0]); p = P[0]
    if s.get("multi"):
        for k in range(7): a0 = k * .9 + r.uniform(-.3, .3); P.append(np.array([.12 * math.cos(a0), .12 * math.sin(a0), .12])); par.append(0)
    else:
        while p[2] < top: d = norm(d + np.r_[r.normal(0, .05 if not s.get("leader") else .03, 2) - (p[:2] * .06 if s.get("leader") else 0), .06]); p = p + d * st; P.append(p); par.append(len(P) - 2)
    P = list(P); alive = np.ones(len(A), bool); bias = np.array([0, 0, .18 + .3 * max(0, s.get("up", 0)) * .5])
    for it in range(160):
        Q = np.array(P); T = cKDTree(Q); I = np.flatnonzero(alive)
        if not len(I): break
        di, ni = T.query(A[I]); k = di < st * 1.35; alive[I[k]] = False; I, di, ni = I[~k], di[~k], ni[~k]
        if not len(I): break
        ok = di < max(R * 1.2, 4 * st) if it > 2 else di < 1e9; v = norm(A[I] - Q[ni]); s2 = np.zeros_like(Q); np.add.at(s2, ni[ok], v[ok]); j = np.flatnonzero(np.bincount(ni[ok], minlength=len(Q))); new = Q[j] + st * norm(norm(s2[j]) + bias + r.normal(0, .12, (len(j), 3)))
        dn, _ = T.query(new); g = dn > st * .55
        if not g.any(): break
        for q, pp in zip(new[g], j[g]): P.append(q); par.append(int(pp))
        if len(P) > 4000: break
    return np.array(P), np.array(par), st
def radii(P, par, tr):
    w = np.zeros(len(P)); ch = np.bincount(par[1:], minlength=len(P)); w[ch == 0] = 1
    for i in range(len(P) - 1, 0, -1): w[par[i]] += w[i]
    rad = w ** .46; return rad / rad[0] * tr, ch
def tube(P, R, k, col, uvs=.5):
    n = len(P); T = norm(np.gradient(P, axis=0)); a = np.array([1., 0, 0]); ring = []
    for i in range(n): u = norm(np.cross(T[i], a)) if abs(T[i] @ a) < .95 else norm(np.cross(T[i], [0, 1., 0])); v = np.cross(T[i], u); t = np.arange(k + 1) * 2 * math.pi / k; ring.append((P[i] + R[i] * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v), np.cos(t)[:, None] * u + np.sin(t)[:, None] * v))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; c = max(1, round(2 * math.pi * R[0] / 1.2)) * 1.2; X, N, U = [], [], []
    for i in range(n - 1):
        (a0, n0), (a1, n1) = ring[i], ring[i + 1]
        for j in range(k):
            X += [a0[j], a0[j + 1], a1[j + 1], a0[j], a1[j + 1], a1[j]]; N += [n0[j], n0[j + 1], n1[j + 1], n0[j], n1[j + 1], n1[j]]; u0, u1 = j / k * c, (j + 1) / k * c; U += [(u0, L[i]), (u1, L[i]), (u1, L[i + 1]), (u0, L[i]), (u1, L[i + 1]), (u0, L[i + 1])]
    return np.array(X), np.array(N), np.array(U), np.tile(col, (len(X), 1))
def cards(pos, dr, side, size, cell, nrm, shade, tint, foot=.14, asp=1.0):
    """Quads: up = dr, across = side; foot = part of the card below the branch end."""
    n = len(pos); u = side * (size[:, None] / 2); v = dr * (size[:, None] * asp); o = pos - v * foot; a, b, c, d = o - u, o + u, o + u + v, o - u + v; X = np.stack([a, b, c, a, c, d], 1).reshape(-1, 3); cu = np.array([CELL[q][1:] for q in cell]); fl = np.random.default_rng(1).random(n) < .5; e = .006; w = 1 / G
    x0 = np.where(fl, cu[:, 0] + w - e, cu[:, 0] + e); x1 = np.where(fl, cu[:, 0] + e, cu[:, 0] + w - e); y0, y1 = cu[:, 1] + w - e, cu[:, 1] + e; U = np.stack([np.column_stack(q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1))], 1).reshape(-1, 2) * S
    N = norm(nrm); C = (np.array(tint)[None] * shade[:, None]).clip(0, 1); sh = np.array([.9, .9, 1.0, .9, 1.0, 1.0])
    return CELL[cell[0]][0], X, np.repeat(N, 6, 0), U, (np.repeat(C, 6, 0) * np.tile(sh, n)[:, None]).clip(0, 1)
hexc = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def build(name):
    s = SP[name]; r = np.random.default_rng(s.get("seed", 1) * 1000 + sum(map(ord, name.split("_")[0]))); out = {}; col = hexc(s["bark"])
    h, b, R = s["h"], s["base"], s["r"]; cen = np.array([0, 0, b + (h - b) * .42]); half = np.array([R, R, (h - b) * .56])
    if s.get("conic"): sk = None
    else: P, par, st = grow(s, r); rad, ch = radii(P, par, s["tr"]); cen[:2] = P[:, :2].mean(0); sk = 1
    for lod in (0, 1):
        geo = []
        if sk:
            kids = [[] for _ in P]; [kids[par[i]].append(i) for i in range(1, len(P))]; chains = []; stack = [(0, None)]          # split in chains: always follow the thickest child
            while stack:
                i, pa = stack.pop(); c = [pa] if pa is not None else []; c.append(i)
                while kids[i]: k = sorted(kids[i], key=lambda q: -rad[q]); [stack.append((q, i)) for q in k[1:]]; i = k[0]; c.append(i)
                chains.append(c)
            score = lambda c: rad[c[1 if len(c) > 1 else 0]] * len(c) ** .7; chains = [chains[0]] + sorted(chains[1:], key=score, reverse=True); budget = 430 if lod == 0 else 40; used = 0
            for q, c in enumerate(chains):
                if len(c) < 3: continue
                m = len(c); full = q == 0; segs = (6 if full else 3 if m > 7 else 2) if lod == 0 else (3 if full else 1); I = np.unique(np.round(np.linspace(0, m - 1 - (1 if m > 5 and not full else 0), segs + 1)).astype(int)); k = (7 if full else 4 if rad[c[1]] > .06 * (h / 16) else 3) if lod == 0 else (4 if full else 3); t = 2 * k * (len(I) - 1)
                if used + t > budget: continue
                used += t; X = P[[c[i] for i in I]].copy(); rr = rad[[c[i] for i in I]].copy(); rr = np.maximum(rr, .008)
                if full: rr[0] *= 1.35; X[0, 2] -= .25
                geo.append(("bark", *tube(X, rr, k, col * (1 if full else .9))))
            nodes = np.flatnonzero((rad < .34 * s["tr"]) & (P[:, 2] > b * .75)) if not s.get("multi") else np.arange(1, len(P)); d0 = norm(P - P[np.maximum(par, 0)] + 1e-9)
            rel = np.linalg.norm((P - cen) / half, axis=1); n = s["n"] if lod == 0 else 50; Q = P[nodes]; w = (.35 + np.clip(rel[nodes], 0, 1.1)) ** 1.5 * (1 + .6 * (ch[nodes] == 0)); pick = [int(r.integers(len(Q)))]; dist = np.linalg.norm(Q - Q[pick[0]], axis=1)  # spread evenly, ends first
            for _ in range(min(n, 9 * len(Q)) - 1): i = int(np.argmax(dist * w)); pick.append(i); dist = np.minimum(dist, np.linalg.norm(Q - Q[i], axis=1)) if dist[i] > 0 else np.ones(len(Q)) * r.random(len(Q))
            I = nodes[np.array(pick)]; p = P[I] + r.normal(0, st * .3, (len(I), 3)); out_ = norm((p - cen) / half); dr = norm(d0[I] * .7 + out_ * .7 + np.array([0, 0, s.get("up", 0)]) + r.normal(0, .28, (len(I), 3)))
            if s.get("flat"): dr[:, 2] = dr[:, 2] * .5 + .12; dr = norm(dr)
            sd = np.cross(dr, out_ + r.normal(0, .75, (len(I), 3))); sd = norm(sd); size = s["sz"] * (1 if lod == 0 else 2.15) * r.uniform(.8, 1.2, len(I)); foot = .16 if lod == 0 else .36
            rl = np.linalg.norm((p + dr * size[:, None] * .4 - cen) / half, axis=1); sh = (.66 + .34 * np.clip((rl - .35) / .6, 0, 1)) * (.86 + .14 * np.clip((p[:, 2] - b) / (h - b) * 1.6, 0, 1)) * r.uniform(.93, 1.0, len(I))
            nr = norm((p + dr * size[:, None] * .4 - cen) / half) + np.array([0, 0, .35]) + r.normal(0, .18, (len(I), 3)); cell = [s["tw"] + str(int(q)) for q in r.integers(0, 3 if s["tw"] != "sea" else 2, len(I))]
            if lod == 0: geo.append(cards(p, dr, sd, size, cell, nr, sh, s["tint"], foot)); last = (p, dr, size, rl, cell)
            else:
                p0, d0_, z0_, rl0, _ = last; c0 = p0 + d0_ * z0_[:, None] * .4; o = np.flatnonzero(rl0 > np.percentile(rl0, 38)); n = 84; Q = c0[o]; pick = [int(np.argmax(Q[:, 2]))]; dist = np.linalg.norm(Q - Q[pick[0]], axis=1)      # evenly over the outside of the same crown
                for _ in range(n - 1): i = int(np.argmax(dist)); pick.append(i); dist = np.minimum(dist, np.linalg.norm(Q - Q[i], axis=1))
                q = Q[pick]; ou = norm((q - cen) / half * half.mean()); area = 2.35 * math.sqrt(4 * math.pi * (half[0] * half[0] * half[2]) ** (2 / 3) / n); size = np.clip(area, 1.1 * s["sz"], 2.6 * s["sz"]) * (1.2 if s["tw"] == "sea" else .92) * r.uniform(.88, 1.12, n); face = np.arange(n) % 5 < 4
                upv = np.array([0, 0, 1.]) + r.normal(0, .2, (n, 3)); fn = norm(ou + r.normal(0, .25, (n, 3))); sd1 = norm(np.cross(upv, fn)); dr1 = np.cross(fn, sd1); dr2 = norm(ou + [0, 0, .25 + .5 * max(s.get("up", 0), -.6)] + r.normal(0, .2, (n, 3))); sd2 = norm(np.cross(dr2, r.normal(0, 1, (n, 3)))); dr = np.where(face[:, None], dr1, dr2); sd = np.where(face[:, None], sd1, sd2); q = q - ou * (size * .12)[:, None]
                lim = np.percentile(np.linalg.norm((p0 + d0_ * z0_[:, None] * .85 - cen) / half, axis=1), 93)                                                  # no card reaches out of the crown of the near model
                tip = np.max([np.linalg.norm((q + a * dr * size[:, None] * .46 + b_ * sd * size[:, None] * .46 - cen) / half, axis=1) for a, b_ in ((1, 1), (1, -1), (-1, 1), (-1, -1), (1, 0), (0, 1), (0, -1))], axis=0); q = q - ou * (np.clip(tip - lim, 0, .5) * half.mean())[:, None]
                rl = np.linalg.norm((q - cen) / half, axis=1); sh = (.8 + .2 * np.clip((rl - .35) / .6, 0, 1)) * (.86 + .14 * np.clip((q[:, 2] - b) / (h - b) * 1.6, 0, 1)); nb = dict(small=2, isl=2, jac=2).get(s["tw"], 1); geo.append(cards(q - dr * size[:, None] * .5, dr, sd, size, [f"B{s['tw']}{int(k)}" for k in r.integers(0, nb, n)], ou + np.array([0, 0, .35]) + r.normal(0, .12, (n, 3)), sh, s["tint"], 0))
        else:
            tz = np.linspace(-.2, h * .97, 6 if lod == 0 else 3); geo.append(("bark", *tube(np.column_stack([tz * 0, tz * 0, tz]), s["tr"] * np.clip(1.1 - tz / h, .06, 1.2), 6 if lod == 0 else 4, col))); n = s["n"] if lod == 0 else 58; sc = 1 if lod == 0 else 2.1
            t = (np.arange(n) + .5) / n; z = h - (h - b) * t ** .62; z = z - np.abs(r.normal(0, .12, n)); Rz = np.maximum(.18, R * (np.maximum(h - z, 0) / (h - b)) ** .86) * r.uniform(.86, 1.1, n); az = np.arange(n) * 2.39996 + r.normal(0, .25, n); inner = r.random(n) < .3; f = np.where(inner, r.uniform(.15, .45, n), 1.0)
            e = np.column_stack([np.cos(az), np.sin(az), 0 * az]); size = np.minimum(s["sz"] * sc, .5 * sc * s["sz"] + Rz * .6) * r.uniform(.85, 1.15, n); dz = -.42 + .75 * (np.maximum(z - b, 0) / (h - b)) ** 2.5; dr = norm(e + np.column_stack([0 * az, 0 * az, dz])); ro = r.normal(0, .5, n); tang = np.column_stack([-np.sin(az), np.cos(az), 0 * az]); sd = norm(tang * np.cos(ro)[:, None] + np.cross(dr, tang) * np.sin(ro)[:, None]); p = e * (np.maximum(Rz - size * .86, 0) * f)[:, None]; p[:, 2] = z + .12 * size
            topk = z > h - .09 * h; dr[topk] = norm(e[topk] * .35 + [0, 0, 1.]); sd[topk] = tang[topk]; p[topk, 2] -= size[topk] * .55
            sh = np.where(inner, .68, .95) * (.86 + .14 * (z - b) / (h - b)) * r.uniform(.93, 1, n); nr = norm(e * .9 + np.array([0, 0, .6]) + r.normal(0, .12, (n, 3))); geo.append(cards(p, dr, sd, size, [s["tw"] + str(int(q)) for q in r.integers(0, 3, n)] if lod == 0 else ["Bfir0"] * n, nr, sh, s["tint"], .05))
        if s.get("stake") and lod == 0:
            for q in (-1, 1): geo.append(("wood", *tube(np.array([[0, q * .5, -.1], [0, q * .42, 2.0]]), [.04, .035], 4, hexc("#8c7352"))))
        M = {}
        for m, X, N, U, C in geo: M.setdefault(m, []).append((X, N, U, C))
        out[lod] = {m: [np.concatenate([g[i] for g in v]) for i in range(4)] for m, v in M.items()}
    return out
def chunks(o):
    """Pieces of finished crowns (several metres) as seen from outside: the pictures for the big cards of lod 1."""
    for nm, t, k in (("Bsmall0", "lime", 1), ("Bsmall1", "maple@small", 2), ("Bisl0", "oak", 1), ("Bisl1", "maple", 2), ("Bjac0", "ash", 1), ("Bjac1", "ash_b", 2), ("Bsea0", "oak@sea", 2), ("Bpine0", "pine", 1), ("Bfir0", "spruce", 1)):
        t, _, tw = t.partition("@"); s0 = dict(SP[t])
        if tw: SP[t]["tw"] = tw
        B = build(t)[0]; SP[t] = s0; a = next(m for m in B if m.startswith("kit_leaf")); P, N, U, C = B[a]; q = P.reshape(-1, 6, 3); c = q.mean(1); r = np.random.default_rng(k); sz = s0["sz"]; cen = c.mean(0); rad = np.linalg.norm((c - cen) / np.ptp(c, 0), axis=1)
        if t == "spruce": z = s0["h"] * .45; az = 0.7; i = np.argmin(np.linalg.norm(c - [math.cos(az) * 1.2, math.sin(az) * 1.2, z], axis=1)); out_ = np.array([math.cos(az + 1.57), math.sin(az + 1.57), 0]); R = sz * 1.05
        else: i = r.choice(np.flatnonzero((rad > np.percentile(rad, 60)) & (np.abs(c[:, 2] - cen[2]) < np.ptp(c[:, 2]) * .22))); out_ = norm((c[i] - cen) * [1, 1, .4]); R = sz * 1.15
        x = norm(np.cross([0, 0, 1.], out_)); y = np.cross(out_, x); M = np.stack([x, y, out_], 1); L = (c - c[i]) @ M; th = np.arctan2(L[:, 1], L[:, 0]); lim = R * (.86 + .14 * np.cos(3 * th + k) * np.cos(2 * th)); sel = (np.hypot(L[:, 0], L[:, 1]) < lim - sz * .28) & (np.abs(L[:, 2]) < R * 1.1); gn = norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])) @ out_; sel &= np.abs(gn) > (.38 if t != 'spruce' else .12); dep = np.clip((L[:, 2] / R + 1) / 2, 0, 1); X = (q[sel] - c[i]) @ M
        np.savez(f"{o}/{nm}.npz", mats=np.array([a]), P0=X.reshape(-1, 3), N0=np.tile([0, 0, 1.], (sel.sum() * 6, 1)), U0=U.reshape(-1, 6, 2)[sel].reshape(-1, 2), C0=np.repeat((.84 + .16 * dep[sel])[:, None], 6, 0) * np.ones(3), R=R * 1.04); print(nm, int(sel.sum()), "cards")
if __name__ == "__main__" and sys.argv[1] == "chunks":
    import os; os.makedirs(sys.argv[2], exist_ok=True); chunks(sys.argv[2])
elif __name__ == "__main__":
    import os
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    for n in (sys.argv[2].split(",") if len(sys.argv) > 2 else SP):
        B = build(n)
        for l, M in B.items(): np.savez_compressed(f"{o}/{n}_{l}.npz", mats=np.array(list(M)), **{f"{k}{i}": a.astype("f4") for i, v in enumerate(M.values()) for k, a in zip("PNUC", v)})
        print(n, {l: sum(len(v[0]) // 3 for v in M.values()) for l, M in B.items()}, "height %.1f" % max(v[0][:, 2].max() for v in B[0].values()), "width %.1f" % max(np.ptp(v[0][:, 0]) for v in B[0].values()))
