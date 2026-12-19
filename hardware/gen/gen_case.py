"""Cyberpunk 3D-printable case for paraPortaGuitar: tray, deck, jack hood and two knobs.

Needs CadQuery (an ordinary Python 3.10-3.12 with `pip install cadquery`, not KiCad's Python):
    python gen_case.py            # parts, fit check against the board, renders
    python gen_case.py --no-render
    python gen_case.py --assembly     # also case + board as one STEP (about 45 MB)

Writes to hardware/case/: one STL per part, already turned the way it prints (no supports needed),
the parts as STEP in their assembled position, and PNG renders.
The fit check loads hardware/paraportaguitar_board.step (make_outputs.py writes it) and fails if any
part touches a component, the board or another part.

Frame: board-local mm, x right, y down from the board's top edge (the camera side), z up from the
board's top copper. The CAD frame is (x, -y, z).

The parts, bottom to top:
  tray   sits on the phone. MagSafe ring recess on the back, four standoffs with pilot holes for M2
         screws, two posts under the knobs so pushing them does not bend the board, a cradle under
         the 6.35 mm jack's thread.
  deck   the lid. Screws go through it into the tray (4x M2x12). Light pipes over the eight LEDs,
         holes for the encoder bushings, vents over the XU316, engraved labels and panel lines.
  hood   the armoured cap over the 6.35 mm jack, which is taller than the rest. A 45-degree lip on
         three sides sits under the deck's chamfered window, so the deck holds it down.
  knob   x2, 12-sided, D-bore for the EC11's 6 mm shaft, recess for its M7 nut if you fit it.
"""
import math
import os
import sys

import cadquery as cq

from paths import HW
from placement import W, H, R_CORNER, NOTCH_X, NOTCH_Y, HOLES, MAGSAFE_C

OUT = os.path.join(HW, "case")
BOARD_STEP = os.environ.get("PPG_BOARD_STEP", os.path.join(HW, "paraportaguitar_board.step"))
FONT = "Consolas"

# ---------------------------------------------------------------- dimensions (mm)
PCB_T = 1.6
CLR = 0.4                    # board edge to wall
WALL = 2.0                   # side walls
WALL_TOP = 1.6               # top edge, the camera side: thinner, the case stays close to the board
WALL_NOTCH = 1.6             # wall at the headphone notch: its outer face meets the jack's nozzle tip
GAP = 3.0                    # under the board: the through-hole pins
FLOOR = 2.0
Z_BOT = -(PCB_T + GAP + FLOOR)          # -6.6: the back, on the phone
Z_FLOOR = Z_BOT + FLOOR                 # -4.6
CEIL = 7.0                   # deck ceiling above the board (the encoders' frames reach 6.5)
DECK_T = 1.8
Z_TOP = CEIL + DECK_T                   # 8.8
ENGRAVE = 0.4

SHAFTS = {"GAIN": (51.0, 31.0), "VOLUME": (51.0, 54.0)}
LEDS = [("USB", 35.5), ("MON", 38.5)] + [(t, 43.5 + 3 * i) for i, t in
                                          enumerate(("-36", "-24", "-18", "-12", "-6", "CLIP"))]
LED_Y = 20.6
J5_AXIS = (32.11, 8.14)      # 6.35 mm jack: thread axis (y, z); thread to x -3.09
J5_HOLE = 11.6               # clears the 11.2 mm boss in front of the thread
J2_AXIS = (6.05, 2.4)        # 3.5 mm jack: nozzle axis (x, z), nozzle tip at y 59.05
USB = (32.0, 1.63)           # USB-C: centre (x, z); plug overmold up to 12.35 x 6.5
MAGSAFE = MAGSAFE_C + (57.0, 43.0, 0.7)   # centre x, y, outer and inner diameter, depth

# hood: outline (y down) of the armoured cap over J5; the arrow end points into the board
HOOD_TOP = 18.0
HOOD_WALL = 1.8
HOOD_PTS = [(-2.4, 20.9), (22.4, 20.9), (25.8, 26.0), (25.8, 38.2), (22.4, 43.3), (-2.4, 43.3)]
HOOD_FIT = 0.2               # gap to the deck's window
LIP = 2.4                    # the hood's 45-degree lip under the deck
KNOB_D, KNOB_Z0, KNOB_Z1 = 16.0, 9.3, 21.4

