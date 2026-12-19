"""Board placement. Local coordinates in mm: x right, y down, (0, 0) at the board's top-left corner
(the board sits at (OX, OY) on the KiCad page). The top edge faces the phone's camera; the left edge
carries the guitar jack; nothing sits on the right edge (the phone is tilted on it).

FIXED parts sit where they are told. ANCHORED parts are placed by gen_pcb's spiral search at the
first free spot nearest to (pad of anchor part + offset)."""

OX, OY = 100.0, 50.0
W, H, R_CORNER = 64.0, 95.0, 6.0
NOTCH_X, NOTCH_Y = 12.0, 57.0            # bottom-left notch for the headphone plug (as on the microDAC)
HOLES = {"H1": (4.55, 4.55), "H2": (59.55, 4.55), "H3": (14.65, 80.45), "H4": (59.55, 90.55)}
CAMERA_Y = 20.0                          # tall parts stay below this line
# MagSafe ring centre on the back: off the board centre so a 56 mm ring clears the headphone notch
# (and the case sits a little lower on the phone, further from the camera)
MAGSAFE_C = (36.0, 44.0)
TALL = ["J5", "SW1", "SW2"]
EDGE_PARTS = {"J1", "J2", "J5"}          # connectors whose bodies reach over the board edge

# ref: (x, y, rotation in degrees)
FIXED = {
    # guitar jack, mouth out of the left edge. Neutrik's drawing (ST-NMJ6HCD2): the front face is 4.0 mm
    # in front of the S pin and T is deepest inside, so the footprint's mouth is at +x: turned 180 deg,
    # S at x 3.91 puts the front face at -0.09 and the 3 mm threaded ferrule out of the edge.
    "J5": (16.61, 40.23, 180),
    "J2": (6.05, 49.9, 180),             # headphone jack: mouth down into the notch (microDAC position)
    "J1": (32.0, 91.4, 0),               # USB-C centred on the bottom edge
    "SW1": (43.5, 28.5, 0),              # GAIN knob, shaft at (51, 31)
    "SW2": (43.5, 51.5, 0),              # VOLUME knob, shaft at (51, 54)
    "U9": (30.0, 73.0, 0),               # XU316
    "U10": (17.8, 61.2, 0),              # QSPI flash, next to the XU316's QSPI corner
    "X1": (20.6, 69.6, 0),
    "X2": (20.6, 74.8, 0),
    "Y1": (24.4, 82.2, 0),
    "J3": (49.0, 89.0, 90),              # XTAG header, bottom right (as on the microDAC)
    "U7": (24.05, 13.05, 180),           # codec: inputs face the op-amp, outputs face down to J2
    "U8": (11.0, 12.6, 0),               # input op-amp
    "U11": (50.0, 10.6, 0),              # LED expander
    "U2": (48.0, 66.0, 0),               # 1.8 V buck
    "L1": (52.8, 66.0, 90),
    "U3": (48.0, 73.2, 0),               # 0.9 V buck
    "L2": (52.8, 73.2, 90),
    "H1": HOLES["H1"] + (0,), "H2": HOLES["H2"] + (0,), "H3": HOLES["H3"] + (0,), "H4": HOLES["H4"] + (0,),
}
# meter row above GAIN (shaft x = 51), USB and MON to its left; resistors above each LED
for i in range(6):
    FIXED["D%d" % (6 + i)] = (43.5 + 3.0 * i, 20.6, 90)
    FIXED["R%d" % (38 + i)] = (43.5 + 3.0 * i, 16.6, 90)
FIXED["D13"], FIXED["R45"] = (35.5, 20.6, 90), (35.5, 16.6, 90)     # USB streaming
FIXED["D12"], FIXED["R44"] = (38.5, 20.6, 90), (38.5, 16.6, 90)     # direct monitoring

