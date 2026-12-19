"""Grid router for the board (numpy rasters + A*).

Routes on F.Cu, In2.Cu and B.Cu with through vias; In1 is a solid GND plane, and In2 carries a +0V9
island under the XU316. Copper is rasterised on a 0.1 mm grid as keepout areas: a cell is free for a
net when every other net's copper is at least CLR + half the standard track width + a margin for the
grid away. Wider tracks and vias erode that free area further. Plane nets (GND, +0V9) connect each
pad to its plane through a via next to it. A blocked connection is retried through other nets'
tracks at a cost; the nets it crossed are ripped up and routed again."""
import heapq, math, time
import numpy as np
import pcbnew

G = 0.1                              # grid pitch, mm
CLR = 0.14                           # routing clearance (board rule 0.127)
HSTD = 0.075                         # half of the standard 0.15 mm track
MARGIN = 0.071                       # a diagonal grid step's half length
K = CLR + HSTD + MARGIN
VIA_D, VIA_DRILL = 0.5, 0.25
EDGE_CLR = 0.32
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
LAYER_COST = [1.0, 1.7, 1.25]
VIA_COST = 14.0                      # in grid steps
SOFT_COST = 40.0                     # per cell crossed on another net's track (rip-up mode)
S2 = math.sqrt(2.0)
MULTI = -1
mm = pcbnew.ToMM


def disk(r):
    n = int(math.ceil(r / G))
    return [(di, dj) for di in range(-n, n + 1) for dj in range(-n, n + 1) if math.hypot(di, dj) * G <= r + 1e-9]


def erode(free, r):
    """free cells whose whole disk of radius r is free (last two axes y, x)."""
    if r <= 0:
        return free
    out = free.copy()
    for di, dj in disk(r):
        if di or dj:
            out &= np.roll(free, (-di, -dj), axis=(-2, -1))
    return out


def dseg(X, Y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return np.hypot(X - ax, Y - ay)
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0.0, 1.0)
    return np.hypot(X - ax - t * dx, Y - ay - t * dy)


def dpoly(X, Y, pts):
    """distance to a closed polygon, 0 inside."""
    d = np.full(X.shape, np.inf)
    inside = np.zeros(X.shape, bool)
    n = len(pts)
    for k in range(n):
        ax, ay = pts[k]
        bx, by = pts[(k + 1) % n]
        d = np.minimum(d, dseg(X, Y, ax, ay, bx, by))
        if (ay > Y).any() or (by > Y).any():
            cond = (ay > Y) != (by > Y)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = ax + (Y - ay) * (bx - ax) / (by - ay)
            inside ^= cond & (X < xc)
    d[inside] = 0.0
    return d


