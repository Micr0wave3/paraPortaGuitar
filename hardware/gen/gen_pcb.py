"""Writes the board: outline, footprints with their nets and symbol links, placement, zones and
silkscreen. Nets come from the schematic's own netlist (kicad-cli), so schematic parity holds."""
import math, os, subprocess, tempfile, uuid
import pcbnew
import design, sexp
from sexp import find, find1
from schlib import _ns
from paths import GEN, KICAD_CLI, SCH, PCB, PRO, FOOTPRINTS, PRJ_PRETTY, PROJECT
from placement import OX, OY, W, H, R_CORNER, NOTCH_X, NOTCH_Y, FIXED, ANCHORED, MAGSAFE_C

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


# KiCad 10 ships no 3D model for these library footprints: gen_models.py makes them in the project
OWN_MODELS = ["Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal", "Jack_3.5mm_PJ31060-I_Horizontal",
              "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"]


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = PRJ_PRETTY if lib == PROJECT else os.path.join(FOOTPRINTS, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    if name in OWN_MODELS:              # replace the entry: Models() hands out copies
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/paraportaguitar.3dshapes/%s.step" % name
        m.m_Show = True
        fp.Add3DModel(m)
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
    silkscreen(b, fps, poly)
    b.SetFileName(PCB)
    pro = open(PRO, "rb").read() if os.path.exists(PRO) else None
    pcbnew.SaveBoard(PCB, b)
    if pro is not None:                  # SaveBoard rewrites the project from a fresh board's defaults,
        open(PRO, "wb").write(pro)       # dropping gen_sch's net classes: put the file back
    look(PCB)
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
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)     # solid to SMD pads, reliefs on through-hole
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(V(x, y))
    b.Add(z)
    return z


# In2: +0V9 under the XU316 and its decoupling, and a 4 mm strip to the buck's L2 and C5. Other nets'
# tracks stay off it (the routers keep it clear), so the rest of In2 is free for signals.
CORE_ISLAND = [(23.6, 66.2), (36.5, 66.2), (36.5, 71.2), (56.0, 71.2), (56.0, 75.2), (36.5, 75.2),
               (36.5, 80.0), (23.6, 80.0)]


def zones(b, nets):
    full = [(-1, -1), (W + 1, -1), (W + 1, H + 1), (-1, H + 1)]
    gnd = nets["GND"]
    zone(b, gnd, pcbnew.In1_Cu, full, 0, "GND plane")
    zone(b, gnd, pcbnew.In2_Cu, full, 0, "GND In2")
    zone(b, nets["/+0V9"], pcbnew.In2_Cu, CORE_ISLAND, 1, "+0V9 core")
    zone(b, gnd, pcbnew.B_Cu, full, 0, "GND back")
    zone(b, gnd, pcbnew.F_Cu, full, 0, "GND top")
    no_fills(b)


# areas without pour: (name, layer, outline). No In2 pour around the USB-C shell: the USB pair's tracks
# leave only scraps there, and a shell leg tied to a scrap is a starved thermal. The legs reach GND on
# F.Cu, In1 and B.Cu.
NO_FILL = [("no In2 pour at J1", pcbnew.In2_Cu, [(26.5, 86.0), (37.5, 86.0), (37.5, 96.0), (26.5, 96.0)])]


def no_fills(b):
    for name, layer, pts in NO_FILL:
        no_fill(b, layer, pts, name)


def no_fill(b, layer, pts, name):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetLayer(layer)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(V(x, y))
    b.Add(z)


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
    return t


def box_of(item, grow=0.0):
    bb = item.GetBoundingBox()
    return (mm(bb.GetLeft()) - OX - grow, mm(bb.GetTop()) - OY - grow,
            mm(bb.GetRight()) - OX + grow, mm(bb.GetBottom()) - OY + grow)


# spiral of offsets for the silkscreen search: nearest first, up to 10 mm
SILK_OFFS = sorted(((dx * 0.2, dy * 0.2) for dx in range(-50, 51) for dy in range(-50, 51)),
                   key=lambda d: d[0] ** 2 + d[1] ** 2)