GRAPHITE = (0.20, 0.21, 0.24)
NEON = (0.98, 0.88, 0.05)


# ---------------------------------------------------------------- helpers (y down in, CAD frame out)
def V(x, y, z=0.0):
    return cq.Vector(x, -y, z)


def prism(pts, z1, z2):
    return cq.Workplane("XY").polyline([(x, -y) for x, y in pts]).close().extrude(z2 - z1).translate((0, 0, z1))


def box(x1, x2, y1, y2, z1, z2):
    return cq.Workplane("XY").box(x2 - x1, y2 - y1, z2 - z1, centered=False).translate((x1, -y2, z1))


def cyl_z(x, y, d, z1, z2):
    return cq.Workplane("XY").circle(d / 2).extrude(z2 - z1).translate((x, -y, z1))


def cyl_x(x1, x2, y, z, d):
    return cq.Workplane("YZ").circle(d / 2).extrude(x2 - x1).translate((x1, -y, z))


def cyl_y(y1, y2, x, z, d):
    """cylinder along y (down) from y1 to y2"""
    return cq.Workplane("XZ").circle(d / 2).extrude(y2 - y1).translate((x, -y1, z))


def wire(pts, z):
    return cq.Wire.makePolygon([V(x, y, z) for x, y in pts], close=True)


def offset_pts(pts, d):
    """polygon (y down) offset outwards by d, sharp corners kept"""
    w = wire(pts, 0).offset2D(d, "intersection")[0]
    out = [(round(v.X, 4), round(-v.Y, 4)) for v in w.Vertices()]
    return out


def frustum(pts, z1, d1, z2, d2):
    """ruled solid between the polygon offset by d1 at z1 and offset by d2 at z2"""
    w1 = wire(pts, 0).offset2D(d1, "intersection")[0].translate((0, 0, z1)) if d1 else wire(pts, z1)
    w2 = wire(pts, 0).offset2D(d2, "intersection")[0].translate((0, 0, z2)) if d2 else wire(pts, z2)
    return cq.Workplane("XY").add(cq.Solid.makeLoft([w1, w2], True))


def text(s, size, x, y, z, depth=1.0, angle=0.0, halign="center", mirror=False, kind="bold"):
    t = cq.Workplane("XY").text(s, size, depth, kind=kind, halign=halign, valign="center", font=FONT)
    if mirror:
        t = t.mirror("YZ")
    if angle:
        t = t.rotate((0, 0, 0), (0, 0, 1), angle)
    return t.translate((x, -y, z))


def engrave_top(s, size, x, y, z_face, **kw):
    """text cut ENGRAVE deep into a face at z_face that looks up"""
    return text(s, size, x, y, z_face - ENGRAVE, depth=ENGRAVE + 1.0, **kw)


def union_all(items):
    items = [i for i in items if i is not None]
    out = items[0]
    for i in items[1:]:
        out = out.union(i)
    return out


# ---------------------------------------------------------------- outlines
def board_pts(n=12):
    """the board outline (gen_pcb.outline), arcs as n-segment polylines, y down"""
    r, nx, ny = R_CORNER, NOTCH_X, NOTCH_Y
    pts = []

    def arc(cx, cy, rad, a0, a1):
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            p = (cx + rad * math.cos(a), cy + rad * math.sin(a))
            if not pts or math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-6:
                pts.append(p)
    arc(r, r, r, 180, 270)
    arc(W - r, r, r, 270, 360)
    arc(W - r, H - r, r, 0, 90)
    arc(nx + 1, H - 1, 1, 90, 180)
    arc(nx - 1, ny + 1, 1, 0, -90)
    arc(1, ny - 1, 1, 90, 180)
    return pts


OUT_L, OUT_R = -(CLR + WALL), W + CLR + WALL
OUT_T, OUT_B = -(CLR + WALL_TOP), H + CLR + WALL
NX_O, NY_O = NOTCH_X - CLR - WALL, NOTCH_Y + CLR + WALL_NOTCH    # the notch is x < 12, y > 57


