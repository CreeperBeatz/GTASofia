"""Small relay: tells every visitor of the 3D city where the cars of the other visitors are.
Binary WebSocket messages (little endian), nothing is stored, no names, no addresses in the log. Behind nginx (location /live), listens on this machine only.

visitor -> relay                                                            relay -> visitor
 1 CAR   t u16 ms, x y z i32 mm, yaw pitch roll i16 (pi = 32767),            16 HELLO version u8, own number u16, features u8 (1: VIEW of 9 bytes and PLAYERS,
                                                                                        2: vehicle type in the CAR flags)
         speed i16 cm/s, steer i8, flags u8, colour u8        (26 bytes)     17 CARS  drivers u16, g u8, g * number u16, n * (number u16, body of CAR)
 2 VIEW  x y i16 m, flags u8: 1 cars, 2 list, 4 players       (6 bytes)      18 LIST  n * (number u16, x y i16 m, yaw u8, colour u8)
         + what u8 (0 not shown, 1 flying, 2 walking), yaw u8, colour u8    19 PLAYERS once a second to visitors with flag 4: n * (number u16, x y i16 m,
                                                              (9 bytes)              yaw u8, colour u8, what u8: 1 flying, 2 walking, 3 driving)
 3 LEAVE the car is not driven any more                       (1 byte)
CAR flags: 1 brake, 2 reverse, 4 beacons; bits 3..7 (flags >> 3) the vehicle type 0..31, only sent after HELLO with features & 2 (an older relay
ends the connection for flags > 7); passed on unchanged, older pages read only bits 1 and 2. Yaw u8: 256 = a full turn. Visitors who send what 0 (or the old VIEW of 6 bytes) and no CAR are never in PLAYERS.
Any other message ends the connection of its sender."""
import os, sys, asyncio, time, struct, secrets, hashlib, logging, math
from http import HTTPStatus
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
import numpy as np
from websockets.asyncio.server import serve, broadcast
from websockets.exceptions import ConnectionClosed

PORT = int(os.environ.get("MP_PORT", 8190)); ORIGINS = os.environ.get("MP_ORIGINS", "https://maps.karaoke.rodeo http://192.168.0.69:8090").split()
MAX, PER_ADDRESS = int(os.environ.get("MP_MAX", 500)), int(os.environ.get("MP_PER_ADDRESS", 30))
VERSION, TICK, NEAR, FAR, MOST, LIST = 1, .1, 1500., 1650., 40, 200          # a car appears at 1.5 km and goes at 1.65 km, so that it does not flicker at the border
IDLE, LOST, PARKED = 90., 4., 8.                                          # seconds: no message at all; a moving car without news; a standing car without news (it reports every 2 s)
RATE, BURST = 14., 60.                                                      # messages per second; the burst covers a connection that hung for a moment
CAR, VIEW, VIEW2, COLOURS = struct.Struct("<BHiiihhhhbBB"), struct.Struct("<BhhB"), struct.Struct("<BhhBBBB"), 12
FEATURES, PLAYER, PLAYERS = 1 | 2, struct.Struct("<HhhBBB"), 500                # PLAYERS: every 10th round, at most 500 entries (4.5 kB)
SALT = secrets.token_bytes(16); log = logging.getLogger("mp"); quiet = logging.getLogger("mp.ws"); quiet.addHandler(logging.NullHandler()); quiet.propagate = False

class Client:
    __slots__ = "ws key id seen pos flags car speed fresh ver last tokens at count stuck listed what yaw colour named".split()
    def __init__(s, ws, key, i): s.ws, s.key, s.id, s.seen, s.pos, s.flags, s.car, s.speed, s.fresh, s.ver, s.tokens, s.count, s.stuck, s.listed, s.what, s.yaw, s.colour, s.named = ws, key, i, {}, None, 0, None, 0, 0., 0, BURST, -1, 0., False, 0, 0, 0, False; s.last = s.at = time.monotonic()

ENDING = set(); ALL: dict[int, Client] = {}; HOW: dict[bytes, int] = {}; STAT = dict(peak=0, drivers=0, messages=0, full=0, address=0, broken=0, flood=0, idle=0, slow=0, errors=0)