class Router:
    def __init__(self, board, ox, oy, w, h, nets_plane, island=None, island_net=None, novia_boxes=()):
        self.b = board
        self.ox, self.oy = ox, oy
        self.nx, self.ny = int(round(w / G)) + 1, int(round(h / G)) + 1
        self.nn = self.nx * self.ny
        self.netid = {}
        self.netname = {}
        for name in sorted(str(k) for k in board.GetNetsByName().keys()):
            name = str(name)
            if name and not name.startswith("unconnected-"):
                i = len(self.netid) + 1
                self.netid[name] = i
                self.netname[i] = name
        self.fixed = np.zeros((3, self.ny, self.nx), np.int32)
        self.routed = np.zeros((3, self.ny, self.nx), np.int32)
        self.novia = np.zeros((self.ny, self.nx), bool)
        self.island = np.zeros((self.ny, self.nx), bool)
        self.island_net = self.netid.get(island_net, 0)
        self.plane = {}                       # net id -> 2D bool: where a via reaches its plane
        self.pads = []                        # dicts: net, layers, cells (flat, per layer), center, tht
        self.objs = []                        # routed: dicts net, kind, layer, pts, h
        ys, xs = np.mgrid[0:self.ny, 0:self.nx]
        self.X, self.Y = xs * G, ys * G
        self._edges(board)
        self._pads(board)
        if island:
            self.island = dpoly(self.X, self.Y, island) <= 0.25
            # vias of the island net must sit well inside it
            self.plane[self.island_net] = self._inset(island) >= 0.6
        for name in nets_plane:
            if name != island_net:
                self.plane[self.netid[name]] = np.ones((self.ny, self.nx), bool)
        for x1, y1, x2, y2 in novia_boxes:
            self.novia |= (self.X >= x1) & (self.X <= x2) & (self.Y >= y1) & (self.Y <= y2)

    # ------------------------------------------------------------ geometry -> raster
    def _inset(self, poly):
        d = np.full(self.X.shape, np.inf)
        n = len(poly)
        for k in range(n):
            d = np.minimum(d, dseg(self.X, self.Y, *poly[k], *poly[(k + 1) % n]))
        inside = dpoly(self.X, self.Y, poly) == 0
        return np.where(inside, d, -d)

    def _mark(self, arr, layers, box, distfn, r, net):
        x1, y1, x2, y2 = box
        j1, j2 = max(0, int((x1 - r) / G) - 1), min(self.nx - 1, int((x2 + r) / G) + 2)
        i1, i2 = max(0, int((y1 - r) / G) - 1), min(self.ny - 1, int((y2 + r) / G) + 2)
        if j1 > j2 or i1 > i2:
            return None
        X, Y = self.X[i1:i2 + 1, j1:j2 + 1], self.Y[i1:i2 + 1, j1:j2 + 1]
        d = distfn(X, Y)
        m = d < r
        for l in layers:
            sub = arr[l, i1:i2 + 1, j1:j2 + 1]
            cur = sub[m]
            sub[m] = np.where((cur == 0) | (cur == net), net, MULTI)
        return (i1, j1, d)

    def _edges(self, board):
        segs = []
        for s in board.GetDrawings():
            if s.GetLayer() != pcbnew.Edge_Cuts:
                continue
            if s.GetShape() == pcbnew.SHAPE_T_ARC:
                c = s.GetCenter()
                r = mm(s.GetRadius())
                a0 = math.radians(s.GetArcAngleStart().AsDegrees())
                da = math.radians(s.GetArcAngle().AsDegrees())
                cx, cy = mm(c.x) - self.ox, mm(c.y) - self.oy
                pts = [(cx + r * math.cos(a0 + da * k / 12), cy + r * math.sin(a0 + da * k / 12)) for k in range(13)]
                segs += list(zip(pts[:-1], pts[1:]))
            else:
                a, e = s.GetStart(), s.GetEnd()
                segs.append(((mm(a.x) - self.ox, mm(a.y) - self.oy), (mm(e.x) - self.ox, mm(e.y) - self.oy)))
        poly = pcbnew.SHAPE_POLY_SET()
        board.GetBoardPolygonOutlines(poly, False)
        ol = poly.Outline(0)
        pts = [(mm(ol.CPoint(k).x) - self.ox, mm(ol.CPoint(k).y) - self.oy) for k in range(ol.PointCount())]
        inside = dpoly(self.X, self.Y, pts) == 0
        d = np.full(self.X.shape, np.inf)
        for (ax, ay), (bx, by) in segs:
            d = np.minimum(d, dseg(self.X, self.Y, ax, ay, bx, by))
        bad = (~inside) | (d < EDGE_CLR + HSTD + MARGIN)
        self.fixed[:, bad] = MULTI
        self.novia |= (~inside) | (d < EDGE_CLR + VIA_D / 2 + 0.05)
        self.fixed[:, 0, :] = self.fixed[:, -1, :] = self.fixed[:, :, 0] = self.fixed[:, :, -1] = MULTI

    def _pads(self, board):
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                name = pad.GetNetname()
                net = self.netid.get(name, MULTI)
                tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                pos = pad.GetPosition()
                cx, cy = mm(pos.x) - self.ox, mm(pos.y) - self.oy
                if npth or not pad.IsOnCopperLayer():
                    ds = pad.GetDrillSize()
                    r = max(mm(ds.x), mm(ds.y)) / 2
                    if r > 0:
                        self._mark(self.fixed, (0, 1, 2), (cx - r, cy - r, cx + r, cy + r),
                                   lambda X, Y: np.hypot(X - cx, Y - cy) - r, 0.25 + HSTD + MARGIN, MULTI)
                        self.novia |= np.hypot(self.X - cx, self.Y - cy) < r + 0.25 + VIA_D / 2 + 0.05
                    continue
                layers = [i for i, L in enumerate(LAYERS) if pad.IsOnLayer(L)]
                sh = pad.GetEffectivePolygon(pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu,
                                             pcbnew.ERROR_INSIDE)
                ol = sh.Outline(0)
                pts = [(mm(ol.CPoint(k).x) - self.ox, mm(ol.CPoint(k).y) - self.oy) for k in range(ol.PointCount())]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                box = (min(xs), min(ys), max(xs), max(ys))
                res = self._mark(self.fixed, layers, box, lambda X, Y, pts=pts: dpoly(X, Y, pts), K, net)
                i1, j1, d = res
                inside = np.argwhere(d <= 1e-9)
                cells = [(i1 + i) * self.nx + (j1 + j) for i, j in inside]
                if not cells:
                    cells = [int(round(cy / G)) * self.nx + int(round(cx / G))]
                # no foreign via may touch a pad; no via inside an SMD pad
                self.novia[i1:i1 + d.shape[0], j1:j1 + d.shape[1]] |= d < (0.0 if tht else VIA_D / 2 + 0.06)
                self.pads.append(dict(net=net, name=name, layers=layers, cells=cells, center=(cx, cy), tht=tht,
                                      ref=fp.GetReference(), num=pad.GetNumber()))

    def _mark_obj(self, o, arr=None):
        arr = self.routed if arr is None else arr
        if o["kind"] == "via":
            x, y = o["pts"][0]
            self._mark(arr, (0, 1, 2), (x, y, x, y), lambda X, Y: np.hypot(X - x, Y - y),
                       VIA_D / 2 + CLR + HSTD + MARGIN, o["net"])
        else:
            (ax, ay), (bx, by) = o["pts"]
            self._mark(arr, (o["layer"],), (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)),
                       lambda X, Y: dseg(X, Y, ax, ay, bx, by), o["h"] + CLR + HSTD + MARGIN, o["net"])

    def mask_of(self, nets):
        """cells inside the keepout of the routed copper of these nets (3 x ny x nx bool)."""
        tmp = np.zeros((3, self.ny, self.nx), np.int32)
        for o in self.objs:
            if o["net"] in nets:
                self._mark_obj(o, tmp)
        return tmp != 0

    def levels_of(self, rips, r):
        """congestion level per cell: the most rips of any net whose keepout lies within r of it."""
        level = np.zeros((3, self.ny, self.nx), np.int32)
        for k in sorted(set(v for v in rips.values() if v > 0)):
            m = self.mask_of({n for n, v in rips.items() if v == k})
            near = ~erode(~m, r) if r > 0 else m
            level[near] = np.maximum(level[near], k)
        return level

    def rebuild(self):
        self.routed[:] = 0
        for o in self.objs:
            self._mark_obj(o)

    # ------------------------------------------------------------ search
    def _passable(self, net, h, soft, hard=None, level=None):
        """hard: cells (e.g. mask_of(nets)) that rip-up mode may not cross either.
        level: congestion history per cell (3 x ny x nx ints, from levels_of): in rip-up mode a cell near
        copper of a net ripped k times costs SOFT_COST * (1 + 2k), so two nets fighting over one channel
        make each other dearer until one of them takes a detour (negotiated congestion, as in PathFinder)."""
        fx = (self.fixed == 0) | (self.fixed == net)
        rt = (self.routed == 0) | (self.routed == net)
        if self.island_net and net != self.island_net:
            fx[1] &= ~self.island
        r = 0.0 if h <= HSTD + 1e-9 else (h - HSTD) + MARGIN
        free = erode(fx & rt, r)
        vfree = erode(fx & rt, VIA_D / 2 - HSTD + MARGIN + 0.03).all(axis=0) & ~self.novia
        p = free.astype(np.uint8)
        v = vfree.astype(np.uint8)
        if soft:
            base = fx if hard is None else fx & ~hard
            sfree = erode(base, r) & ~free
            p[sfree] = 2
            sv = erode(base, VIA_D / 2 - HSTD + MARGIN + 0.03).all(axis=0) & ~self.novia & ~vfree
            v[sv] = 2
            if level is not None:
                lv = np.minimum(level, 120).astype(np.uint8)
                p[sfree] += lv[sfree]
                vl = lv.max(axis=0)
                v[sv] += vl[sv]
        return bytearray(p.tobytes()), bytearray(v.tobytes())

    def search(self, starts, goal, target_box, passable, viaok, plane=None, max_exp=600000):
        NX, NN = self.nx, self.nn
        if target_box is not None:
            tx1, ty1, tx2, ty2 = target_box

            def heur(v):
                c = v % NN
                y, x = divmod(c, NX)
                dx = tx1 - x if x < tx1 else (x - tx2 if x > tx2 else 0)
                dy = ty1 - y if y < ty1 else (y - ty2 if y > ty2 else 0)
                return max(dx, dy) + 0.4142 * min(dx, dy)     # exact octile: an inflated estimate re-expands cells without end on long detours
        else:
            def heur(v):
                return 0.0
        moves = ((1, 1.0), (-1, 1.0), (NX, 1.0), (-NX, 1.0), (NX + 1, S2), (NX - 1, S2), (-NX + 1, S2), (-NX - 1, S2))
        g = {}
        came = {}
        pq = []
        for s in starts:
            if passable[s]:
                g[s] = 0.0
                came[s] = -1
                heapq.heappush(pq, (heur(s), 0.0, s))
        exp = 0
        push, pop = heapq.heappush, heapq.heappop
        while pq:
            f, gc, u = pop(pq)
            if gc > g[u]:
                continue
            exp += 1
            if exp > max_exp:
                return None
            c = u % NN
            if goal is not None and u in goal:
                return self._path(came, u)
            if plane is not None and plane[c] and viaok[c] == 1 and gc > 0:
                return self._path(came, u) + ["via"]
            l = u // NN
            lc = LAYER_COST[l]
            for dlt, cost in moves:
                v = u + dlt
                p = passable[v]
                if not p:
                    continue
                ng = gc + cost * lc + (SOFT_COST * (2 * p - 3) if p >= 2 else 0.0)
                if ng < g.get(v, 1e18):
                    g[v] = ng
                    came[v] = u
                    push(pq, (ng + heur(v), ng, v))
            vo = viaok[c]
            if vo:
                for l2 in (0, 1, 2):
                    if l2 == l:
                        continue
                    v = l2 * NN + c
                    if not passable[v]:
                        continue
                    ng = gc + VIA_COST + (SOFT_COST * 4 * (2 * vo - 3) if vo >= 2 else 0.0)
                    if ng < g.get(v, 1e18):
                        g[v] = ng
                        came[v] = u
                        push(pq, (ng + heur(v), ng, v))
        return None

    @staticmethod
    def _path(came, u):
        out = []
        while u != -1:
            out.append(u)
            u = came[u]
        return out[::-1]

    # ------------------------------------------------------------ path -> objects
    def _cells_free(self, l, a, b, passable):
        NX, NN = self.nx, self.nn
        ay, ax = divmod(a, NX)
        by, bx = divmod(b, NX)
        n = max(abs(bx - ax), abs(by - ay))
        if n == 0:
            return True
        sx, sy = (bx - ax) // n, (by - ay) // n
        for k in range(n + 1):
            if passable[l * NN + (ay + sy * k) * NX + ax + sx * k] != 1:
                return False
        return True

    def to_objects(self, path, net, h, passable):
        """octilinear segments and vias; greedy straightening on free cells."""
        NX, NN = self.nx, self.nn
        via_end = path and path[-1] == "via"
        if via_end:
            path = path[:-1]
        runs = []                                # (layer, [cells]) split at layer changes
        for u in path:
            l, c = divmod(u, NN)
            if runs and runs[-1][0] == l:
                runs[-1][1].append(c)
            else:
                runs.append((l, [c]))
        objs = []
        for k, (l, cells) in enumerate(runs):
            pts = [cells[0]]
            i = 0
            while i < len(cells) - 1:
                best = i + 1
                ay, ax = divmod(cells[i], NX)
                for j in range(len(cells) - 1, i + 1, -1):
                    by, bx = divmod(cells[j], NX)
                    dx, dy = bx - ax, by - ay
                    if (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and self._cells_free(l, cells[i], cells[j], passable):
                        best = j
                        break
                pts.append(cells[best])
                i = best
            for a, bb in zip(pts[:-1], pts[1:]):
                ay, ax = divmod(a, NX)
                by, bx = divmod(bb, NX)
                objs.append(dict(net=net, kind="seg", layer=l, pts=((ax * G, ay * G), (bx * G, by * G)), h=h))
            if k < len(runs) - 1:
                y, x = divmod(cells[-1], NX)
                objs.append(dict(net=net, kind="via", layer=None, pts=((x * G, y * G),), h=VIA_D / 2))
        if via_end:
            y, x = divmod(runs[-1][1][-1], NX)
            objs.append(dict(net=net, kind="via", layer=None, pts=((x * G, y * G),), h=VIA_D / 2))
        return objs

    def conflicts(self, path, net, h, passable):
        """nets whose routed copper the path crossed (its cells marked soft)."""
        NX, NN = self.nx, self.nn
        hits = set()
        cells = [u for u in path if u != "via" and passable[u] >= 2]
        if not cells:
            return hits
        reach = h + CLR + MARGIN + 0.02
        for o in self.objs:
            if o["net"] == net:
                continue
            for u in cells:
                l, c = divmod(u, NN)
                y, x = divmod(c, NX)
                px, py = x * G, y * G
                if o["kind"] == "via":
                    ox, oy = o["pts"][0]
                    if math.hypot(px - ox, py - oy) < reach + VIA_D / 2:
                        hits.add(o["net"])
                        break
                elif o["layer"] == l:
                    (ax, ay), (bx, by) = o["pts"]
                    if float(dseg(np.array(px), np.array(py), ax, ay, bx, by)) < reach + o["h"]:
                        hits.add(o["net"])
                        break
        return hits

    def via_conflicts(self, path, net, viaok):
        """nets whose copper a soft via (viaok >= 2) on the path sits on."""
        NN = self.nn
        hits = set()
        prev = None
        for u in path:
            if u == "via":
                c = prev % NN
                if viaok[c] >= 2:
                    hits |= self._near(c, net, VIA_D / 2)
                continue
            if prev is not None and prev != "via" and prev // NN != u // NN and viaok[u % NN] >= 2:
                hits |= self._near(u % NN, net, VIA_D / 2)
            prev = u
        return hits

    def _near(self, c, net, r):
        y, x = divmod(c, self.nx)
        px, py = x * G, y * G
        hits = set()
        for o in self.objs:
            if o["net"] == net:
                continue
            if o["kind"] == "via":
                ox, oy = o["pts"][0]
                if math.hypot(px - ox, py - oy) < r + CLR + VIA_D / 2 + 0.02:
                    hits.add(o["net"])
            else:
                (ax, ay), (bx, by) = o["pts"]
                if float(dseg(np.array(px), np.array(py), ax, ay, bx, by)) < r + CLR + o["h"] + 0.02:
                    hits.add(o["net"])
        return hits