def outer_pts():
    """the case outline: the board's round corners become 45-degree cuts, 2 mm of wall across them"""
    d = (R_CORNER + CLR + WALL) * math.sqrt(2)
    r = R_CORNER
    k_tl = 2 * r - d                       # x + y = k_tl
    k_tr = (W - r) - r + d                 # x - y = k_tr
    k_br = (W - r) + (H - r) + d           # x + y = k_br
    c2 = 2.0
    return [(OUT_L, k_tl - OUT_L), (k_tl - OUT_T, OUT_T), (k_tr + OUT_T, OUT_T), (OUT_R, OUT_R - k_tr),
            (OUT_R, k_br - OUT_R), (k_br - OUT_B, OUT_B), (NX_O + c2, OUT_B), (NX_O, OUT_B - c2),
            (NX_O, NY_O), (OUT_L + c2, NY_O), (OUT_L, NY_O - c2)]


def cavity(z1, z2):
    w = wire(board_pts(), 0).offset2D(CLR, "arc")[0]
    return cq.Workplane("XY").add(cq.Face.makeFromWires(w)).wires().toPending().extrude(z2 - z1).translate((0, 0, z1))


def outer(z1, z2, d=0.0):
    pts = outer_pts() if not d else offset_pts(outer_pts(), d)
    return prism(pts, z1, z2)


# ---------------------------------------------------------------- shared cuts
def port_cuts():
    """openings shared by tray and deck: USB-C, headphone nozzle"""
    ux, uz = USB
    usb = (cq.Workplane("XZ").rect(13.0, 7.0).extrude(-8.0).edges("|Y").fillet(2.0)
           .translate((ux, -(H - 2.0), uz)))
    j2x, j2z = J2_AXIS
    nozzle = cyl_y(NOTCH_Y - 1.0, NY_O + 1.0, j2x, j2z, 5.4)
    nozzle_slot = box(j2x - 2.7, j2x + 2.7, NOTCH_Y - 1.0, NY_O + 1.0, -0.1, j2z)   # deck slides down over it
    return usb, nozzle, nozzle_slot


# ---------------------------------------------------------------- tray
def make_tray():
    t = outer(Z_BOT, 0.0).edges("<Z").chamfer(1.0)
    t = t.cut(cavity(Z_FLOOR, 1.0))
    posts = [cyl_z(x, y, 5.5, Z_FLOOR - 0.01, -PCB_T) for x, y in HOLES.values()]
    posts += [cyl_z(x, y, 6.0, Z_FLOOR - 0.01, -PCB_T) for x, y in SHAFTS.values()]
    t = t.union(union_all(posts))
    for x, y in HOLES.values():                     # pilot holes for M2 thread-forming screws
        t = t.cut(cyl_z(x, y, 1.7, Z_BOT + 0.8, 0.0))
    # cradle under the 6.35 mm jack's thread, in the left wall: fills the hood's slot from below
    jy, jz = J5_AXIS
    t = t.union(box(OUT_L, -CLR, jy - J5_HOLE / 2 + 0.1, jy + J5_HOLE / 2 - 0.1, -0.01, jz)
                .cut(cyl_x(OUT_L - 1, 0, jy, jz, J5_HOLE)))
    usb, nozzle, _ = port_cuts()
    t = t.cut(usb).cut(nozzle)
    # panel line round the outside
    t = t.cut(outer(-3.6, -3.0).cut(outer(-3.6, -3.0, -0.45)))
    # back: MagSafe ring recess, labels (read from behind, so mirrored)
    mx, my, od, idia, dep = MAGSAFE
    ring = cyl_z(mx, my, od, Z_BOT - 1, Z_BOT + dep).cut(cyl_z(mx, my, idia, Z_BOT - 2, Z_BOT + 1))
    t = t.cut(ring)
    back = [text("PARAPORTA//GUITAR", 3.4, 40.0, 84.5, Z_BOT - 1, depth=1 + ENGRAVE, mirror=True),
            text("PPG-01  //  USB AUDIO 2.0", 2.0, 40.0, 89.5, Z_BOT - 1, depth=1 + ENGRAVE, mirror=True,
                 kind="regular"),
            text("^^ CAMERA SIDE ^^", 2.4, 32.0, 6.5, Z_BOT - 1, depth=1 + ENGRAVE, mirror=True),
            text("MAGSAFE RING", 2.0, mx, my - 2.0, Z_BOT - 1, depth=1 + ENGRAVE, mirror=True),
            text("56 MM", 2.0, mx, my + 1.6, Z_BOT - 1, depth=1 + ENGRAVE, mirror=True, kind="regular")]
    for b in back:
        t = t.cut(b)
    return t


