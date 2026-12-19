"""3D models for the four parts KiCad 10 ships no model for, written to paraportaguitar.3dshapes/ as
coloured STEP files. gen_pcb.py points the footprints at them (OWN_MODELS).

Needs CadQuery (an ordinary Python 3.10-3.12 with `pip install cadquery`, not KiCad's Python):
    python gen_models.py

Each model is drawn in its KiCad footprint's frame: x right, y = -(footprint y), z up from the board's
top, so it sits on the footprint with offset 0 and rotation 0. Sizes come from the makers' drawings
where they give them, otherwise from the footprint's fab outline (noted per part):
  J5  Neutrik NMJ6HCD2       drawing ST-NMJ6HCD2: body 20.61 x 18.2 x 15.67, axis 8.14 above the board,
                             front face 4.0 mm in front of the S pin, 3 mm threaded ferrule, rear stub
  J2  HOOYA PJ-31060         drawing: body 12 long, 2 mm nozzle, bore 3.6; height from the fab outline
  SW  Alps EC11E18244A5      EC11 series drawing: 11.7 x 12 body, M7 bushing, 6 mm D-shaft 20 mm high
  J1  HRO TYPE-C-31-M-12     8.94 x 3.26 shell, 7.3 long, mouth at the board edge
"""
import os
import cadquery as cq

from paths import HW

OUT = os.path.join(HW, "paraportaguitar.3dshapes")

BLACK = cq.Color(0.08, 0.08, 0.09)
DARK = cq.Color(0.18, 0.18, 0.2)
CHROME = cq.Color(0.78, 0.79, 0.82)
STEEL = cq.Color(0.62, 0.63, 0.66)
GOLD = cq.Color(0.86, 0.69, 0.25)
TIN = cq.Color(0.75, 0.75, 0.73)


def box(x1, x2, y1, y2, z1, z2):
    """axis-aligned box in footprint coordinates (footprint y, flipped to model y here)"""
    return (cq.Workplane("XY").box(x2 - x1, y2 - y1, z2 - z1, centered=False)
            .translate((x1, -y2, z1)))


def cyl_x(x1, x2, y, z, d):
    """cylinder along x from x1 to x2, axis at footprint (y, z)"""
    return cq.Workplane("YZ").circle(d / 2).extrude(x2 - x1).translate((x1, -y, z))


def cyl_y(y1, y2, x, z, d):
    """cylinder along footprint y from y1 to y2 (y1 < y2), axis at (x, z)"""
    return cq.Workplane("XZ").circle(d / 2).extrude(y2 - y1).translate((x, -y1, z))


def cyl_z(z1, z2, x, y, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z2 - z1).translate((x, -y, z1))


def pin(x, y, d=1.0, below=3.5, above=0.5):
    return cyl_z(-below, above, x, y, d)


def save(assy, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".step")
    assy.export(path)
    print("wrote", os.path.relpath(path, HW))


# ---------------------------------------------------------------- J5: Neutrik NMJ6HCD2, mouth at +x
def nmj6hcd2():
    ax_y, ax_z = 8.115, 8.14                     # plug axis: between the pin rows, 8.14 above the board
    body = box(-3.91, 16.7, -0.985, 17.215, 0.0, 15.67)
    body = body.edges("|X and >Z").fillet(3.0)   # rounded top, as on the photo
    for x in (2.2, 8.5, 14.8):                   # the contact springs' slots across the top
        body = body.cut(box(x, x + 1.6, 1.5, 14.7, 13.2, 15.7))
    body = body.cut(cyl_x(-3.0, 16.8, ax_y, ax_z, 6.6))          # the plug's bore
    rear = cyl_x(-6.83, -3.91, ax_y, ax_z, 8.7)                   # rear stub (drawing: 23.53 - 20.61)
    boss = cyl_x(16.7, 17.7, ax_y, ax_z, 11.2)                    # Ø11.4 panel cut-out
    thread = cyl_x(17.7, 19.7, ax_y, ax_z, 9.5).cut(cyl_x(17.6, 19.8, ax_y, ax_z, 6.6))
    boss = boss.cut(cyl_x(16.6, 17.8, ax_y, ax_z, 6.6))
    pins = None
    for x in (0.0, 6.35, 12.7):
        for y in (0.0, 16.23):
            p = pin(x, y, 1.0, 4.0, 0.5)
            pins = p if pins is None else pins.union(p)
    a = cq.Assembly(name="NMJ6HCD2")
    a.add(body, name="housing", color=BLACK)
    a.add(rear, name="rear", color=BLACK)
    a.add(boss.union(thread), name="ferrule", color=CHROME)
    a.add(pins, name="pins", color=TIN)
    return a


