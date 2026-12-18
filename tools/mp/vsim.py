"""Other drivers for browser tests: vsim.py PORT cars.json SECONDS. cars.json: [[x, y, z, yaw, type, colour, move], ...]; each car rolls a few metres to and fro (move 1) or stands (0).
The type goes into the CAR flags (bits 3..7) only when the relay announces features & 2, as ui/live.js does."""
import sys, os, json, math, struct, time, asyncio
sys.path.insert(0, "/srv/krasno/project/tools/mp/lib")
from websockets.asyncio.client import connect
PORT, FILE, SECS = int(sys.argv[1]), sys.argv[2], float(sys.argv[3]); CAR = struct.Struct("<BHiiihhhhbBB")
ms = lambda: int(time.monotonic() * 1000) & 65535
async def one(i, x, y, z, yaw, ty, col, move):
    async with connect(f"ws://127.0.0.1:{PORT}/live", origin="http://127.0.0.1:8090", additional_headers={"CF-Connecting-IP": f"10.30.{i}.1"}, compression=None, proxy=None) as ws:
        h = await ws.recv(); typed = len(h) > 4 and h[4] & 2
        async def rx():
            async for _ in ws: pass
        k = asyncio.create_task(rx()); s = time.monotonic()
        while time.monotonic() < s + SECS:
            a = (time.monotonic() - s) * .8 + i; d = 2.5 * math.sin(a) * move; v = 2. * math.cos(a) * move
            fl = (1 if move and a % 6.28 > 3 else 0) | (2 if v < 0 else 0) | (4 if ty == 7 else 0) | ((ty << 3) if typed else 0)
            b = CAR.pack(1, ms(), int((x - math.sin(yaw) * d) * 1000), int((y + math.cos(yaw) * d) * 1000), int(z * 1000), int(math.remainder(yaw, 2 * math.pi) / math.pi * 32767), 0, 0, int(v * 100), int(60 * math.sin(a * .7) * move), fl, col)
            await ws.send(b); await asyncio.sleep(.1)
        await ws.send(b"\x03"); k.cancel()
async def main():
    C = json.load(open(FILE)); R = await asyncio.gather(*[one(i, *c) for i, c in enumerate(C)], return_exceptions=True); print("sim:", [repr(r) for r in R if isinstance(r, Exception)][:3])
asyncio.run(main())