# ---------------------------------------------------------------- deck
def hex_grid(x1, x2, y1, y2, af=2.2, pitch=3.1):
    pts = []
    row = 0
    y = y1
    while y <= y2 + 1e-9:
        x = x1 + (pitch / 2 if row % 2 else 0.0)
        while x <= x2 + 1e-9:
            pts.append((x, -y))
            x += pitch
        y += pitch * math.sqrt(3) / 2
        row += 1
    return (cq.Workplane("XY").pushPoints(pts).polygon(6, af / math.cos(math.radians(30)))
            .extrude(DECK_T + 2).translate((0, 0, CEIL - 1)))


def stripes(x1, x2, y1, y2, z_face, width=1.1, pitch=2.4):
    """45-degree hazard stripes engraved into a rectangle"""
    bars = []
    n = int((x2 - x1 + y2 - y1) / pitch) + 2
    for i in range(n):
        c = x1 - (y2 - y1) + i * pitch
        bars.append(box(c, c + width, y1 - 30, y2 + 30, z_face - ENGRAVE, z_face + 1)
                    .rotate(V(c, (y1 + y2) / 2, 0), V(c, (y1 + y2) / 2, 1), 45))
    return union_all(bars).intersect(box(x1, x2, y1, y2, z_face - ENGRAVE, z_face + 1))


def make_deck():
    d = outer(0.0, Z_TOP).edges(">Z").chamfer(1.2)
    d = d.cut(cavity(-1.0, CEIL))
    # screw columns, M2 clearance, counterbore for the cap head
    for x, y in HOLES.values():
        d = d.union(cyl_z(x, y, 5.0, 0.0, CEIL + 0.01))
        d = d.cut(cyl_z(x, y, 2.4, -1, Z_TOP + 1)).cut(cyl_z(x, y, 4.4, Z_TOP - 2.2, Z_TOP + 1))
    # light pipes: a comb from the deck down to just above the LEDs, one window per LED
    for x1, x2 in ((34.0, 40.0), (42.0, 60.0)):
        d = d.union(box(x1, x2, LED_Y - 1.7, LED_Y + 1.7, 1.3, CEIL + 0.01))
    for _, x in LEDS:
        d = d.cut(box(x - 0.9, x + 0.9, LED_Y - 1.3, LED_Y + 1.3, 0.0, CEIL - 0.8))   # channel
        d = d.cut(box(x - 0.7, x + 0.7, LED_Y - 1.1, LED_Y + 1.1, 0.0, Z_TOP + 1))    # window
    # encoder bushings
    for x, y in SHAFTS.values():
        d = d.cut(cyl_z(x, y, 7.6, -1, Z_TOP + 1))
    # window for the hood, chamfered underneath to take its lip
    win = offset_pts(HOOD_PTS, HOOD_FIT)
    d = d.cut(prism([(OUT_L - 1, p[1]) if p[0] < 0 else p for p in win], -1, Z_TOP + 1))
    d = d.cut(frustum(HOOD_PTS, CEIL - 0.01, HOOD_FIT + 1.0 + 0.01, CEIL + 1.0, HOOD_FIT)
              .intersect(box(-CLR, 40, 0, 60, 0, Z_TOP)))
    # ports
    usb, nozzle, nozzle_slot = port_cuts()
    d = d.cut(usb).cut(nozzle).cut(nozzle_slot)
    # vents over the XU316
    d = d.cut(hex_grid(22.0, 40.0, 64.5, 82.0))
    # ---- engraving
    z = Z_TOP
    cuts = [engrave_top("PARAPORTA//GUITAR", 4.0, 32.0, 4.6, z),
            engrave_top("USB AUDIO 2.0 // 24 BIT // PPG-01", 1.7, 32.0, 9.4, z, kind="regular"),
            engrave_top("PHONES", 1.9, 6.0, 55.3, z),
            engrave_top("USB-C", 2.2, 32.0, 86.0, z),
            engrave_top("SVC PORT", 1.6, 50.0, 82.6, z, kind="regular"),
            stripes(42.5, 57.5, 84.5, 93.0, z)]
    for name, (x, y) in SHAFTS.items():
        cuts.append(engrave_top(name, 2.6, 41.2, y - 1.4, z, halign="right"))
        cuts.append(engrave_top("PUSH: " + ("MONITOR" if name == "GAIN" else "MUTE"), 1.4, 41.2, y + 1.6, z,
                                halign="right", kind="regular"))
        for i in range(18):                      # 18 detent ticks round the knob
            a = math.radians(i * 20)
            ln = 1.6 if i % 3 == 0 else 1.0
            r0 = KNOB_D / 2 + 1.2
            tick = (box(-0.25, 0.25, -(r0 + ln), -r0, z - ENGRAVE, z + 1)
                    .rotate((0, 0, 0), (0, 0, 1), math.degrees(a)).translate((x, -y, 0)))
            cuts.append(tick)
    for lab, x in LEDS:
        cuts.append(engrave_top(lab, 1.25, x, LED_Y - 3.2, z, kind="regular"))
    cuts.append(engrave_top("dBFS", 1.25, 62.0, LED_Y, z, angle=90, kind="regular"))
    # panel line 3 mm in from the edge, and a cut-corner accent
    inner = offset_pts(outer_pts(), -3.0)
    cuts.append(prism(inner, z - ENGRAVE, z + 1).cut(prism(offset_pts(outer_pts(), -3.5), z - 1, z + 2)))
    for c in cuts:
        d = d.cut(c)
    return d