def address(h):
    """One visitor address as a salted number, only for counting; IPv6 counts per /64."""
    a = (h.get("CF-Connecting-IP") or "")[:64]; a = ":".join(a.split(":")[:4]) if ":" in a else a
    return hashlib.blake2b(a.encode("utf8", "replace"), key=SALT, digest_size=8).digest()

def gate(ws, req):
    if req.path.split("?")[0] != "/live": return ws.respond(HTTPStatus.NOT_FOUND, "")
    try: k = address(req.headers)
    except Exception: return ws.respond(HTTPStatus.BAD_REQUEST, "")                     # the same header twice
    if len(ALL) >= MAX: STAT["full"] += 1; return ws.respond(HTTPStatus.SERVICE_UNAVAILABLE, "")
    if HOW.get(k, 0) >= PER_ADDRESS: STAT["address"] += 1; return ws.respond(HTTPStatus.TOO_MANY_REQUESTS, "")

def take(c, m):
    """One message. False = broken."""
    if not isinstance(m, bytes) or not m: return False
    if m[0] == 1 and len(m) == CAR.size:
        _, t, x, y, z, yaw, pit, rol, sp, st, fl, co = CAR.unpack(m)
        if abs(x) > 40_000_000 or abs(y) > 40_000_000 or not -500_000 < z < 3_000_000 or abs(sp) > 12_000 or co >= COLOURS: return False
        c.pos = (x / 1000, y / 1000); c.car = struct.pack("<H", c.id) + m[1:]; c.speed = abs(sp); c.ver += 1; c.fresh = c.last; return True
    if m[0] == 2 and len(m) in (VIEW.size, VIEW2.size):
        _, x, y, f, w, a, co = VIEW2.unpack(m) if len(m) == VIEW2.size else VIEW.unpack(m) + (0, 0, 0)
        if f > 7 or w > 2 or co >= COLOURS: return False
        c.flags, c.what, c.yaw, c.colour = f, w, a, co
        if not c.car: c.pos = (float(x), float(y))
        return True
    if m[0] == 3 and len(m) == 1: c.car = None; return True
    return False

async def visitor(ws):
    k = address(ws.request.headers)
    if len(ALL) >= MAX or HOW.get(k, 0) >= PER_ADDRESS: await ws.close(1013); return
    while (i := secrets.randbelow(65535) + 1) in ALL: pass
    c = ALL[i] = Client(ws, k, i); HOW[k] = HOW.get(k, 0) + 1; STAT["peak"] = max(STAT["peak"], len(ALL))
    try:
        await ws.send(struct.pack("<BBHB", 16, VERSION, i, FEATURES))                # old pages read only the first 4 bytes
        async for m in ws:
            now = time.monotonic(); c.tokens = min(BURST, c.tokens + (now - c.at) * RATE) - 1; c.at = c.last = now; STAT["messages"] += 1
            if c.tokens < 0: STAT["flood"] += 1; await ws.close(1008); break
            if not take(c, m): STAT["broken"] += 1; await ws.close(1008); break
    except ConnectionClosed: pass
    finally:
        ALL.pop(i, None); n = HOW.get(k, 1) - 1
        if n > 0: HOW[k] = n
        else: HOW.pop(k, None)

def send(c, b, now):
    """Never waits: a visitor whose line is full misses this round and gets the newest state later."""
    t = c.ws.transport
    if t is None or t.is_closing(): return False
    if t.get_write_buffer_size() > 16384:
        if not c.stuck: c.stuck = now
        elif now - c.stuck > 15: STAT["slow"] += 1; t.abort()
        return False
    c.stuck = 0.; broadcast([c.ws], b); return True

