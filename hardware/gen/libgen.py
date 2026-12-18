"""Writes the project symbol library (XU316, TAC5212) and the TAC5212 footprint.
The XU316 and SOIC-8 208 mil footprints and their 3D models come from the microDAC Zver Edition
(rev 3.2) unchanged and are kept in the .pretty / .3dshapes folders as files."""
import os
from schlib import build_symbol
from sexp import S, Sym, dump
from paths import PRJ_SYM, PRJ_PRETTY, PROJECT

PW, IN, OU, BI, PA, NC = "power_in", "input", "output", "bidirectional", "passive", "no_connect"

# ------------------------------------------------------------------ XU316-1024-QF60A (microDAC pin lists)
xu_left = [("4", "VDD", PW), ("12", "VDD", PW), ("19", "VDD", PW), ("27", "VDD", PW), ("34", "VDD", PW),
           ("42", "VDD", PW), ("49", "VDD", PW), ("57", "VDD", PW), ("61", "VDD_PAD", PW), ("62", "VDD_PAD", PW),
           ("63", "VDD_PAD", PW), ("64", "VDD_PAD", PW), None,
           ("8", "VDDIOL", PW), ("38", "VDDIOR", PW), ("52", "VDDIOT", PW), ("17", "VDDIOB18", PW),
           ("26", "VDDIOB18", PW), ("31", "USB_VDD18", PW), ("30", "USB_VDD33", PW), ("22", "PLL_AVDD", PW), None,
           ("16", "XIN", IN), ("15", "XOUT", OU), ("21", "RST_N", IN), ("24", "TCK", IN), ("23", "TMS", IN),
           ("18", "TDI", IN), ("20", "TDO", OU), ("25", "NC", NC), None,
           ("29", "USB_DP", BI), ("28", "USB_DM", BI)]
t0 = [("6", "X0D00"), ("3", "X0D01"), ("59", "X0D04"), ("1", "X0D05"), ("60", "X0D06"), ("2", "X0D07"),
      ("5", "X0D10"), ("7", "X0D11"), ("40", "X0D29"), ("54", "X0D30"), ("55", "X0D31"), ("56", "X0D32"),
      ("58", "X0D33"), ("41", "X0D35"), ("43", "X0D36"), ("44", "X0D37"), ("45", "X0D38"), ("47", "X0D39"),
      ("46", "X0D40"), ("50", "X0D41"), ("48", "X0D42"), ("51", "X0D43")]
t1 = [("9", "X1D00"), ("10", "X1D01"), ("11", "X1D09"), ("13", "X1D10"), ("14", "X1D11"), ("32", "X1D13"),
      ("33", "X1D16"), ("35", "X1D17"), ("36", "X1D18"), ("37", "X1D19"), ("39", "X1D22"), ("53", "X1D34")]
xu_right = [(n, nm, BI) for n, nm in t0] + [None] + [(n, nm, BI) for n, nm in t1]
XU = build_symbol("XU316-1024-QF60A", "U", "XU316-1024-QF60A", PROJECT + ":XMOS_QFN-60_7x7mm_P0.4mm_5EP",
                  xu_left, xu_right, bottom=[("65", "GND", PW)], width=30.48,
                  description="XMOS xcore.ai 16-core, USB 2.0 HS PHY, QFN-60 7x7 0.4 mm, 1.8 V I/O",
                  datasheet="https://www.xmos.com/documentation/XM-014034-PC/html/rst/XU316-1024-QF60A.html",
                  keywords="xmos xcore usb audio")

# ------------------------------------------------------------------ TAC5212 (TI SLASF23A, RGE0024R)
tac_left = [("23", "AVDD", PW), ("6", "IOVDD", PW), ("1", "DREG", "power_out"), ("24", "VREF", PA),
            ("14", "MICBIAS", PA), ("13", "ADDR", IN), None,
            ("15", "IN1P", IN), ("16", "IN1M", IN), ("17", "IN2P", IN), ("18", "IN2M", IN)]