# ---------------------------------------------------------------- hood
def make_hood():
    h = prism(HOOD_PTS, 0.0, HOOD_TOP)
    h = h.faces(">Z").edges().chamfer(1.2)
    inner = offset_pts(HOOD_PTS, -HOOD_WALL)
    h = h.cut(prism(inner, -1, HOOD_TOP - HOOD_WALL))
    # the lip: 45 degrees from the deck's top chamfer down, on the three sides inside the case
    lip = frustum(HOOD_PTS, CEIL - LIP + 1.0, LIP, CEIL + 1.0, 0.0).cut(prism(HOOD_PTS, 0, HOOD_TOP))
    h = h.union(lip.intersect(box(-CLR, 40, 0, 60, 0, HOOD_TOP)))
    # the walls inside the case stop 1.3 above the board, clear of the small parts; the outer wall
    # stands on the tray
    h = h.cut(box(-CLR, 40, 0, 60, -1, 1.3))
    # jack thread: round hole, open at the bottom so the hood drops over it
    jy, jz = J5_AXIS
    h = h.cut(cyl_x(OUT_L - 1, 0.5, jy, jz, J5_HOLE)).cut(box(OUT_L - 1, 0.5, jy - J5_HOLE / 2, jy + J5_HOLE / 2, -1, jz))
    # top: chevrons pointing at the input, label
    z = HOOD_TOP
    for i in range(3):
        cx = 3.0 + 3.4 * i
        pts = [(cx, 29.0), (cx + 3.0, 25.6), (cx + 4.4, 25.6), (cx + 1.4, 29.0), (cx + 4.4, 32.4), (cx + 3.0, 32.4)]
        h = h.cut(prism(pts, z - 0.5, z + 1))
    h = h.cut(engrave_top("INPUT", 3.0, 7.6, 37.0, z))
    h = h.cut(engrave_top("1/4\" HI-Z", 1.6, 7.6, 40.4, z, kind="regular"))
    h = h.cut(stripes(16.5, 22.5, 25.0, 39.5, z, width=1.0, pitch=2.2))
    return h


# ---------------------------------------------------------------- knob
def make_knob():
    k = (cq.Workplane("XY").polygon(12, KNOB_D / math.cos(math.radians(15))).extrude(KNOB_Z1 - KNOB_Z0))
    k = k.edges(">Z").chamfer(1.4).edges("<Z").chamfer(0.5)
    # bottom recess for the bushing and an M7 nut, D-bore for the shaft (6 mm, 4.5 across the flat)
    k = k.cut(cyl_z(0, 0, 11.5, -1, 11.2 - KNOB_Z0))
    k = k.cut(cyl_z(0, 0, 8.0, -1, 14.0 - KNOB_Z0))
    # the shaft's flat faces +x (gen_models.ec11e), so does the pointer
    bore = cyl_z(0, 0, 6.15, 0, 20.3 - KNOB_Z0).cut(box(4.6 - 3.075, 5, -5, 5, -1, 30))
    k = k.cut(bore)
    # pointer: slot on the top and down the face over the flat, machined ring
    top = KNOB_Z1 - KNOB_Z0
    k = k.cut(box(1.5, KNOB_D, -0.5, 0.5, top - 0.7, top + 1))
    k = k.cut(box(KNOB_D / 2 * math.cos(math.radians(15)) - 0.7, KNOB_D, -0.6, 0.6, 2.0, top + 1))
    ring = (cq.Workplane("XY").polygon(12, KNOB_D / math.cos(math.radians(15)) + 2).extrude(0.6)
            .cut(cq.Workplane("XY").polygon(12, KNOB_D / math.cos(math.radians(15)) - 1.0).extrude(0.6))
            .translate((0, 0, top * 0.38)))
    k = k.cut(ring)
    return k.translate((0, 0, KNOB_Z0))