def tick(now, n):
    L = list(ALL.values()); cars = []
    for c in L:
        if now - c.last > IDLE: STAT["idle"] += 1; c.last = now; q = asyncio.ensure_future(c.ws.close(1001)); ENDING.add(q); q.add_done_callback(ENDING.discard); c.car = None
        if c.car:
            if now - c.fresh > (LOST if c.speed > 50 else PARKED): c.car = None
            else: cars.append(c)
    N = len(cars); STAT["drivers"] = max(STAT["drivers"], N); W = [c for c in L if c.flags & 1 and c.pos]; nothing = np.zeros((0,), int)
    D = None
    if N and W: A = np.array([c.pos for c in W], "f4"); B = np.array([c.pos for c in cars], "f4"); D = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
    for a, c in enumerate(W):
        seen = c.seen; d = D[a] if D is not None else None; I = np.flatnonzero(d < FAR).tolist() if d is not None else nothing; pick = [(d[j] * (.85 if cars[j].id in seen else 1.), j) for j in I if cars[j] is not c and (d[j] < NEAR or cars[j].id in seen)]
        if len(pick) > MOST: pick.sort(); del pick[MOST:]
        new = {cars[j].id: cars[j].ver for _, j in pick}; gone = [k for k in seen if k not in new][:255]; fresh = [cars[j].car for _, j in pick if seen.get(cars[j].id) != cars[j].ver]
        if (fresh or gone or c.count != N) and send(c, struct.pack("<BHB", 17, N, len(gone)) + struct.pack(f"<{len(gone)}H", *gone) + b"".join(fresh), now): c.seen = new; c.count = N
    for c in L:                                                              # visitors who do not want to see cars still learn how many there are
        if not (c.flags & 1 and c.pos):
            gone = list(c.seen)[:255]
            if (gone or c.count != N) and send(c, struct.pack("<BHB", 17, N, len(gone)) + struct.pack(f"<{len(gone)}H", *gone), now): c.seen = {}; c.count = N
    if n % 20 == 0:
        b = None
        for c in L:
            if c.flags & 2 and (cars or c.listed):                           # one empty list at the end, then silence
                if b is None: b = b"\x12" + b"".join(struct.pack("<HhhBB", q.id, int(max(-32767, min(32767, q.pos[0]))), int(max(-32767, min(32767, q.pos[1]))), q.car[17] if len(q.car) > 17 else 0, q.car[-1]) for q in cars[:LIST])
                if send(c, b, now): c.listed = bool(cars)
    if n % 10 == 5:                                                          # the player list: drivers, and visitors who fly or walk and let others see them
        b = None
        for c in L:
            if c.flags & 4:
                if b is None:
                    cl = lambda v: int(max(-32767, min(32767, v))); P = [PLAYER.pack(q.id, cl(q.pos[0]), cl(q.pos[1]), q.car[17] if len(q.car) > 17 else 0, q.car[-1], 3) for q in cars[:PLAYERS]]
                    P += [PLAYER.pack(q.id, cl(q.pos[0]), cl(q.pos[1]), q.yaw, q.colour, q.what) for q in L if q.what and not q.car and q.pos is not None][:PLAYERS - len(P)]; b = b"\x13" + b"".join(P)
                if (len(b) > 1 or c.named) and send(c, b, now): c.named = len(b) > 1      # one empty list at the end, then silence

async def clock():
    n, t, told = 0, time.monotonic(), time.monotonic()
    while True:
        t = max(t + TICK, time.monotonic() - TICK); await asyncio.sleep(max(0., t - time.monotonic())); n += 1; now = time.monotonic()
        try: tick(now, n)
        except Exception as e: STAT["errors"] += 1; STAT["errors"] < 20 and log.warning("round failed: %s line %s", type(e).__name__, e.__traceback__.tb_next.tb_lineno if e.__traceback__.tb_next else "")
        if now - told > 600:
            told = now; log.info("now %d, " + ", ".join(f"{k} {v}" for k, v in STAT.items()), len(ALL)); STAT.update(dict.fromkeys(STAT, 0))

async def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout); logging.getLogger("asyncio").setLevel(logging.CRITICAL)
    async with serve(visitor, "127.0.0.1", PORT, origins=ORIGINS, process_request=gate, compression=None, max_size=64, max_queue=32, write_limit=32768, open_timeout=5, close_timeout=2, ping_interval=20, ping_timeout=20, server_header=None, logger=quiet, backlog=256):
        log.info("ready on port %d", PORT); await clock()

if __name__ == "__main__": asyncio.run(main())