tac_right = [("7", "SCL", IN), ("8", "SDA", BI), None,
             ("2", "BCLK", IN), ("3", "FSYNC", IN), ("5", "DIN", IN), ("4", "DOUT", OU), None,
             ("9", "GPIO1", BI), ("10", "GPIO2", BI), ("11", "GPO1", OU), ("12", "GPI1", IN), None,
             ("20", "OUT1P", OU), ("19", "OUT1M", OU), ("21", "OUT2P", OU), ("22", "OUT2M", PA)]
TAC = build_symbol("TAC5212", "U", "TAC5212", PROJECT + ":TI_RGE0024R_VQFN-24_4x4mm_P0.5mm",
                   tac_left, tac_right,
                   bottom=[("A1", "VSS", PW), ("A2", "VSS", PW), ("A3", "VSS", PW), ("A4", "VSS", PW),
                           ("25", "EP", PW)],
                   width=20.32,
                   description="TI stereo audio codec, 119 dB ADC, 120 dB DAC, headphone driver, I2C/SPI, VQFN-24 4x4",
                   datasheet="https://www.ti.com/lit/ds/symlink/tac5212.pdf",
                   keywords="codec adc dac headphone")


# ------------------------------------------------------------------ OPA2376 (one unit, so the generator can wire it)
OPA = build_symbol("OPA2376", "U", "OPA2376", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                   [("3", "+INA", IN), ("2", "-INA", IN), None, ("5", "+INB", IN), ("6", "-INB", IN)],
                   [("1", "OUTA", OU), None, None, ("7", "OUTB", OU)],
                   bottom=[("4", "V-", PW)], top=[("8", "V+", PW)], width=20.32,
                   description="TI dual CMOS rail-to-rail op-amp, 7.5 nV/rtHz, 5.5 MHz, SOIC-8",
                   datasheet="https://www.ti.com/lit/ds/symlink/opa2376.pdf", keywords="opamp low noise")
CUSTOM = {"XU316-1024-QF60A": XU, "TAC5212": TAC, "OPA2376": OPA}


def write_symbols():
    lib = S("kicad_symbol_lib", S("version", 20231120), S("generator", "paraportaguitar_libgen"),
            S("generator_version", "1.0"), *CUSTOM.values())
    open(PRJ_SYM, "w", encoding="utf-8", newline="\n").write(dump(lib) + "\n")


