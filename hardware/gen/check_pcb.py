"""Checks the board: parts and nets match the design, placement rules, and kicad-cli DRC.
  check_pcb.py          placement stage: DRC may only report unconnected items
  check_pcb.py --final  routed board: DRC 0 errors, 0 unconnected, schematic parity clean"""
import json, os, subprocess, sys, tempfile
import pcbnew
import design
from paths import KICAD_CLI, PCB
from placement import OX, OY, TALL, CAMERA_Y, EDGE_PARTS

final = "--final" in sys.argv
errs = []
b = pcbnew.LoadBoard(PCB)
mm = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}

# ---------------------------------------------------------------- parts and nets
want = {p["ref"] for p in design.PARTS}
if set(fps) != want:
    errs.append("footprints differ from design: missing %s extra %s" % (sorted(want - set(fps)), sorted(set(fps) - want)))
for p in design.PARTS:
    f = fps.get(p["ref"])
    if not f:
        continue
    if f.GetFPIDAsString() != p["fp"]:
        errs.append("%s footprint %s, design says %s" % (p["ref"], f.GetFPIDAsString(), p["fp"]))
    for pad in f.Pads():
        num = pad.GetNumber()
        if num == "":
            continue
        net = p["nets"].get(num)
        if (net or "") != pad.GetNetname().lstrip("/") and not (net is None and pad.GetNetname().startswith("unconnected-")):
            errs.append("%s.%s on net '%s', design says '%s'" % (p["ref"], num, pad.GetNetname(), net))

# ---------------------------------------------------------------- placement rules
outline = b.GetBoardEdgesBoundingBox()
poly = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(poly, False)
for ref, f in fps.items():
    if ref in EDGE_PARTS or ref.startswith("H"):
        continue
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetLeft(), bb.GetBottom()),
                 (bb.GetRight(), bb.GetBottom())):
        if not poly.Contains(pcbnew.VECTOR2I(int(x), int(y))):
            errs.append("%s courtyard corner (%.2f, %.2f) outside the board" % (ref, mm(x) - OX, mm(y) - OY))
            break
# J5 (Neutrik drawing ST-NMJ6HCD2): the front face is 4.0 mm in front of the S pin, T is deepest inside
j5 = {p.GetNumber(): mm(p.GetPosition().x) - OX for p in fps["J5"].Pads()}
front = j5["S"] - 4.0
if not j5["S"] < j5["T"]:
    errs.append("J5 faces into the board: its S pin (mouth side) must be nearer the left edge than T")
elif abs(front) > 0.1:
    errs.append("J5 body front at x = %.2f, must be at the left edge (0)" % front)
if abs(mm(fps["J1"].GetPosition().x) - OX - 32.0) > 0.05:
    errs.append("J1 not centred at x = 32")
for ref in TALL:
    cy = fps[ref].GetCourtyard(pcbnew.F_CrtYd).BBox()
    if mm(cy.GetTop()) - OY < CAMERA_Y:
        errs.append("%s (tall) reaches y = %.2f, above the camera line y = %d" % (ref, mm(cy.GetTop()) - OY, CAMERA_Y))
for ref, f in fps.items():
    if f.IsFlipped():
        errs.append("%s is on the back; the back carries no parts" % ref)

# ---------------------------------------------------------------- DRC
tmp = tempfile.mkdtemp(prefix="ppg-")
rep = os.path.join(tmp, "drc.json")
args = [KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-error", "-o", rep, PCB]
if final:
    args.insert(3, "--schematic-parity")
r = subprocess.run(args, capture_output=True, text=True)
if not os.path.exists(rep):
    sys.exit("DRC failed to run: %s %s" % (r.stdout, r.stderr))
d = json.load(open(rep, encoding="utf-8"))
kinds = {}
for v in d.get("violations", []):
    kinds.setdefault(v["type"], []).append(v)
unconnected = len(d.get("unconnected_items", []))
parity = len(d.get("schematic_parity", []))
for k, vs in sorted(kinds.items()):
    errs.append("DRC %s x%d, e.g. %s" % (k, len(vs), "; ".join(i["description"] for i in vs[0].get("items", []))))
if final:
    if unconnected:
        errs.append("DRC unconnected items: %d" % unconnected)
    for v in d.get("schematic_parity", [])[:10]:
        errs.append("parity: %s %s" % (v["type"], v["description"]))
if errs:
    print("\n".join(errs[:80]))
    sys.exit("board FAILED: %d problems (unconnected %d, parity %d)" % (len(errs), unconnected, parity))
print("board OK: %d footprints, DRC 0 errors, %d unconnected, %d parity issues%s"
      % (len(fps), unconnected, parity, " (final)" if final else " (placement stage)"))