# (ref, rotation, anchor ref, anchor pad, dx, dy): placed in this order
ANCHORED = [
    # ---- XU316 supply decoupling: +0V9 caps at the corners (vias into the In2 core island)
    ("C16", 0, "U9", "1", -2.2, -2.4), ("C17", 90, "U9", "60", -2.4, -2.2),
    ("C18", 0, "U9", "45", 2.2, -2.4), ("C19", 90, "U9", "46", 2.4, -2.2),
    ("C20", 0, "U9", "15", -2.2, 2.4), ("C21", 90, "U9", "16", -2.4, 2.2),
    ("C22", 0, "U9", "31", 2.2, 2.4), ("C23", 90, "U9", "30", 2.4, 2.2),
    ("C24", 0, "U9", "64", 0.0, -9.0),
    # VDDIO, USB and PLL supplies next to their pins
    # the PLL filter first: FB2's PLL_AVDD pad right under pin 22, C15 under FB2 with PLL_AVDD on top
    ("FB2", 90, "U9", "22", 0.0, 2.6), ("C15", 270, "U9", "22", 0.0, 5.6),
    ("C25", 0, "U9", "8", -2.4, 0.0), ("C26", 0, "U9", "38", 2.4, 0.0), ("C27", 90, "U9", "52", 0.0, -2.4),
    ("C28", 90, "U9", "17", 0.0, 2.4), ("C29", 90, "U9", "26", 0.0, 2.4),
    ("C30", 0, "U9", "31", 2.4, 0.6), ("C31", 90, "U9", "30", 0.0, 4.2),
    ("R10", 90, "U9", "21", -0.8, 4.8), ("C33", 90, "U9", "21", -1.6, 2.6),
    ("C32", 0, "U9", "8", -4.0, 3.0),
    # crystal
    ("R8", 0, "Y1", "1", -2.2, 1.6), ("R9", 90, "Y1", "3", 2.4, -0.6),
    ("C13", 0, "Y1", "1", -2.2, 3.4), ("C14", 0, "Y1", "3", 2.2, 2.2),
    # flash
    ("C34", 0, "U10", "8", 0.6, -2.0), ("R11", 0, "U10", "1", -0.4, -2.0),
    # audio clocks
    ("R20", 0, "X1", "3", 2.2, 0.0), ("R21", 0, "X2", "3", 2.2, 0.0), ("R22", 90, "U9", "7", -2.4, 0.0),
    ("R23", 0, "X1", "1", -2.4, 0.4), ("R24", 0, "X2", "1", -2.4, 0.4),
    ("C35", 0, "X1", "4", -2.4, -0.6), ("C36", 0, "X2", "4", -2.4, -0.6),
    ("U5", 90, "X1", "4", -4.4, 2.6), ("C8", 90, "U5", "1", -1.6, 0.0), ("C9", 90, "U5", "5", 1.6, 0.0),
    # I2S, xSCOPE, I2C
    ("R16", 0, "U9", "9", -2.4, 0.0), ("R17", 0, "U9", "10", -2.4, 0.8), ("R18", 0, "U9", "13", -1.0, -10.0),
    ("R12", 0, "U9", "36", 2.4, 0.4), ("R13", 0, "U9", "37", 2.4, -0.4),
    ("R14", 90, "U9", "44", 2.8, -3.0), ("R15", 90, "U9", "45", 3.6, -3.0),
    # USB
    ("U1", 0, "J1", "A6", 0.0, -5.6), ("R1", 90, "J1", "A5", -1.0, -3.0), ("R2", 90, "J1", "B5", 1.0, -3.0),
    ("FB1", 0, "J1", "A9", 4.6, -2.4), ("D1", 90, "J1", "A9", 6.4, -1.0), ("C1", 90, "FB1", "2", 2.0, 0.0),
    # power
    ("C2", 90, "U2", "4", 1.8, 0.0), ("R3", 90, "U2", "5", 1.6, -2.2), ("R4", 90, "U2", "5", 3.2, -2.2),
    ("C3", 0, "L1", "2", 0.0, -2.0),
    ("C4", 90, "U3", "4", 1.8, 0.0), ("R5", 90, "U3", "5", 1.6, 2.6), ("R6", 90, "U3", "5", 3.2, 2.6),
    ("C5", 0, "L2", "2", 0.0, 2.0),
    ("U4", 0, "U9", "30", 6.0, 3.4), ("C6", 90, "U4", "1", -1.8, 0.0), ("C7", 90, "U4", "5", 1.8, 0.0),
    # codec
    ("C37", 0, "U7", "23", 0.0, 2.2), ("C38", 0, "U7", "23", 0.0, 3.8),
    ("C39", 90, "U7", "24", -1.6, 2.4), ("C40", 90, "U7", "1", 2.4, -1.0), ("C41", 90, "U7", "1", 4.0, -1.0),
    ("C42", 90, "U7", "6", 2.4, 1.0), ("C43", 90, "U7", "6", 4.0, 1.0),
    ("U6", 0, "U7", "23", 2.2, 6.0), ("C10", 90, "U6", "1", -1.8, 0.0), ("C11", 90, "U6", "5", 1.8, 0.0),
    ("R19", 0, "U7", "4", 2.6, 0.0),
    # guitar input
    # above the jack's front pin row (SN, unconnected), next to the op-amp; the tip (T, rear) runs under the jack
    ("R25", 90, "J5", "SN", 0.0, -4.4), ("D2", 90, "J5", "SN", 0.0, -8.2), ("C44", 90, "J5", "SN", 2.2, -4.4),
    ("C45", 0, "U8", "3", -4.2, 2.4), ("R26", 90, "U8", "3", -1.2, 4.2),
    ("R27", 0, "U8", "6", 0.0, 2.6), ("R28", 0, "U8", "7", 2.8, 0.0), ("C46", 0, "U8", "7", 2.8, -1.6),
    ("C47", 0, "U8", "8", 0.0, -2.0), ("R7", 0, "U8", "8", 0.0, -3.6), ("C12", 0, "U8", "8", -3.6, -3.6),
    ("R29", 90, "U8", "5", -2.4, 3.6), ("R30", 90, "U8", "5", -0.8, 3.6), ("C48", 90, "U8", "5", 0.8, 3.6),
    ("C49", 0, "U7", "15", -2.6, 0.0), ("C50", 0, "U7", "16", -2.6, 0.0),
    # headphones
    ("NT1", 0, "J2", "S", 1.8, -1.6), ("D3", 0, "J2", "T", 4.6, 0.0), ("D4", 0, "J2", "R1", 3.6, 0.0),
    ("D5", 0, "J2", "S", 3.6, 1.6),
    # knobs: pull-ups and debounce next to the encoder pins
    ("R31", 0, "SW1", "A", -3.0, -0.8), ("C51", 0, "SW1", "A", -3.0, 0.8),
    ("R32", 0, "SW1", "B", -3.0, -0.8), ("C52", 0, "SW1", "B", -3.0, 0.8),
    ("R33", 90, "SW1", "S1", 0.0, 4.0), ("C53", 90, "SW1", "S1", -1.8, 4.0),
    ("R34", 0, "SW2", "A", -3.0, -0.8), ("C54", 0, "SW2", "A", -3.0, 0.8),
    ("R35", 0, "SW2", "B", -3.0, -0.8), ("C55", 0, "SW2", "B", -3.0, 0.8),
    ("R36", 90, "SW2", "S1", 0.0, 4.0), ("C56", 90, "SW2", "S1", -1.8, 4.0),
    # LED expander
    ("C57", 90, "U11", "1", -2.0, 0.0), ("R37", 90, "U11", "3", -2.0, 0.0), ("C58", 90, "U11", "16", 2.0, 0.0),
]