def silkscreen(b, fps, poly):
    """Front labels and the J/SW/U references, each moved to the nearest spot clear of every part's
    courtyard, the pads and the other labels."""
    taken = [courtyard(f, 0.15) for f in fps.values()]
    names = list(fps)
    for r, f in fps.items():
        for p in f.Pads():
            taken.append(box_of(p, 0.2))
            names.append(r + "." + p.GetNumber())

    def fits(item, x, y, reach=10.0):
        item.SetPosition(V(x, y))
        b0 = box_of(item)
        for ox, oy in SILK_OFFS:
            if ox * ox + oy * oy > reach * reach:
                break
            c = (b0[0] + ox, b0[1] + oy, b0[2] + ox, b0[3] + oy)
            if inside(poly, c, 0.5) and not any(overlaps(c, q) for q in taken):
                item.SetPosition(V(x + ox, y + oy))
                taken.append(c)
                names.append("label")
                return True
        item.SetPosition(V(x, y))
        return False

    def label(s, x, y, size=1.0, **kw):
        t = text(b, s, x, y, size, **kw)
        for k in (1.0, 0.85, 0.7):              # shrink a step or two before giving up
            t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size * k), pcbnew.FromMM(size * k)))
            t.SetTextThickness(pcbnew.FromMM(size * k * (0.2 if kw.get("bold") else 0.15)))
            if fits(t, x, y):
                return
        b0 = box_of(t)
        hit = sorted(set(names[i] for i, q in enumerate(taken) if overlaps(b0, q)))
        print("NO ROOM for silkscreen %r at %.1f,%.1f, hits %s" % (s, x, y, hit[:8]))

    label("PARAKHNEVICH DESIGN", 32, 2.3, 1.2, bold=True)
    label("PROJECT_PARAPORTAGUITAR  rev " + design.REV, 32, 4.3, 0.9)
    # knob names run up the free strip along the right edge, beside each knob
    label("GAIN / УСИЛЕНИЕ", 61.0, 31.0, 1.0, bold=True, angle=90)
    label("push: MONITOR", 62.8, 31.0, 0.8, angle=90)
    label("VOLUME / ГРОМКОСТЬ", 61.0, 54.0, 1.0, bold=True, angle=90)
    label("push: MUTE", 62.8, 54.0, 0.8, angle=90)
    label("<<  GUITAR / ГИТАРА", 31.5, 32.1, 0.9, bold=True)     # behind the jack, on its axis
    label("PHONES / УШИ", 14.0, 51.0, 0.9, bold=True, angle=90)
    label("USB", 35.5, 23.0, 0.7)
    label("MON", 38.5, 23.0, 0.7)
    for i, lab in enumerate(("-36", "-24", "-18", "-12", "-6", "CLIP")):
        label(lab, 43.5 + 3 * i, 14.2, 0.6)
    label("dBFS", 61.2, 20.6, 0.6, angle=90)
    label("USB-C  to phone / iPad", 19.0, 92.0, 0.7)
    for ref, f in fps.items():                  # then the references, within 3 mm of their part or hidden
        if ref.startswith(SHOW_REF) and f.Reference().IsVisible():
            x1, y1, x2, y2 = courtyard(f)
            if not fits(f.Reference(), (x1 + x2) / 2, y1 - 0.8, 3.0):
                f.Reference().SetVisible(False)
    # back: MagSafe ring position (the ring itself goes on the case), and the board name
    c = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE)
    mx, my = MAGSAFE_C
    c.SetCenter(V(mx, my)); c.SetEnd(V(mx + 27.0, my))
    c.SetLayer(pcbnew.B_SilkS); c.SetWidth(pcbnew.FromMM(0.15)); b.Add(c)
    text(b, "paraPortaGuitar  -  MagSafe ring here", mx, my, 1.2, layer=pcbnew.B_SilkS)
    text(b, "USB Audio 2.0  /  XMOS XU316 + TI TAC5212", mx, my + 2.5, 0.9, layer=pcbnew.B_SilkS)


def look(path):
    """Black solder mask and white silkscreen in the stackup (KiCad's Python can't reach the stackup,
    so the saved file is edited). Renders use them with --use-board-stackup-colors. KiCad's "Black"
    preset is see-through enough that the copper pours tint it brown in the 3D view; a near-opaque black
    looks like a real black board, where the traces barely show."""
    import re
    s = open(path, encoding="utf-8").read()
    mask, silk, laminate = "#0C0C0EF2", "White", "#161618FF"
    for kind, color in (("Top Solder Mask", mask), ("Bottom Solder Mask", mask), ("Top Silk Screen", silk),
                        ("Bottom Silk Screen", silk), ("prepreg", laminate), ("core", laminate)):
        s = re.sub(r'(\(type "%s"\)\n)(\t+)(?:\(color "[^"]*"\)\n\t+)?' % kind,
                   lambda m: '%s%s(color "%s")\n%s' % (m.group(1), m.group(2), color, m.group(2)), s)
    open(path, "w", encoding="utf-8", newline="\n").write(s)


if __name__ == "__main__":
    b = build()
    print("board written:", len(b.GetFootprints()), "footprints")