# ---------------------------------------------------------------- J2: PJ-31060, mouth at -y (footprint)
def pj31060():
    h, ax_z = 4.6, 2.4
    body = box(-3.1, 3.1, -7.15, 4.85, 0.0, h).edges("|Y and >Z").fillet(0.6)
    nozzle = cyl_y(-9.15, -7.0, 0.0, ax_z, 4.8).intersect(box(-3, 3, -9.2, -6.9, 0.0, 6))
    both = body.union(nozzle).cut(cyl_y(-9.3, 3.5, 0.0, ax_z, 3.6))
    leads = None
    for x, y, w, l in ((-3.65, -1.65, 2.5, 1.5), (-3.65, 3.45, 2.5, 1.5), (3.0, -4.35, 3.4, 1.5),
                       (-3.65, -4.35, 2.5, 1.5), (3.65, 2.15, 2.5, 1.5), (3.2, 4.35, 3.4, 1.5)):
        sx = 1 if x > 0 else -1                 # lead from the body side out to the pad's outer end
        x1, x2 = sorted((sx * 3.1, x + sx * (w / 2 - 0.2)))
        l_ = box(x1, x2, y - 0.4, y + 0.4, 0.0, 0.15)
        leads = l_ if leads is None else leads.union(l_)
    peg = cyl_z(-1.0, 0.0, 0.0, 3.35, 1.4)
    a = cq.Assembly(name="PJ-31060")
    a.add(both.union(peg), name="housing", color=BLACK)
    a.add(leads, name="leads", color=GOLD)
    return a


# ---------------------------------------------------------------- SW1/SW2: Alps EC11E, shaft at (7.5, 2.5)
def ec11e():
    sx, sy = 7.5, 2.5
    base = box(1.5, 13.5, -3.3, 8.3, 0.0, 3.6)
    frame = box(1.3, 13.7, -3.5, 8.5, 3.6, 6.5)
    bushing = cyl_z(6.5, 13.5, sx, sy, 7.0)
    shaft = cyl_z(13.5, 20.0, sx, sy, 6.0)
    flat = box(sx + 1.5, sx + 3.5, sy - 3.5, sy + 3.5, 13.5, 20.5)    # D-flat: 4.5 across, top 6.5 mm
    shaft = shaft.cut(flat).edges(">Z").chamfer(0.4)
    pins = None
    for x, y in ((0.0, 0.0), (0.0, 2.5), (0.0, 5.0), (14.5, 0.0), (14.5, 5.0)):
        p = pin(x, y, 0.8, 3.5, 0.6)
        pins = p if pins is None else pins.union(p)
    for y in (-3.1, 8.1):                                              # frame's mounting tabs
        t = box(7.5 - 1.2, 7.5 + 1.2, y - 0.25, y + 0.25, -3.0, 3.6)
        pins = pins.union(t)
    for x1, x2 in ((0.0, 1.5), (13.5, 14.5)):                          # leads from the body to the pins
        pins = pins.union(box(x1, x2, -0.3, 5.3, 0.3, 0.6))
    a = cq.Assembly(name="EC11E")
    a.add(base, name="base", color=BLACK)
    a.add(frame, name="frame", color=STEEL)
    a.add(bushing, name="bushing", color=CHROME)
    a.add(shaft, name="shaft", color=CHROME)
    a.add(pins, name="pins", color=TIN)
    return a


# ---------------------------------------------------------------- J1: HRO TYPE-C-31-M-12, mouth at +y
def usb_c():
    w, h, y1, y2 = 8.94, 3.26, -3.65, 3.75

    def slot(width, height, ya, yb):
        """rounded-end prism across x/z, from footprint y ya to yb"""
        return (cq.Workplane("XZ", origin=(0, -ya, h / 2)).rect(width, height).extrude(yb - ya)
                .edges("|Y").fillet(height / 2 - 0.01))
    shell = slot(w, h, y1, y2).cut(slot(w - 0.6, h - 0.6, y1 + 1.2, y2 + 0.1))
    tongue = box(-3.3, 3.3, -2.4, 3.2, h / 2 - 0.35, h / 2 + 0.35)
    leads = None
    for x in (-3.25, -2.45, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.45, 3.25):
        l_ = box(x - 0.12, x + 0.12, -4.6, -3.4, 0.0, 0.15)
        leads = l_ if leads is None else leads.union(l_)
    for x in (-4.32, 4.32):
        for y, l in ((-3.13, 1.7), (1.05, 1.2)):
            leads = leads.union(box(x - 0.3, x + 0.3, y - l / 2, y + l / 2, -1.6, 1.0))
    a = cq.Assembly(name="TYPE-C-31-M-12")
    a.add(shell, name="shell", color=STEEL)
    a.add(tongue, name="tongue", color=BLACK)
    a.add(leads, name="leads", color=GOLD)
    return a


if __name__ == "__main__":
    save(nmj6hcd2(), "Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal")
    save(pj31060(), "Jack_3.5mm_PJ31060-I_Horizontal")
    save(ec11e(), "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm")
    save(usb_c(), "USB_C_Receptacle_HRO_TYPE-C-31-M-12")