# ------------------------------------------------------------------ TAC5212 footprint (TI land pattern 4225246/A)
def tac_footprint():
    name = "TI_RGE0024R_VQFN-24_4x4mm_P0.5mm"
    items = [Sym("footprint"), name, S("version", 20240108), S("generator", "paraportaguitar_libgen"),
             S("layer", "F.Cu"),
             S("descr", "TI RGE0024R VQFN-24 4x4 mm, 0.5 mm pitch, 2.1 mm exposed pad, four corner VSS pins "
                        "A1-A4 (TAC5212, land pattern 4225246/A)"),
             S("tags", "VQFN TAC5212 RGE0024R"), S("attr", Sym("smd"))]

    def txt(kind, text, x, y, layer, hide=False):
        e = S("property", kind, text, S("at", x, y, 0), S("layer", layer),
              S("effects", S("font", S("size", 1, 1), S("thickness", 0.15))))
        if hide:
            e.insert(4, S("hide", Sym("yes")))
        return e

    items += [txt("Reference", "REF**", 0, -3.4, "F.SilkS"), txt("Value", name, 0, 3.4, "F.Fab")]

    def line(x1, y1, x2, y2, layer, w):
        return S("fp_line", S("start", x1, y1), S("end", x2, y2), S("stroke", S("width", w), S("type", Sym("solid"))),
                 S("layer", layer))

    c = 2.45
    for a, b in (((-c, -c), (c, -c)), ((c, -c), (c, c)), ((c, c), (-c, c)), ((-c, c), (-c, -c))):
        items.append(line(a[0], a[1], b[0], b[1], "F.CrtYd", 0.05))
    f = 2.0
    for a, b in (((-f + 0.6, -f), (f, -f)), ((f, -f), (f, f)), ((f, f), (-f, f)), ((-f, f), (-f, -f + 0.6)),
                 ((-f, -f + 0.6), (-f + 0.6, -f))):
        items.append(line(a[0], a[1], b[0], b[1], "F.Fab", 0.1))
    s = 2.11
    for a, b in (((-s, -1.6), (-s, -s)), ((-s, -s), (-1.6, -s)), ((s, -1.6), (s, -s)), ((s, -s), (1.6, -s)),
                 ((s, 1.6), (s, s)), ((s, s), (1.6, s)), ((-s, 1.6), (-s, s)), ((-s, s), (-1.6, s))):
        items.append(line(a[0], a[1], b[0], b[1], "F.SilkS", 0.12))
    items.append(S("fp_circle", S("center", -2.55, -1.25), S("end", -2.45, -1.25),
                   S("stroke", S("width", 0.2), S("type", Sym("solid"))), S("fill", Sym("yes")), S("layer", "F.SilkS")))

    def pad(num, x, y, w, h, shape="roundrect", extra=()):
        e = S("pad", num, Sym("smd"), Sym(shape), S("at", x, y), S("size", w, h),
              S("layers", "F.Cu", "F.Paste", "F.Mask"))
        if shape == "roundrect":
            e.append(S("roundrect_rratio", 0.2))
        e += list(extra)
        return e

    p = 0.5
    for i in range(6):
        off = -1.25 + i * p
        items.append(pad(str(1 + i), -1.9, off, 0.6, 0.24))        # left, top to bottom
        items.append(pad(str(7 + i), off, 1.9, 0.24, 0.6))         # bottom, left to right
        items.append(pad(str(13 + i), 1.9, -off, 0.6, 0.24))       # right, bottom to top
        items.append(pad(str(19 + i), -off, -1.9, 0.24, 0.6))      # top, right to left
    for num, x, y in (("A1", -1.725, -1.725), ("A2", -1.725, 1.725), ("A3", 1.725, 1.725), ("A4", 1.725, -1.725)):
        items.append(pad(num, x, y, 0.25, 0.25, "rect"))
    ep = S("pad", "25", Sym("smd"), Sym("rect"), S("at", 0, 0), S("size", 2.1, 2.1), S("layers", "F.Cu", "F.Mask"))
    items.append(ep)
    for x in (-0.5, 0.5):                                          # paste in four windows (about 60 %)
        for y in (-0.5, 0.5):
            items.append(S("pad", "", Sym("smd"), Sym("roundrect"), S("at", x, y), S("size", 0.8, 0.8),
                           S("layers", "F.Paste"), S("roundrect_rratio", 0.25)))
    for x in (-0.55, 0.55):                                        # thermal / ground vias in the pad
        for y in (-0.55, 0.55):
            items.append(S("pad", "25", Sym("thru_hole"), Sym("circle"), S("at", x, y), S("size", 0.5, 0.5),
                           S("drill", 0.25), S("layers", "*.Cu"), S("remove_unused_layers", Sym("no")),
                           S("zone_connect", 2)))
    items.append(S("model", "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/Texas_RGE0024C_VQFN-24-1EP_4x4mm_P0.5mm_EP2.1x2.1mm.step",
                   S("offset", S("xyz", 0, 0, 0)), S("scale", S("xyz", 1, 1, 1)), S("rotate", S("xyz", 0, 0, 0))))
    os.makedirs(PRJ_PRETTY, exist_ok=True)
    open(os.path.join(PRJ_PRETTY, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(dump(items) + "\n")


if __name__ == "__main__":
    write_symbols()
    tac_footprint()
    print("wrote", PRJ_SYM, "and", PRJ_PRETTY)
