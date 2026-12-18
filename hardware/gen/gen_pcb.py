"""Writes the board: outline, footprints with their nets and symbol links, placement, zones and
silkscreen. Nets come from the schematic's own netlist (kicad-cli), so schematic parity holds."""
import math, os, subprocess, tempfile, uuid
import pcbnew
import design, sexp
from sexp import find, find1
from schlib import _ns
from paths import GEN, KICAD_CLI, SCH, PCB, FOOTPRINTS, PRJ_PRETTY, PROJECT
from placement import OX, OY, W, H, R_CORNER, NOTCH_X, NOTCH_Y, FIXED, ANCHORED

V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
mm = pcbnew.ToMM
SHOW_REF = ("J", "SW", "U")


def netlist():
    out = os.path.join(tempfile.mkdtemp(prefix="ppg-"), "net.net")
    subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, SCH],
                   check=True, capture_output=True)
    tree = sexp.parse(open(out, encoding="utf-8").read())
    pins = {}
    for n in find(find1(tree, "nets"), "net"):
        for x in find(n, "node"):
            pins[(find1(x, "ref")[1], find1(x, "pin")[1])] = find1(n, "name")[1]
    return pins


def outline(b):
    def seg(a, c):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a)); s.SetEnd(V(*c))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05)); b.Add(s)

    def arc(c, a, e):
        r = math.hypot(a[0] - c[0], a[1] - c[1])
        mx, my = (a[0] + e[0]) / 2 - c[0], (a[1] + e[1]) / 2 - c[1]
        k = r / math.hypot(mx, my)
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(V(*a), V(c[0] + mx * k, c[1] + my * k), V(*e))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05)); b.Add(s)

    r, n = R_CORNER, NOTCH_X
    seg((r, 0), (W - r, 0)); arc((W - r, r), (W - r, 0), (W, r))
    seg((W, r), (W, H - r)); arc((W - r, H - r), (W, H - r), (W - r, H))
    seg((W - r, H), (n + 1, H)); arc((n + 1, H - 1), (n + 1, H), (n, H - 1))
    seg((n, H - 1), (n, NOTCH_Y + 1)); arc((n - 1, NOTCH_Y + 1), (n, NOTCH_Y + 1), (n - 1, NOTCH_Y))
    seg((n - 1, NOTCH_Y), (1, NOTCH_Y)); arc((1, NOTCH_Y - 1), (1, NOTCH_Y), (0, NOTCH_Y - 1))
    seg((0, NOTCH_Y - 1), (0, r)); arc((r, r), (0, r), (r, 0))


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = PRJ_PRETTY if lib == PROJECT else os.path.join(FOOTPRINTS, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def courtyard(fp, grow=0.0):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    return (mm(bb.GetLeft()) - OX - grow, mm(bb.GetTop()) - OY - grow,
            mm(bb.GetRight()) - OX + grow, mm(bb.GetBottom()) - OY + grow)


def pad_xy(fp, num):
    p = [p for p in fp.Pads() if p.GetNumber() == num][0]
    return mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY


def overlaps(a, c):
    return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


def inside(poly, box, m=0.35):
    """Box (local mm) inside the board outline with margin m (analytic: rectangle, notch, corners)."""
    x1, y1, x2, y2 = box
    if x1 < m or y1 < m or x2 > W - m or y2 > H - m:
        return False
    if x1 < NOTCH_X + m and y2 > NOTCH_Y - m:
        return False
    r = R_CORNER
    for cx, cy, px, py in ((r, r, x1, y1), (W - r, r, x2, y1), (W - r, H - r, x2, y2)):
        if (px - cx) * (cx - (0 if cx < W / 2 else W)) <= 0 and (py - cy) * (cy - (0 if cy < H / 2 else H)) <= 0:
            if math.hypot(px - cx, py - cy) > r - m:
                return False
    return True


def build():
    b = pcbnew.LoadBoard(os.path.join(GEN, "template.kicad_pcb"))
    outline(b)
    poly = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(poly, False)
    pins = netlist()
    nets = {}
    for name in sorted(set(pins.values())):
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        nets[name] = ni
    root = str(uuid.uuid5(_ns, "ppg-root-sheet"))
    fps = {}
    for p in design.PARTS:
        fp = load_fp(p["fp"])
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(_ns, "ppg-sym" + p["ref"]))))
        fp.SetSheetfile(PROJECT + ".kicad_sch")
        fp.SetSheetname("")
        for k, v in (("LCSC", p["lcsc"]), ("MPN", p["mpn"])):
            if v:
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
        if not p["ref"].startswith(SHOW_REF):
            fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        b.Add(fp)
        for pad in fp.Pads():
            n = pins.get((p["ref"], pad.GetNumber()))
            if n:
                pad.SetNet(nets[n])
        fps[p["ref"]] = fp
    placed = []
    for ref, (x, y, rot) in FIXED.items():
        fp = fps[ref]
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(x, y))
        placed.append(courtyard(fp, 0.1))
    # LEDs: anode up, towards its resistor
    for i in range(6, 14):
        fp = fps["D%d" % i]
        if pad_xy(fp, "2")[1] > pad_xy(fp, "1")[1]:
            fp.SetOrientationDegrees(fp.GetOrientationDegrees() + 180)
    offs = sorted(((dx * 0.2, dy * 0.2) for dx in range(-60, 61) for dy in range(-60, 61)),
                  key=lambda d: d[0] ** 2 + d[1] ** 2)
    failed = []
    for ref, rot, aref, apin, dx, dy in ANCHORED:
        fp = fps[ref]
        fp.SetOrientationDegrees(rot)
        ax, ay = pad_xy(fps[aref], apin)
        tx, ty = round((ax + dx) / 0.05) * 0.05, round((ay + dy) / 0.05) * 0.05
        fp.SetPosition(V(tx, ty))
        c0 = courtyard(fp, 0.1)
        for ox, oy in offs:
            c = (c0[0] + ox, c0[1] + oy, c0[2] + ox, c0[3] + oy)
            if inside(poly, c) and not any(overlaps(c, q) for q in placed):
                fp.SetPosition(V(tx + ox, ty + oy))
                placed.append(c)
                break
        else:
            print("NO ROOM for %s near %s.%s" % (ref, aref, apin))
            failed.append(ref)
    if failed:
        print("unplaced:", failed)
    zones(b, nets)
    silkscreen(b, fps)
    b.SetFileName(PCB)
    pcbnew.SaveBoard(PCB, b)
    return b


