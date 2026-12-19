"""Routes the board with router.Router, writes tracks and vias, fills the zones and saves.
  route_all.py                  route everything from scratch
  route_all.py --first A,B      the same, routing signal nets A and B right after the planes
  route_all.py --resume         start from the last run's tracks (_route_cache.json) and route
                                only what it left open (with --first: those nets too, first)
  route_all.py --from-board     keep the board's tracks (e.g. Freerouting's) and route again only the
                                nets KiCad's DRC finds open or with tracks/vias in violation
The tracks are kept in _route_cache.json before the board is written.
Prints a line per net; exits non-zero if any connection is left open."""
import json, math, os, re, subprocess, sys, tempfile, time
import numpy as np
import pcbnew
import design
from router import Router, G, HSTD, MARGIN, VIA_D, VIA_DRILL, LAYERS
from paths import PCB, GEN, KICAD_CLI
from placement import OX, OY, W, H
from gen_pcb import CORE_ISLAND

PLANE_NETS = ["GND", "/+0V9"]
CACHE = os.path.join(GEN, "_route_cache.json")
FINE = ("U9", "U7", "U11")


def half_width(name):
    return design.HALF_WIDTH[design.net_class(name.lstrip("/"))]


class Job:
    MAX_RIPS = 10

    def __init__(self, r):
        self.r = r
        self.rips = {}

    def protected(self, net):
        """nets ripped MAX_RIPS times: rip-up mode treats their copper as fixed from then on."""
        return {n for n, k in self.rips.items() if k >= self.MAX_RIPS and n != net}

    def components(self, net):
        """pads of a net grouped into already-connected components."""
        r = self.r
        pads = [p for p in r.pads if p["net"] == net]
        parent = list(range(len(pads)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        sets = [set((l, c) for l in p["layers"] for c in p["cells"]) for p in pads]
        for i in range(len(pads)):
            for j in range(i + 1, len(pads)):
                if sets[i] & sets[j]:
                    parent[find(i)] = find(j)
        plane = r.plane.get(net)
        if plane is not None:
            anchor = None
            for i, p in enumerate(pads):
                if p["tht"]:
                    c = p["cells"][0]
                    if plane.flat[c]:
                        if anchor is None:
                            anchor = i
                        parent[find(i)] = find(anchor)
        groups = {}
        for i, p in enumerate(pads):
            groups.setdefault(find(i), []).append(p)
        return list(groups.values())

    def cells_of(self, group):
        NN = self.r.nn
        return set(l * NN + c for p in group for l in p["layers"] for c in p["cells"])

    def route_net(self, net, soft=False):
        """returns (ok, set of nets hit in soft mode)."""
        r = self.r
        name = r.netname[net]
        h0 = half_width(name)
        groups = self.components(net)
        plane = r.plane.get(net)
        NN = r.nn
        hits = set()
        passes = {}

        prot = self.protected(net) if soft else set()
        hard = r.mask_of(prot) if prot else None
        hist = {n: k for n, k in self.rips.items() if n != net and n not in prot}

        def get_pass(h, sft):
            k = (h, sft)
            if k not in passes:
                rr = 0.0 if h <= HSTD + 1e-9 else (h - HSTD) + MARGIN
                level = r.levels_of(hist, rr) if sft and hist else None
                passes[k] = r._passable(net, h, sft, hard if sft else None, level)
            return passes[k]

        new_objs = []
        if plane is not None:
            planeb = bytearray(plane.astype(np.uint8).tobytes())
            connected = [g for g in groups if any(p["tht"] and plane.flat[p["cells"][0]] for p in g)]
            goal = set()
            for g in connected:
                goal |= self.cells_of(g)
            todo = [g for g in groups if g not in connected]
            for g in todo:
                path = None
                for h in (h0, HSTD):
                    for sft in ((False, True) if soft else (False,)):
                        p_, v_ = get_pass(h, sft)
                        path = r.search(list(self.cells_of(g)), goal, None, p_, v_, plane=planeb, max_exp=60000)
                        if path:
                            break
                    if path:
                        break
                if not path:
                    return False, hits
                if sft:
                    hits |= r.conflicts(path, net, h, p_) | r.via_conflicts(path, net, v_)
                objs = r.to_objects(path, net, h, p_)
                new_objs += objs
            r.objs += new_objs
            for o in new_objs:
                r._mark_obj(o)
            return True, hits
        # tree routing: grow from the largest group
        groups.sort(key=lambda g: -len(g))
        tree = self.cells_of(groups[0])
        tree_pts = [p["center"] for p in groups[0]]
        rest = groups[1:]
        while rest:
            def dist(g):
                return min(math.hypot(a[0] - b[0], a[1] - b[1]) for p in g for a in [p["center"]] for b in tree_pts)
            rest.sort(key=dist)
            g = rest.pop(0)
            src = list(self.cells_of(g))
            path = None
            for h in (h0, HSTD) if h0 > HSTD else (h0,):
                for sft in ((False, True) if soft else (False,)):
                    p_, v_ = get_pass(h, sft)
                    ys = [ (u % NN) // r.nx for u in tree ]
                    xs = [ (u % NN) % r.nx for u in tree ]
                    box = (min(xs), min(ys), max(xs), max(ys))
                    path = r.search(src, tree, box, p_, v_, max_exp=3000000 if not sft else 4000000)
                    if path:
                        break
                if path:
                    break
            if not path:
                r.objs += new_objs
                for o in new_objs:
                    r._mark_obj(o)
                return False, hits
            if sft:
                hits |= r.conflicts(path, net, h, p_) | r.via_conflicts(path, net, v_)
            objs = r.to_objects(path, net, h, p_)
            new_objs += objs
            for u in path:
                if u != "via":
                    tree.add(u)
            # vias join the tree on every layer
            for o in objs:
                if o["kind"] == "via":
                    x, y = o["pts"][0]
                    c = int(round(y / G)) * r.nx + int(round(x / G))
                    tree |= {0 * NN + c, 1 * NN + c, 2 * NN + c}
            tree |= self.cells_of(g)
            tree_pts += [p["center"] for p in g]
        r.objs += new_objs
        for o in new_objs:
            r._mark_obj(o)
        return True, hits

    def rip(self, net):
        r = self.r
        r.objs = [o for o in r.objs if o["net"] != net]


def order(r):
    nets = sorted(set(p["net"] for p in r.pads if p["net"] > 0))
    def key(n):
        name = r.netname[n]
        pads = [p for p in r.pads if p["net"] == n]
        xs = [p["center"][0] for p in pads]
        ys = [p["center"][1] for p in pads]
        span = (max(xs) - min(xs)) + (max(ys) - min(ys))
        plane = name in PLANE_NETS
        fine = any(p["ref"] in FINE for p in pads)
        power = design.net_class(name.lstrip("/")) in ("Power", "Core")
        # planes, then the fine-pitch escapes, then the other signals, then the wide power nets
        return (0 if plane else (1 if fine and not power else (2 if not power else 3)), span)
    return sorted(nets, key=key)


def _plain(v):
    """numpy scalars -> Python numbers for json."""
    return v.item() if hasattr(v, "item") else str(v)


def save_cache(r, failed, path=CACHE):
    data = {"failed": [r.netname[n] for n in failed],
            "objs": [dict(o, net=r.netname[o["net"]]) for o in r.objs]}
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, default=_plain)
    os.replace(tmp, path)


def load_cache(r, path=CACHE):
    with open(path) as f:
        cache = json.load(f)
    for o in cache["objs"]:
        o["net"] = r.netid[o["net"]]
        o["pts"] = [tuple(p) for p in o["pts"]]
    return cache["objs"], cache["failed"]


def open_nets(path):
    """names of the nets KiCad's DRC of the saved board finds fault with: unconnected items, and the
    tracks and vias in error-level violations (clearance, edge, width, holes)."""
    rep = os.path.join(tempfile.mkdtemp(), "drc.json")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-error", "-o", rep, path],
                   capture_output=True)
    d = json.load(open(rep, encoding="utf-8"))
    names = set()
    items = [it for u in d.get("unconnected_items", []) for it in u.get("items", [])]
    items += [it for v in d.get("violations", []) for it in v.get("items", [])
              if it.get("description", "").startswith(("Track", "Via"))]
    for it in items:
        m = re.search(r"\[([^\]]+)\]", it.get("description", ""))
        if m and m.group(1) != "<no net>":
            names.add(m.group(1))
    return names


def board_objs(b, r):
    """the board's tracks and vias as router objects."""
    lay = {l: i for i, l in enumerate(LAYERS)}
    mm = lambda v: pcbnew.ToMM(v)
    objs = []
    for t in b.GetTracks():
        net = r.netid.get(t.GetNetname())
        if not net:
            continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            objs.append(dict(net=net, kind="via", layer=None, pts=((mm(p.x) - OX, mm(p.y) - OY),), h=VIA_D / 2))
        elif t.GetClass() == "PCB_TRACK" and t.GetLayer() in lay:
            a, e = t.GetStart(), t.GetEnd()
            objs.append(dict(net=net, kind="seg", layer=lay[t.GetLayer()],
                             pts=((mm(a.x) - OX, mm(a.y) - OY), (mm(e.x) - OX, mm(e.y) - OY)),
                             h=mm(t.GetWidth()) / 2))
        else:
            raise SystemExit("cannot keep %s on %s" % (t.GetClass(), t.GetLayerName()))
    return objs


def write(b, r):
    for t in list(b.GetTracks()):         # Delete, not Remove: Remove breaks the board's net lookup
        b.Delete(t)
    V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(float(OX + x)), pcbnew.FromMM(float(OY + y)))
    for o in r.objs:
        net = b.FindNet(r.netname[o["net"]])
        if o["kind"] == "via":
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(V(*o["pts"][0]))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetWidth(pcbnew.FromMM(VIA_D))
            v.SetDrill(pcbnew.FromMM(VIA_DRILL))
            v.SetNet(net)
            b.Add(v)
        else:
            (ax, ay), (bx, by) = o["pts"]
            if (ax, ay) == (bx, by):
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(V(ax, ay))
            t.SetEnd(V(bx, by))
            t.SetWidth(pcbnew.FromMM(float(round(2 * o["h"], 3))))
            t.SetLayer(LAYERS[o["layer"]])
            t.SetNet(net)
            b.Add(t)