def knobs(k):
    return {name: k.translate((x, -y, 0)) for name, (x, y) in SHAFTS.items()}


# ---------------------------------------------------------------- board (for the fit check and renders)
def load_board(path):
    """leaves of the board STEP as (cq.Shape in the case frame, rgb or None, name)"""
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.XCAFDoc import XCAFDoc_ShapeTool
    from OCP.XCAFPrs import XCAFPrs_DocumentExplorer, XCAFPrs_DocumentExplorerFlags_OnlyLeafNodes, XCAFPrs
    from OCP.XCAFPrs import XCAFPrs_IndexedDataMapOfShapeStyle
    from OCP.TopLoc import TopLoc_Location
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TDataStd import TDataStd_Name

    doc = TDocStd_Document(TCollection_ExtendedString("board"))
    rd = STEPCAFControl_Reader()
    rd.SetColorMode(True)
    rd.SetNameMode(True)
    if rd.ReadFile(path) != IFSelect_RetDone:
        raise SystemExit("cannot read " + path)
    rd.Transfer(doc)
    ex = XCAFPrs_DocumentExplorer(doc, XCAFPrs_DocumentExplorerFlags_OnlyLeafNodes)
    # KiCad's STEP: x = 100 + board x, y = -(50 + board y), z = 0 at the board's bottom
    move = cq.Location(cq.Vector(-100.0, 50.0, -PCB_T))
    leaves = []
    while ex.More():
        node = ex.Current()
        base = XCAFDoc_ShapeTool.GetShape_s(node.RefLabel)
        loc = node.Location
        name = ""
        attr = TDataStd_Name()
        lab = node.Label if hasattr(node, "Label") else node.RefLabel
        if lab.FindAttribute(TDataStd_Name.GetID_s(), attr):
            name = attr.Get().ToExtString()
        styles = XCAFPrs_IndexedDataMapOfShapeStyle()
        XCAFPrs.CollectStyleSettings_s(node.RefLabel, TopLoc_Location(), styles)
        default = None
        if node.Style.IsSetColorSurf():
            c = node.Style.GetColorSurf()
            default = (c.Red(), c.Green(), c.Blue())
        parts = []
        for i in range(1, styles.Size() + 1):
            st = styles.FindFromIndex(i)
            if st.IsSetColorSurf():
                c = st.GetColorSurf()
                parts.append((styles.FindKey(i), (c.Red(), c.Green(), c.Blue())))
        whole = cq.Shape.cast(base.Located(loc)).moved(move)
        if parts and len(parts) > 1 or (parts and default is None):
            for sub, col in parts:
                leaves.append((cq.Shape.cast(sub.Located(loc)).moved(move), col, name, whole))
        else:
            leaves.append((whole, default, name, whole))
        ex.Next()
    return leaves


def fit_check(parts, leaves):
    """volume shared by each part and the board's solids, and between the parts (should be ~0)"""
    problems = []
    seen = set()
    solids = []
    for _, _, name, whole in leaves:
        if id(whole) in seen:
            continue
        seen.add(id(whole))
        for s in whole.Solids():
            solids.append((s, name))
    for pname, wp in parts.items():
        shp = wp.val()
        bb = shp.BoundingBox()
        for s, name in solids:
            sb = s.BoundingBox()
            if sb.xmin > bb.xmax or sb.xmax < bb.xmin or sb.ymin > bb.ymax or sb.ymax < bb.ymin \
                    or sb.zmin > bb.zmax or sb.zmax < bb.zmin:
                continue
            v = shp.intersect(s).Volume()
            if v > 0.02:
                c = sb.center
                problems.append("%s hits %s at board (%.1f, %.1f, %.1f): %.2f mm3"
                                % (pname, name or "?", c.x, -c.y, c.z, v))
    names = list(parts)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = parts[names[i]].val(), parts[names[j]].val()
            v = a.intersect(b).Volume()
            if v > 0.02:
                problems.append("%s and %s overlap: %.2f mm3" % (names[i], names[j], v))
    return problems


