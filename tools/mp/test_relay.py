"""Tests for relay.py: test_relay.py load|bad|players|types [port] [players], or crowd PORT places.json SECONDS   (start a second relay for it: MP_PORT=8191 python relay.py)
load ... players: the watchers fly, let others see them and keep the player list open (VIEW of 9 bytes, flags 1 + 4)."""
import os, sys, asyncio, struct, time, math, random, secrets
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8191; URL = f"ws://127.0.0.1:{PORT}/live"; O = "https://maps.karaoke.rodeo"; CAR = struct.Struct("<BHiiihhhhbBB")
ms = lambda: int(time.monotonic() * 1000) & 65535
def open_(ip, origin=O, path=None, **k): return connect(path or URL, origin=origin, additional_headers={"CF-Connecting-IP": ip}, compression=None, proxy=None, **k)
def car(x, y, yaw=0., v=12., t=None, col=1): return CAR.pack(1, ms() if t is None else t, int(x * 1000), int(y * 1000), 550000, int(math.remainder(yaw, 2 * math.pi) / math.pi * 32767), 0, 0, int(v * 100), 0, 0, col)
def view(x, y, f=3, what=None, yaw=0, col=0): return struct.pack("<BhhB", 2, int(x), int(y), f) if what is None else struct.pack("<BhhBBBB", 2, int(x), int(y), f, what, yaw & 255, col)
def players(m): return [struct.unpack_from("<HhhBBB", m, o) for o in range(1, len(m), 9)]
def cars(m):
    n, g = struct.unpack_from("<HB", m, 1); o = 4; gone = struct.unpack_from(f"<{g}H", m, o); o += 2 * g; return n, gone, [struct.unpack_from("<HHiiihhhhbBB", m, i) for i in range(o, len(m), 27)]

