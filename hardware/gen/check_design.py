"""Checks the netlist in design.py against itself, the symbol and footprint libraries, and the
design rules that matter for the guitar input and the headphone output. Exit code 0 = OK."""
import sys
from collections import Counter
import design
import kilib
from design import GND

USER_SOURCED = {"U9"}           # XU316: DigiKey (LCSC only has the QF60B)
errors = []


def err(msg):
    errors.append(msg)


refs = Counter(p["ref"] for p in design.PARTS)
for r, n in refs.items():
    if n > 1:
        err("duplicate ref %s" % r)

nm = design.netmap()
for net, pins in nm.items():
    if len(pins) < 2:
        err("net %s has only one pin: %s" % (net, pins))

for p in design.PARTS:
    if p["lib"].startswith("Mechanical:") and not p["nets"]:
        continue
    try:
        spins = kilib.symbol_pins(p["lib"])
    except (KeyError, FileNotFoundError) as e:
        err("%s: symbol %s not found (%s)" % (p["ref"], p["lib"], e))
        continue
    try:
        pads = kilib.footprint_pads(p["fp"])
    except FileNotFoundError:
        err("%s: footprint %s not found" % (p["ref"], p["fp"]))
        continue
    for pin in p["nets"]:
        if pin not in spins:
            err("%s: pin %s not on symbol %s" % (p["ref"], pin, p["lib"]))
        if pin not in pads:
            err("%s: pin %s not on footprint %s" % (p["ref"], pin, p["fp"]))
    for pin in spins:
        if pin not in p["nets"]:
            err("%s: symbol pin %s (%s) not assigned (use None for no-connect)" % (p["ref"], pin, spins[pin]))
    if not p.get("lcsc") and p["ref"] not in USER_SOURCED and not p["lib"].startswith(("Mechanical:", "Device:NetTie")):
        err("%s: no LCSC part" % p["ref"])

by = design.BY_REF
# guitar input: the jack's tip switch grounds the input when nothing is plugged in
j5 = by["J5"]["nets"]
if j5.get("T") != "GTR_TIP" or j5.get("TN") != "GND":
    err("J5: tip must be GTR_TIP and its switch contact TN must be GND, got T=%s TN=%s" % (j5.get("T"), j5.get("TN")))
# headphone common sits at the codec's VCOM: no two-terminal part (other than an ESD clamp)
# may join it to GND, and no connector pin may put it on GND
for p in design.PARTS:
    ns = set(n for n in p["nets"].values() if n)
    if ns == {"HP_COM", GND} and p["lib"] != "Device:D_TVS":
        err("%s ties HP_COM to GND" % p["ref"])
j2 = set(by["J2"]["nets"].values())
if GND in j2:
    err("J2: the headphone jack must not touch GND (sleeve is the common)")
# the two oscillator enables are separate XU316 pins (break-before-make in firmware)
u9 = by["U9"]["nets"]
en48 = [k for k, v in u9.items() if v == "OSC_EN_48"]
en44 = [k for k, v in u9.items() if v == "OSC_EN_44"]
if len(en48) != 1 or len(en44) != 1 or en48 == en44:
    err("oscillator enables must be one XU316 pin each: %s %s" % (en48, en44))

if errors:
    print("\n".join(errors))
    print("design FAILED: %d problems" % len(errors))
    sys.exit(1)
print("design OK: %d parts, %d nets" % (len(design.PARTS), len(nm)))
