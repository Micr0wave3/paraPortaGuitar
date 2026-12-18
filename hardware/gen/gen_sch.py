"""Writes the schematic (one A1 sheet), the KiCad project file and the library tables."""
import json, os
from schlib import Sheet
import libgen
from design import BY_REF, PROJECT, TITLE, REV, DATE
from paths import HW, SCH, PRO

sh = Sheet(PROJECT, libgen.CUSTOM, power_nets=("GND",), uuid_salt="ppg-")


def snap(v):
    return round(round(v / 2.54) * 2.54, 2)


def place(ref, x, y, r=0, **kw):
    return sh.place(BY_REF[ref], snap(x), snap(y), r, **kw)


def ic(ref, x, y, top, bottom, r=0):
    """IC with its reference above and value below the body."""
    place(ref, x, y, r, ref_at=(snap(x) - 7.62, snap(y) - top, "left"), val_at=(snap(x) - 7.62, snap(y) + bottom, "left"))


def grid(refs, x0, y0, dx=12.7, dy=40.64, cols=8, r=0):
    for i, ref in enumerate(refs):
        place(ref, x0 + (i % cols) * dx, y0 + (i // cols) * dy, r)


def H(t, x, y):
    sh.text(t, x, y, size=3.0)


# ------------------------------------------------------------------ USB
H("USB-C TO PHONE / IPAD  (USB 2.0 HS)", 20, 25)
place("J1", 45.72, 76.2, ref_at=(38.1, 48.26, "left"), val_at=(38.1, 50.8, "left"))
ic("U1", 116.84, 66.04, 10.16, 12.7)
place("FB1", 93.98, 48.26, r=90, stub=5.08, ref_at=(93.98, 44.45, ""), val_at=(93.98, 52.07, ""))
grid(["R1", "R2", "C1"], 93.98, 101.6)
place("D1", 132.08, 101.6, r=270)

# ------------------------------------------------------------------ power
H("POWER  (XMOS CORE SUPPLIES AS ON THE MICRODAC)", 160, 25)
ic("U2", 177.8, 60.96, 7.62, 7.62)
grid(["L1", "R3", "R4", "C2", "C3"], 200.66, 55.88)
ic("U3", 177.8, 109.22, 7.62, 7.62)
grid(["L2", "R5", "R6", "C4", "C5"], 200.66, 104.14)
ic("U4", 276.86, 60.96, 7.62, 7.62)
grid(["C6", "C7"], 297.18, 55.88)

H("LOW-NOISE SUPPLIES  (TPS7A20)", 330, 25)
ic("U5", 350.52, 60.96, 7.62, 7.62)
grid(["C8", "C9"], 373.38, 55.88)
ic("U6", 350.52, 109.22, 7.62, 7.62)
grid(["C10", "C11"], 373.38, 104.14)
grid(["R7", "C12"], 411.48, 55.88)

# ------------------------------------------------------------------ guitar input
H("GUITAR INPUT  (1 MOHM, BUFFERED, DIFFERENTIAL TO THE ADC)", 450, 25)
place("J5", 469.9, 63.5, ref_at=(462.28, 50.8, "left"), val_at=(462.28, 53.34, "left"))
grid(["R25", "C44", "C45", "R26", "R27", "R28", "C46", "C47"], 513.08, 55.88)
place("D2", 513.08 + 8 * 12.7, 55.88, r=270)
ic("U8", 538.48, 129.54, 15.24, 15.24)
grid(["R29", "R30", "C48", "C49", "C50"], 576.58, 114.3)

# ------------------------------------------------------------------ XMOS
H("XMOS XU316 USB AUDIO ENGINE  (QF60A, 1.8 V I/O)", 20, 150)
ic("U9", 96.52, 254.0, 48.26, 48.26)
grid(["FB2", "C15"] + ["C%d" % i for i in range(16, 33)] + ["C34"], 175.26, 172.72, cols=7)
grid(["Y1", "R8", "R9", "C13", "C14", "R10", "C33"], 175.26, 304.8)
ic("U10", 271.78, 355.6, 15.24, 15.24)
grid(["R11"], 304.8, 350.52)
place("J3", 289.56, 200.66, ref_at=(284.48, 185.42, "left"), val_at=(284.48, 218.44, "left"))
grid(["R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19"], 266.7, 241.3, cols=4)

# ------------------------------------------------------------------ clocks
H("AUDIO MASTER CLOCKS", 340, 150)
ic("X1", 360.68, 185.42, 10.16, 10.16)
ic("X2", 360.68, 228.6, 10.16, 10.16)
grid(["R20", "R21", "R22", "R23", "R24", "C35", "C36"], 345.44, 264.16)

# ------------------------------------------------------------------ codec + headphones
H("TAC5212 CODEC + HEADPHONE OUTPUT", 450, 150)
ic("U7", 500.38, 233.68, 33.02, 35.56)
grid(["C37", "C38", "C39", "C40", "C41", "C42", "C43"], 452.12, 297.18)
place("J2", 579.12, 205.74, ref_at=(571.5, 190.5, "left"), val_at=(571.5, 193.04, "left"))
place("NT1", 563.88, 241.3, r=90, ref_at=(563.88, 237.49, ""), val_at=(563.88, 245.11, ""))
for i, ref in enumerate(["D3", "D4", "D5"]):
    place(ref, 581.66 + i * 20.32, 266.7, r=270)

# ------------------------------------------------------------------ knobs
H("KNOBS  (EC11E ENCODERS)", 20, 410)
place("SW1", 40.64, 444.5, ref_at=(33.02, 431.8, "left"), val_at=(33.02, 457.2, "left"))
place("SW2", 40.64, 497.84, ref_at=(33.02, 485.14, "left"), val_at=(33.02, 510.54, "left"))
grid(["R31", "R32", "R33", "R34", "R35", "R36"], 81.28, 439.42, cols=6)
grid(["C51", "C52", "C53", "C54", "C55", "C56"], 81.28, 492.76, cols=6)

# ------------------------------------------------------------------ LEDs
H("LEDS  (TCA6408A, I2C 0x20)", 180, 410)
ic("U11", 208.28, 459.74, 20.32, 20.32)
for i in range(8):
    x = snap(248.92 + i * 20.32)
    place("D%d" % (6 + i), x, 439.42, r=90, ref_at=(x - 2.54, 438.15, "left"), val_at=(x - 2.54, 440.69, "left"))
grid(["R%d" % (38 + i) for i in range(8)], 248.92, 480.06, dx=20.32, cols=8)
grid(["R37", "C57", "C58"], 208.28, 500.38)

# ------------------------------------------------------------------ mechanical
for i in range(4):
    place("H%d" % (i + 1), 248.92 + i * 15.24, 520.7, ref_at=(248.92 + i * 15.24 - 2.54, 515.62, "left"),
          val_at=(248.92 + i * 15.24 - 2.54, 528.32, "left"))

# ------------------------------------------------------------------ power flags + notes
# flags only on rails that no power-output pin drives (the LDO outputs and the codec's DREG already do)
for i, net in enumerate(["GND", "VBUS", "+5V", "+1V8_D", "+0V9", "PLL_AVDD", "+5V_OP"]):
    sh.flag(net, snap(480 + i * 12.7), snap(424.18))
notes = [
    "NOTES",
    "1. Bus powered from the phone or iPad (USB-C sink, Rd on CC1/CC2). About 0.6 W.",
    "2. XU316 runs XMOS USB Audio 2.0 (lib_xua): asynchronous, 1 in / 2 out, 44.1-96 kHz. Class compliant (GarageBand).",
    "3. Guitar: 1 MOhm input (R26), unity buffer U8A + inverter U8B -> differential into IN1P/IN1M.",
    "   Diff gain 2: 1.41 V peak at the jack = ADC full scale (2 Vrms differential). Gain is the codec's digital volume.",
    "4. J5 tip switch (TN) grounds the input while nothing is plugged in.",
    "5. Headphones are pseudo-differential: sleeve at the codec's common-mode voltage (OUT1M), not ground.",
    "   OUT2M senses the common at the jack (NT1). Do not join the sleeve to ground (e.g. a grounded splitter).",
    "6. X1 / X2 outputs are tri-state and wired together through R20 / R21. The firmware switches",
    "   the running oscillator off before switching the other on. R23 / R24 keep both off at reset.",
    "7. Power-up order 5 V -> 1.8 V -> 0.9 V core (U3 enabled by +1V8_D), as on the microDAC.",
    "8. I2C (1.8 V, 4.7k pull-ups): TAC5212 0x50, TCA6408A 0x20.",
    "9. Knobs: Alps EC11E, read on XMOS port 8D (bits 0, 3-7). 10k pull-ups + 10 nF debounce.",
    "10. J3 follows the XMOS XTAG 4 xSYS2 pinout (programming and xSCOPE).",
    "11. U9 (XU316-1024-QF60A) is sourced separately (DigiKey); everything else is LCSC / JLCPCB.",
]
for i, t in enumerate(notes):
    sh.text(t, 450, 452 + i * 3.6, size=1.6 if i else 2.4)

touch = sh.check()
for b in touch[:40]:
    print("TOUCH", b)
sh.write(SCH, TITLE, REV, DATE, paper="A1",
         comments=["XMOS XU316 + TI TAC5212, bus powered, guitar in, 3.5 mm headphones out",
                   "Board: 64 x 95 mm, microDAC size, 4 layers, 12 x 38 mm notch"])


# ------------------------------------------------------------------ project file + library tables
def nets_of(prefixes):
    from design import netmap
    return [n for n in sorted(netmap()) if any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in prefixes)]


CLASSES = {
    "Power": ["VBUS", "+5V", "+5V_OP", "+1V8_D", "+3V3_USB", "+3V3_A", "+1V8_CLK", "SW_1V8", "PLL_AVDD", "CODEC_DREG"],
    "Core": ["+0V9", "SW_0V9"],
    "Audio": ["GTR_*", "BUF_OUT", "INV_*", "ADC_*", "VBIAS", "HP_*", "CODEC_VREF"],
    "USB": ["USB_DP", "USB_DM", "CC1", "CC2"],
    "Clock": ["MCLK_X", "OSC_48", "OSC_44"],
}
pro = json.load(open(os.path.join(os.path.dirname(__file__), "template.kicad_pro"), encoding="utf-8"))
pro["net_settings"]["netclass_patterns"] = [{"netclass": c, "pattern": "/" + n}
                                            for c, pats in CLASSES.items() for n in nets_of(pats)]
pro["net_settings"]["netclass_patterns"].append({"netclass": "GND", "pattern": "GND"})
pro["sheets"] = [[sh.root, ""]]
pro["schematic"]["top_level_sheets"][0]["uuid"] = sh.root
json.dump(pro, open(PRO, "w", encoding="utf-8", newline="\n"), indent=2)
for kind, ext, uri in (("sym", "kicad_sym", PROJECT + ".kicad_sym"), ("fp", "pretty", PROJECT + ".pretty")):
    open(os.path.join(HW, kind + "-lib-table"), "w", encoding="utf-8", newline="\n").write(
        '(%s_lib_table\n  (version 7)\n  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s")(options "")(descr "Project library"))\n)\n'
        % (kind, PROJECT, uri))
print("schematic items:", len(sh.items), "touching:", len(touch))