def zone(b, net, layer, pts, priority=0, name=""):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    if net:
        z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(pcbnew.FromMM(0.2))
    z.SetMinThickness(pcbnew.FromMM(0.2))
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(V(x, y))
    b.Add(z)
    return z


CORE_ISLAND = [(23.6, 66.2), (56.0, 66.2), (56.0, 80.0), (23.6, 80.0)]   # In2: +0V9 under the XU316 and U3


def zones(b, nets):
    full = [(-1, -1), (W + 1, -1), (W + 1, H + 1), (-1, H + 1)]
    gnd = nets["GND"]
    zone(b, gnd, pcbnew.In1_Cu, full, 0, "GND plane")
    zone(b, gnd, pcbnew.In2_Cu, full, 0, "GND In2")
    zone(b, nets["/+0V9"], pcbnew.In2_Cu, CORE_ISLAND, 1, "+0V9 core")
    zone(b, gnd, pcbnew.B_Cu, full, 0, "GND back")
    zone(b, gnd, pcbnew.F_Cu, full, 0, "GND top")


def text(b, s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False, angle=0, just=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(angle)
    t.SetHorizJustify(just)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    b.Add(t)


def silkscreen(b, fps):
    text(b, "PARAKHNEVICH DESIGN", 32, 2.3, 1.2, bold=True)
    text(b, "PROJECT_PARAPORTAGUITAR  rev " + design.REV, 32, 4.3, 0.9)
    text(b, "GAIN / УСИЛЕНИЕ", 51, 39.6, 1.0, bold=True)
    text(b, "push: MONITOR", 51, 41.2, 0.8)
    text(b, "VOLUME / ГРОМКОСТЬ", 51, 62.6, 1.0, bold=True)
    text(b, "push: MUTE", 51, 64.2, 0.8)
    text(b, "GUITAR / ГИТАРА", 12.2, 43.3, 0.9, bold=True)
    text(b, "PHONES / УШИ", 15.0, 52.0, 0.9, bold=True, angle=90)
    text(b, "USB", 35.5, 23.0, 0.7)
    text(b, "MON", 38.5, 23.0, 0.7)
    for i, lab in enumerate(("-36", "-24", "-18", "-12", "-6", "CLIP")):
        text(b, lab, 43.5 + 3 * i, 14.2, 0.6)
    text(b, "dBFS", 61.2, 20.6, 0.6, angle=90)
    text(b, "USB-C  to phone / iPad", 32, 85.2 - 0.2, 0.7)
    # back: MagSafe ring position (the ring itself goes on the case), and the board name
    c = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(V(32, 47.5)); c.SetEnd(V(32 + 27.0, 47.5))
    c.SetLayer(pcbnew.B_SilkS); c.SetWidth(pcbnew.FromMM(0.15)); b.Add(c)
    text(b, "paraPortaGuitar  -  MagSafe ring here", 32, 47.5, 1.2, layer=pcbnew.B_SilkS)
    text(b, "USB Audio 2.0  /  XMOS XU316 + TI TAC5212", 32, 50.0, 0.9, layer=pcbnew.B_SilkS)


if __name__ == "__main__":
    b = build()
    print("board written:", len(b.GetFootprints()), "footprints")
