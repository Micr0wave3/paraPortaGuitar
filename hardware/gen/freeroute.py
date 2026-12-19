"""Route the board with Freerouting, through Specctra DSN/SES as KiCad's own Freerouting plugin does.

Needs Java 25+ and the Freerouting 2.6 jar (https://github.com/freerouting/freerouting/releases):
    set FREEROUTING_JAR=C:/tools/freerouting/freerouting-2.6.0.jar
    set JAVA=C:/tools/java25/bin/java.exe          (if java is not on PATH)
    python freeroute.py [--passes 40]
    python freeroute.py --import board.ses      (skip routing: import a session Freerouting saved)

Run it with KiCad's Python, after gen_pcb.py. The steps:
  1. clear the tracks; take out the GND pours on F.Cu, In2 and B.Cu: Freerouting reads every pour as a
     plane, and a board-sized plane on a signal layer leaves no room for anything else;
  2. mark In1 a power layer: it is the solid GND plane and carries no tracks;
  3. export DSN, route it headless, import the session;
  4. put the three pours back and fill every zone.
The +0V9 island on In2 stays in as a plane. Freerouting would route other nets across a plane on a
signal layer and cut it up, so a track keepout on In2 covers the island while it routes (vias may
still pass through), and a via keepout covers the net tie NT1, whose copper bridge Freerouting does
not see. Both go again after the import. The areas kept free of pour (gen_pcb.NO_FILL) are taken
out for the export, where they would read as full keepouts, and put back. GND pads reach the In1 plane through vias.
Freerouting is told the board's edge clearance and minimum width, and runs with analytics off.
"""
import os
import shutil
import subprocess
import sys
import time

import pcbnew

import gen_pcb
from paths import GEN, PCB, PRO
from gen_pcb import CORE_ISLAND

WORK = os.path.join(GEN, "_freerouting")
POURS = {"GND top": pcbnew.F_Cu, "GND In2": pcbnew.In2_Cu, "GND back": pcbnew.B_Cu}


EDGE_UM = 350             # board rule 0.3 mm, with a margin: Freerouting measures to its own outline
NECK_UM = 100             # narrowest track at a fine-pitch pin: the board's minimum width
KEEPOUT = "freerouting keepout"


def rule_area(b, pts, layers, tracks, vias):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowZoneFills(False)
    z.SetZoneName(KEEPOUT)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(gen_pcb.V(x, y))
    b.Add(z)


def keepouts(b):
    rule_area(b, CORE_ISLAND, [pcbnew.In2_Cu], tracks=True, vias=False)
    nt = b.FindFootprintByReference("NT1")
    bb = nt.GetCourtyard(pcbnew.F_CrtYd).BBox() if nt.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else nt.GetBoundingBox()
    g = 0.5                                  # its copper bridge reaches the courtyard: keep vias 0.5 mm off
    x1, y1 = pcbnew.ToMM(bb.GetLeft()) - gen_pcb.OX - g, pcbnew.ToMM(bb.GetTop()) - gen_pcb.OY - g
    x2, y2 = pcbnew.ToMM(bb.GetRight()) - gen_pcb.OX + g, pcbnew.ToMM(bb.GetBottom()) - gen_pcb.OY + g
    rule_area(b, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
              [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu], tracks=False, vias=True)


def java():
    j = os.environ.get("JAVA") or shutil.which("java")
    if not j:
        raise SystemExit("no java: install Java 25+ or set JAVA to its java.exe")
    return j


def route(dsn, ses, passes):
    jar = os.environ.get("FREEROUTING_JAR")
    if not jar or not os.path.exists(jar):
        raise SystemExit("set FREEROUTING_JAR to freerouting-2.6.0.jar")
    t0 = time.time()
    cmd = [java(), "-jar", jar, "-de", dsn, "-do", ses, "--router.autorouter.max_passes=%d" % passes,
           "--gui.enabled=false", "--usage_and_diagnostic_data.disable_analytics=true",
           "--router.copper_to_edge_clearance_um=%d" % EDGE_UM, "--router.neck_width_um=%d" % NECK_UM]
    print(" ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=os.path.dirname(dsn))
    if r.returncode != 0 or not os.path.exists(ses):
        raise SystemExit("Freerouting failed (exit %d)" % r.returncode)
    print("Freerouting done in %.0f s" % (time.time() - t0), flush=True)


def main():
    passes = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 40
    os.makedirs(WORK, exist_ok=True)
    dsn, ses = os.path.join(WORK, "board.dsn"), os.path.join(WORK, "board.ses")
    for f in (dsn, ses):
        if os.path.exists(f):
            os.remove(f)
    pro = open(PRO, "rb").read()

    b = pcbnew.LoadBoard(PCB)
    for t in list(b.GetTracks()):
        b.Delete(t)
    gnd = b.GetNetsByName()["GND"]
    for z in list(b.Zones()):
        if z.GetZoneName() in POURS:
            b.Delete(z)
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    no_pour = set(n for n, _, _ in gen_pcb.NO_FILL)  # the DSN would carry them as full keepouts
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() in no_pour:
            b.Delete(z)
    keepouts(b)
    if not pcbnew.ExportSpecctraDSN(b, dsn):
        raise SystemExit("DSN export failed")
    print("DSN written: %d nets" % (b.GetNetCount() - 1), flush=True)

    if "--import" in sys.argv:
        shutil.copyfile(sys.argv[sys.argv.index("--import") + 1], ses)
    else:
        route(dsn, ses, passes)

    if not pcbnew.ImportSpecctraSES(b, ses):
        raise SystemExit("SES import failed")
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == KEEPOUT:
            b.Delete(z)
    gen_pcb.no_fills(b)
    for name, layer in POURS.items():
        gen_pcb.zone(b, gnd, layer, [(-1, -1), (gen_pcb.W + 1, -1), (gen_pcb.W + 1, gen_pcb.H + 1),
                                     (-1, gen_pcb.H + 1)], 0, name)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    open(PRO, "wb").write(pro)           # keep the net classes exactly as gen_sch wrote them
    gen_pcb.look(PCB)
    n_tr = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_via = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
    print("board saved: %d track segments, %d vias" % (n_tr, n_via))


if __name__ == "__main__":
    main()
