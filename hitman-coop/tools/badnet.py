"""UDP proxy for tests: delay + jitter + loss, and full outages at given times.
usage: badnet.py listen_port target_port delay_ms jitter_ms loss outages  (outages = "start-end,start-end" seconds)"""
import heapq, random, select, socket, sys, time
lp, tp, d, j, loss = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
outs = [tuple(map(float, x.split('-'))) for x in sys.argv[6].split(',') if x] if len(sys.argv) > 6 else []
front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); front.bind(('127.0.0.1', lp))
back = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); back.bind(('127.0.0.1', 0))
client = None; q = []; t0 = time.time(); n = 0; dropped = 0
def down(): t = time.time() - t0; return any(a <= t < b for a, b in outs)
while time.time() - t0 < 120:
    r, _, _ = select.select([front, back], [], [], 0.002)
    for s in r:
        data, addr = s.recvfrom(65536)
        if s is front: client = addr; dst = (back, ('127.0.0.1', tp))
        else: dst = (front, client)
        if down() or random.random() < loss: dropped += 1; continue
        n += 1; heapq.heappush(q, (time.time() + max(0, random.gauss(d, j)) / 1000, n, dst[0], data, dst[1]))
    while q and q[0][0] <= time.time():
        _, _, s, data, to = heapq.heappop(q)
        if to: s.sendto(data, to)