def main():
    t0 = time.time()
    from_board = "--from-board" in sys.argv
    left_names = open_nets(PCB) if from_board else set()
    b = pcbnew.LoadBoard(PCB)
    r = Router(b, OX, OY, W, H, PLANE_NETS, island=CORE_ISLAND, island_net="/+0V9")
    kept = board_objs(b, r) if from_board else []
    for t in list(b.GetTracks()):         # Delete, not Remove: Remove breaks the board's net lookup
        b.Delete(t)
    print("raster ready %.1fs, %d pads" % (time.time() - t0, len(r.pads)))
    job = Job(r)
    queue = order(r)
    if from_board:
        left = set(r.netid[n] for n in left_names if n in r.netid)
        r.objs += [o for o in kept if o["net"] not in left]
        r.rebuild()
        queue = [n for n in queue if n in left]
        print("kept %d objects of the board, open: %s" % (len(r.objs), ", ".join(sorted(left_names)) or "none"))
    if "--resume" in sys.argv:
        objs, failed_names = load_cache(r)
        r.objs += objs
        r.rebuild()
        left = set(r.netid[n] for n in failed_names)
        queue = [n for n in queue if n in left]
        print("resumed: %d objects, %d nets left" % (len(r.objs), len(queue)))
    # --first A,B: route these signal nets first (after the planes), e.g. the ones a run left open
    if "--first" in sys.argv:
        names = sys.argv[sys.argv.index("--first") + 1].split(",")
        ids = {n: i for i, n in r.netname.items()}
        first = [ids[n] for n in names if n in ids]
        for n in first:                     # resumed tracks of these nets go: they are routed again
            job.rip(n)
        r.rebuild()
        planes = [n for n in queue if r.netname[n] in PLANE_NETS]
        queue = planes + first + [n for n in queue if n not in first and n not in planes]
    failed = []
    while queue:
        net = queue.pop(0)
        t1 = time.time()
        ok, _ = job.route_net(net)
        if not ok:
            job.rip(net)
            r.rebuild()
            ok, hits = job.route_net(net, soft=True)
            hits.discard(net)
            hits -= job.protected(net)      # only grazed within the margin: their copper is a hard obstacle
            if ok and hits:
                for n in hits:
                    job.rip(n)
                    job.rips[n] = job.rips.get(n, 0) + 1
                r.rebuild()
                queue = [n for n in hits if n not in queue] + queue
                print("  %s ripped %s" % (r.netname[net], ", ".join(r.netname[n] for n in hits)))
            if not ok:
                job.rip(net)
                r.rebuild()
                failed.append(net)
        print("%-16s %s %.1fs" % (r.netname[net], "ok" if ok else "FAILED", time.time() - t1), flush=True)
    failed = [n for n in failed if not any(o["net"] == n for o in r.objs) or n in queue]
    save_cache(r, failed)
    write(b, r)
    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    print("routed in %.0fs: %d segments/vias, failed: %s" % (time.time() - t0, len(r.objs),
                                                               ", ".join(r.netname[n] for n in failed) or "none"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