# ---------------------------------------------------------------- render (VTK, off screen)
def render(items, path, cam, size=(1600, 1200), bg=((0.02, 0.03, 0.06), (0.10, 0.06, 0.16)), zoom=1.0):
    """items: (cq.Shape, rgb). cam: (position, focal point, view up) in the CAD frame."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    import numpy as np

    ren = vtk.vtkRenderer()
    ren.GradientBackgroundOn()
    ren.SetBackground(*bg[0])
    ren.SetBackground2(*bg[1])
    for shp, rgb in items:
        verts, tris = shp.tessellate(0.03, 0.2)
        if not tris:
            continue
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(np.array([(v.x, v.y, v.z) for v in verts], dtype=np.float64), deep=True))
        t = np.array(tris, dtype=np.int64)
        ca = vtk.vtkCellArray()
        ca.SetData(numpy_to_vtkIdTypeArray(np.arange(0, 3 * len(t) + 1, 3, dtype=np.int64), deep=True),
                   numpy_to_vtkIdTypeArray(t.ravel(), deep=True))
        pd = vtk.vtkPolyData()
        pd.SetPoints(pts)
        pd.SetPolys(ca)
        nm = vtk.vtkPolyDataNormals()
        nm.SetInputData(pd)
        nm.SetFeatureAngle(35)
        nm.SplittingOn()
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputConnection(nm.GetOutputPort())
        ac = vtk.vtkActor()
        ac.SetMapper(mp)
        p = ac.GetProperty()
        p.SetColor(*(rgb or (0.35, 0.36, 0.38)))
        p.SetAmbient(0.22)
        p.SetDiffuse(0.75)
        p.SetSpecular(0.35)
        p.SetSpecularPower(30)
        ren.AddActor(ac)
    kit = vtk.vtkLightKit()
    kit.SetKeyLightIntensity(1.15)
    kit.AddLightsToRenderer(ren)
    rim = vtk.vtkLight()                     # magenta rim light, cyan fill: the neon street look
    rim.SetPosition(-200, 300, -60)
    rim.SetFocalPoint(32, -47, 0)
    rim.SetColor(1.0, 0.2, 0.7)
    rim.SetIntensity(0.55)
    ren.AddLight(rim)
    fill = vtk.vtkLight()
    fill.SetPosition(300, -300, 120)
    fill.SetFocalPoint(32, -47, 0)
    fill.SetColor(0.2, 0.9, 1.0)
    fill.SetIntensity(0.35)
    ren.AddLight(fill)
    cm = ren.GetActiveCamera()
    cm.SetPosition(*cam[0])
    cm.SetFocalPoint(*cam[1])
    cm.SetViewUp(*cam[2])
    cm.SetViewAngle(24)
    ren.ResetCamera()
    cm.Zoom(zoom)
    ren.ResetCameraClippingRange()
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.AddRenderer(ren)
    win.SetSize(size[0] * 2, size[1] * 2)     # drawn at twice the size and scaled down: anti-aliasing
    win.Render()                               # (VTK's FXAA renders black off screen on this machine)
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.ReadFrontBufferOff()
    grab.Update()
    small = vtk.vtkImageResize()
    small.SetInputConnection(grab.GetOutputPort())
    small.SetOutputDimensions(size[0], size[1], 1)
    small.InterpolateOn()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(path)
    wr.SetInputConnection(small.GetOutputPort())
    wr.Write()


# ---------------------------------------------------------------- main
def print_pose(name, wp):
    """turn a part the way it prints: flat face down, at z = 0"""
    s = wp
    if name in ("deck", "hood") or name.startswith("knob"):
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = s.val().BoundingBox()
    return s.translate((-bb.center.x, -bb.center.y, -bb.zmin))


def main():
    os.makedirs(OUT, exist_ok=True)
    print("building parts ...", flush=True)
    tray, deck, hood, knob = make_tray(), make_deck(), make_hood(), make_knob()
    kn = knobs(knob)
    parts = {"tray": tray, "deck": deck, "hood": hood, "knob_gain": kn["GAIN"], "knob_volume": kn["VOLUME"]}
    for n, p in parts.items():
        if not p.val().isValid():
            raise SystemExit("invalid solid: " + n)
        bb = p.val().BoundingBox()
        print("  %-12s %5.1f x %5.1f x %5.1f mm, %5.1f cm3" % (n, bb.xlen, bb.ylen, bb.zlen, p.val().Volume() / 1000))

    leaves = []
    if os.path.exists(BOARD_STEP):
        print("fit check against", os.path.relpath(BOARD_STEP, HW), flush=True)
        leaves = load_board(BOARD_STEP)
        problems = fit_check(parts, leaves)
        for p in problems:
            print("  FIT:", p)
        print("fit check: %d problems" % len(problems))
    else:
        problems = None
        print("no board STEP (run make_outputs.py first): fit check skipped")

    # files: printable STL (print pose) and STEP (assembled pose)
    for n in ("tray", "deck", "hood"):
        cq.exporters.export(print_pose(n, parts[n]), os.path.join(OUT, "ppg_%s.stl" % n),
                            tolerance=0.01, angularTolerance=0.1)
        cq.exporters.export(parts[n], os.path.join(OUT, "ppg_%s.step" % n))
    cq.exporters.export(print_pose("knob", knob), os.path.join(OUT, "ppg_knob.stl"), tolerance=0.01,
                        angularTolerance=0.1)
    cq.exporters.export(knob, os.path.join(OUT, "ppg_knob.step"))
    if "--assembly" not in sys.argv:            # case + board as one STEP: about 45 MB, on request only
        print("written:", ", ".join(sorted(os.listdir(OUT))))
    else:
        export_assembly(parts)
    if "--no-render" not in sys.argv:
        render_all(parts, knob, leaves)
    if problems:
        sys.exit(1)


def export_assembly(parts):
    assy = cq.Assembly(name="paraPortaGuitar_case")
    for n, p in parts.items():
        assy.add(p, name=n, color=cq.Color(*(NEON if n == "hood" or n.startswith("knob") else GRAPHITE)))
    if os.path.exists(BOARD_STEP):
        assy.add(cq.importers.importStep(BOARD_STEP).translate((-100.0, 50.0, -PCB_T)), name="board",
                 color=cq.Color(0.05, 0.05, 0.06))
    assy.export(os.path.join(OUT, "ppg_case_assembly.step"))
    print("written:", ", ".join(sorted(os.listdir(OUT))))


def render_all(parts, knob, leaves):
    col = {n: (NEON if n == "hood" or n.startswith("knob") else GRAPHITE) for n in parts}
    board_items = [(s, c) for s, c, _, _ in leaves]
    whole = [(parts[n].val(), col[n]) for n in parts] + board_items
    render(whole, os.path.join(OUT, "render_case.png"),
           ((-90, -200, 170), (32, -47, 4), (0, 0, 1)), zoom=1.15)
    render([(parts[n].val(), col[n]) for n in parts], os.path.join(OUT, "render_back.png"),
           ((140, -170, -190), (32, -47, -3), (0, 0, 1)), zoom=1.15)
    lift = {"tray": 0, "deck": 34, "hood": 52, "knob_gain": 70, "knob_volume": 70}
    exploded = [(parts[n].val().moved(cq.Location(cq.Vector(0, 0, lift[n]))), col[n]) for n in parts]
    exploded += [(s.moved(cq.Location(cq.Vector(0, 0, 14))), c) for s, c in board_items]
    render(exploded, os.path.join(OUT, "render_exploded.png"),
           ((-110, -230, 150), (32, -47, 30), (0, 0, 1)), size=(1400, 1600), zoom=1.05)
    plate = []
    xs = {"tray": 0, "deck": 80, "hood": 160, "knob_gain": 150, "knob_volume": 172}
    ys = {"tray": 0, "deck": 0, "hood": -10, "knob_gain": -60, "knob_volume": -60}
    for n in parts:
        pp = print_pose("knob" if n.startswith("knob") else n, knob if n.startswith("knob") else parts[n])
        plate.append((pp.val().moved(cq.Location(cq.Vector(xs[n], ys[n], 0))), col[n]))
    render(plate, os.path.join(OUT, "render_print.png"), ((40, -260, 220), (85, -20, 0), (0, 0, 1)),
           size=(1600, 1000), zoom=1.2)
    print("renders written")


if __name__ == "__main__":
    main()