async def load(nd=200, nw=100, secs=40):
    P = len(sys.argv) > 3 and sys.argv[3] == "players"; R = dict(b=[0] * (nd + nw), late=[], seen=[0] * (nd + nw), pb=[0] * (nd + nw), pn=[0] * (nd + nw), pmax=0); stop = time.monotonic() + secs + 6; t0 = time.monotonic() + 6
    async def one(i):
        drv = i < nd; a = random.random() * 6.28; cx, cy = random.gauss(0, 900), random.gauss(0, 900); r = random.uniform(40, 300); v = random.uniform(6, 20); await asyncio.sleep(random.random() * 4)
        async with open_(f"10.{i >> 8}.{i & 255}.1") as ws:
            async def rx():
                try:
                    async for m in ws:
                        if time.monotonic() < t0: continue
                        R["b"][i] += len(m) + 4
                        if m[0] == 19: R["pb"][i] += len(m) + 4; R["pn"][i] += 1; R["pmax"] = max(R["pmax"], (len(m) - 1) // 9)
                        if m[0] == 17:
                            q = cars(m)[2]; R["seen"][i] = max(R["seen"][i], len(q)); n = ms()
                            if i % 10 == 0: R["late"] += [(n - c[1]) & 65535 for c in q]
                except ConnectionClosed: pass
            k = asyncio.create_task(rx()); me = (lambda: view(cx, cy, 5, 1, i, i % 12)) if P and not drv else (lambda: view(cx, cy, 3 if not drv else 1)); await ws.send(me()); s = time.monotonic()
            while time.monotonic() < stop:
                if drv: w = a + (time.monotonic() - s) * v / r; await ws.send(car(cx + r * math.cos(w), cy + r * math.sin(w), w, v, col=i % 12)); await asyncio.sleep(.1)
                else: await ws.send(me()); await asyncio.sleep(2)
            k.cancel()
    pid = int(os.environ.get("MP_PID", 0)); tick = os.sysconf("SC_CLK_TCK")
    def use(): f = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split(); return (int(f[11]) + int(f[12])) / tick
    async def cpu():
        await asyncio.sleep(6); a = use(); await asyncio.sleep(secs - 2); b = use(); rss = [l for l in open(f"/proc/{pid}/status") if l.startswith("VmHWM")][0].split()[1]; print(f"relay: {100 * (b - a) / (secs - 2):.0f} % of one core, peak memory {int(rss) / 1024:.0f} MB")
    J = await asyncio.gather(*[one(i) for i in range(nd + nw)], *([cpu()] if pid else []), return_exceptions=True); bad = [repr(e) for e in J if isinstance(e, Exception)]; L = sorted(R["late"]); q = lambda p: L[int(len(L) * p)]
    b = sorted(x / secs / 1000 for x in R["b"]); print(f"{nd} drivers, {nw} watchers: to each visitor mean {sum(b) / len(b):.1f} KB/s, most {b[-1]:.1f} KB/s; from a driver {10 * (CAR.size + 8) / 1000:.2f} KB/s; together out {sum(b) / 1000:.2f} MB/s; most cars in one message {max(R['seen'])}"); print(f"delay car -> other visitor (with the 10 per second rhythm): median {q(.5)} ms, 95 % {q(.95)} ms, 99 % {q(.99)} ms, worst {L[-1]} ms of {len(L)}; failed connections {len(bad)} {bad[:2]}")
    if P: w = [(R["pb"][i] / secs / 1000, R["pn"][i] / secs) for i in range(nd, nd + nw)]; print(f"player list: {sum(a for a, _ in w) / nw:.2f} KB/s to each list watcher, {sum(b for _, b in w) / nw:.2f} lists per second, most entries in one list {R['pmax']}")

async def crowd(file, secs):
    """Cars at given places [[x, y, z, yaw], ...], each moving a few metres to and fro on its lane: for pictures and frame rates."""
    import json
    async def one(i, x, y, z, yaw):
        async with open_(f"10.20.{i}.1") as ws:
            async def rx():
                async for _ in ws: pass
            k = asyncio.create_task(rx()); s = time.monotonic()
            while time.monotonic() < s + secs:
                a = (time.monotonic() - s) * .8 + i; d = 2.5 * math.sin(a); v = 2. * math.cos(a); b = bytearray(car(x - math.sin(yaw) * d, y + math.cos(yaw) * d, yaw, v, col=i % 12)); struct.pack_into("<i", b, 11, int(z * 1000)); b[24] = (a % 6.28 > 3) + 2 * (v < 0); b[23] = int(90 * math.sin(a * .7)) & 255; await ws.send(bytes(b)); await asyncio.sleep(.1)
            await ws.send(b"\x03"); k.cancel()
    await asyncio.gather(*[one(i, *p) for i, p in enumerate(json.load(open(file)))])

async def players_():
    """Who is in the player list: drivers, visible flyers and walkers; never hidden visitors or old pages that send the short VIEW."""
    ok = lambda c, t: print(("ok    " if c else "WRONG ") + t); W = {}
    async def hello(ip):
        ws = await open_(ip); h = await ws.recv(); return ws, h
    (drv, h1), (fly, h2), (hid, _), (walk, _), (old, _), (quiet, _) = [await hello(f"10.6.6.{k}") for k in range(6)]
    ok(len(h1) == 5 and h1[4] & 1, f"HELLO says it knows the player list: {h1.hex()}"); ok(h1[1] == 1, "protocol version still 1, old pages keep working")
    await drv.send(view(100, 0, 1)); await fly.send(view(500, 200, 5, 1, 64, 5)); await hid.send(view(300, 300, 5, 0, 0, 3)); await walk.send(view(-200, 50, 1, 2, -32, 7)); await old.send(view(10, 10, 3)); await quiet.send(view(0, 0, 3, 1, 0, 9))
    got = {"fly": [], "hid": [], "old": [], "quiet": []}; run = True
    async def rx(n, w):
        try:
            async for m in w:
                if m[0] == 19: got[n].append((time.monotonic(), players(m)))
        except ConnectionClosed: pass
    T = [asyncio.create_task(rx(n, w)) for n, w in (("fly", fly), ("hid", hid), ("old", old), ("quiet", quiet))]
    async def drive():
        i = 0
        while run: await drv.send(car(100 + i * .3, 0, 1.0, 3., col=2)); i += 1; await asyncio.sleep(.1)
    D = asyncio.create_task(drive()); await asyncio.sleep(3.2)
    L = got["fly"][-1][1] if got["fly"] else []; what = sorted(p[5] for p in L); ids = {p[0] for p in L}
    ok(what == [1, 1, 2, 3], f"list for a flyer: what {what} (itself, one more visible flyer without the list, 1 walker, 1 driver)")
    c = [p for p in L if p[5] == 3]; ok(c and c[0][4] == 2 and abs(c[0][1] - 100) < 30 and c[0][2] == 0, f"driver entry {c}")
    f = [p for p in L if p[5] == 1 and p[4] == 5]; ok(f and f[0][1:4] == (500, 200, 64), f"flyer entry {f}")
    wk = [p for p in L if p[5] == 2]; ok(wk and wk[0][1:5] == (-200, 50, 224, 7), f"walker entry {wk}")
    ok(len(got["hid"]) >= 2, f"a hidden visitor may still look at the list ({len(got['hid'])} lists)"); ok(not got["old"], "old page (short VIEW, flags 3) gets no list"); ok(not got["quiet"], "visitor without flag 4 gets no list")
    g = got["fly"][-4:]; gaps = [b[0] - a[0] for a, b in zip(g, g[1:])]; ok(all(.8 < x < 1.2 for x in gaps), f"once a second: gaps {[round(x, 2) for x in gaps]}")
    await walk.send(view(-200, 50, 1, 0, 0, 7)); await hid.send(view(300, 300, 5, 1, 0, 3)); await asyncio.sleep(1.3)
    what = sorted(p[5] for p in got["fly"][-1][1]); ok(what == [1, 1, 1, 3], f"walker hides, hidden one shows: {what}")
    run = False; await D; await drv.send(b"\x03"); await asyncio.sleep(1.3); what = sorted(p[5] for p in got["fly"][-1][1]); ok(what == [1, 1, 1], f"driver leaves the car (and sends no visible VIEW): {what}")
    for name, m in (("what 3", view(0, 0, 5, 3, 0, 0)), ("colour 12", view(0, 0, 5, 1, 0, 12)), ("flags 8", view(0, 0, 8, 1, 0, 0)), ("7 bytes", view(0, 0, 5, 1, 0, 0)[:7])):
        async with open_("10.5.5.5") as w:
            await w.recv(); await w.send(m)
            try: await asyncio.wait_for(w.recv(), 3); print(f"WRONG {name}: still open")
            except ConnectionClosed as e: print(f"ok    {name}: closed, code {e.rcvd.code if e.rcvd else 'none'}")
    for t in T: t.cancel()
    for w in (drv, fly, hid, walk, old, quiet): await w.close()

async def types():
    """Vehicle types in the CAR flags (bits 3..7): announced by HELLO features & 2, passed on unchanged; pages without it (flags 0..7) keep working."""
    ok = lambda c, t: print(("ok    " if c else "WRONG ") + t)
    async def hello(ip): ws = await open_(ip); return ws, await ws.recv()
    (new, h), (old, _), (watch, _) = [await hello(f"10.4.4.{k}") for k in range(3)]
    ok(len(h) == 5 and h[4] & 2 and h[4] & 1, f"HELLO announces vehicle types and the player list: features {h[4] if len(h) > 4 else None}"); ok(h[1] == 1, "protocol version still 1")
    await watch.send(view(0, 0, 3)); seen = {}
    async def rx():
        try:
            async for m in watch:
                if m[0] == 17:
                    for c in cars(m)[2]: seen[c[0]] = c[10]
        except ConnectionClosed: pass
    T = asyncio.create_task(rx()); ids = {}
    for k in range(25):
        a = bytearray(car(10 + k * .3, 0)); a[24] = (7 << 3) | 4 | 1; await new.send(bytes(a))
        b = bytearray(car(-10 - k * .3, 0)); b[24] = 2; await old.send(bytes(b)); await asyncio.sleep(.1)
    T.cancel(); F = sorted(seen.values())
    ok(len(seen) == 2, f"the watcher sees both cars: {len(seen)}"); ok((7 << 3) | 4 | 1 in F, f"typed car passed on unchanged: flags {F} -> types {[f >> 3 for f in F]}, beacons {[bool(f & 4) for f in F]}"); ok(2 in F, "car of an old page: type 0, reverse kept")
    ok(new.state.name == "OPEN" and old.state.name == "OPEN", f"both drivers still connected: {new.state.name} {old.state.name}")
    for w in (new, old, watch): await w.close()

async def bad():
    good = await open_("10.9.9.9"); other = await open_("10.9.9.8"); hello = await other.recv(); await other.send(struct.pack("<BhhB", 2, 0, 0, 3)); await good.recv(); run = True; got = []
    async def drive():
        i = 0
        while run: await good.send(car(i * .5, 0)); i += 1; await asyncio.sleep(.1)
    async def look():
        async for m in other:
            if m[0] == 17: got.append((time.monotonic(), len(cars(m)[2])))
    T = [asyncio.create_task(drive()), asyncio.create_task(look())]
    async def closes(name, *msgs, wait=3):
        try:
            async with open_("10.8.8.8") as ws:
                try:
                    for m in msgs: await ws.send(m)
                    while True: await asyncio.wait_for(ws.recv(), wait)
                except ConnectionClosed as e: print(f"ok    {name}: closed, code {e.rcvd.code if e.rcvd else 'none'}"); return
                except TimeoutError: print(f"WRONG {name}: still open")
        except Exception as e: print(f"ok    {name}: {type(e).__name__}")
    nan = struct.pack("<f", math.nan); inf = struct.pack("<f", math.inf)
    await closes("oversized 1 MB", b"\x01" * 1_000_000); await closes("65 bytes", b"\x01" * 65); await closes("text", "hello"); await closes("empty", b"")
    for n in range(12): await closes(f"random bytes {n}", secrets.token_bytes(random.randint(1, 64)))
    await closes("NaN as position", b"\x01\0\0" + nan * 3 + b"\0" * 11); await closes("infinite as position", b"\x01\0\0" + inf * 3 + b"\0" * 11); await closes("41 km away", car(41000, 0)); await closes("speed 200 m/s", car(0, 0, v=200)); await closes("colour 12", car(0, 0, col=12)); await closes("one byte short", car(0, 0)[:-1]); await closes("flood, 5000 messages", *[car(0, 0)] * 5000)
    for name, o, p in (("wrong Origin", "https://example.com", None), ("no Origin", None, None), ("Origin null", "null", None), ("look-alike Origin", "https://maps.karaoke.rodeo.example.com", None), ("http instead of https", "http://maps.karaoke.rodeo", None), ("wrong path", O, URL + "x")):
        try:
            async with open_("10.8.8.8", o, p): print(f"WRONG {name}: accepted")
        except InvalidStatus as e: print(f"ok    {name}: refused, {e.response.status_code}")
    L = []; n = 0
    try:
        for n in range(60): L.append(await open_("10.7.7.7"))
    except InvalidStatus as e: print(f"ok    one address: {n} connections, then {e.response.status_code}")
    for w in L: await w.close()
    r, w = await asyncio.open_connection("127.0.0.1", PORT); w.write(secrets.token_bytes(4000)); await w.drain(); print("ok    no HTTP at all: answer", (await asyncio.wait_for(r.read(60), 8))[:12]); w.close()
    silent, sw = await asyncio.open_connection("127.0.0.1", PORT); s = time.monotonic(); await asyncio.wait_for(silent.read(), 20); print(f"ok    connection that says nothing: closed after {time.monotonic() - s:.1f} s")
    gaps = [b[0] - a[0] for a, b in zip(got, got[1:])]; print(f"the two good visitors: {len(got)} messages all the time, longest gap {max(gaps) * 1000:.0f} ms, both still connected: {good.state.name}, {other.state.name}")
    run = False; await T[0]; n = len(got); t = time.monotonic(); s = None
    T[1].cancel(); await good.close()
    while True:
        m = await asyncio.wait_for(other.recv(), 8)
        if m[0] == 17 and cars(m)[1]: print(f"driver leaves: gone for the other after {(time.monotonic() - t) * 1000:.0f} ms"); break
    await other.close()
asyncio.run(crowd(sys.argv[3], float(sys.argv[4])) if sys.argv[1] == "crowd" else dict(load=load, bad=bad, players=players_, types=types)[sys.argv[1]]())
