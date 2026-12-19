"""Everything to order and to look at, from the routed board and the schematic:

  fab/       gerbers + drill (also zipped) and the top-side positions
  jlcpcb/    gerbers zip in JLC's settings, BOM and CPL in JLC's formats (bom.py)
  parts/     LCSC order list with the day's stock and price, and the parts bought elsewhere (bom.py)
  docs/      schematic PDF, top assembly PDF, 3D renders of both sides
  paraportaguitar_board.step

  make_outputs.py [--offline]     (--offline: no LCSC lookups)
Run it with KiCad's Python after freeroute.py and check_pcb.py --final."""
import os, shutil, subprocess, sys, zipfile
import bom
from paths import HW, PCB, SCH, PROJECT, KICAD_CLI

FAB = os.path.join(HW, "fab")
JLC = os.path.join(HW, "jlcpcb")
DOC = os.path.join(HW, "docs")
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"


def run(*a):
    r = subprocess.run([KICAD_CLI] + list(a), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("kicad-cli %s failed:\n%s%s" % (" ".join(a[:3]), r.stdout, r.stderr))
    return r.stdout


def fresh(d):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)


def zip_dir(src, path):
    files = sorted(os.listdir(src))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(src, f), f)
    return files


def check_gerber_set(files):
    """4 copper, 2 mask, 2 silk, 2 paste, the outline, and plated + non-plated drill files."""
    want = ["F_Cu", "In1_Cu", "In2_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Silkscreen", "B_Silkscreen",
            "F_Paste", "B_Paste", "Edge_Cuts"]
    gbr = [f for f in files if not f.endswith((".drl", ".gbrjob", ".pdf"))]     # .gbr or Protel extensions
    for w in want:
        assert any(f.startswith("%s-%s." % (PROJECT, w)) for f in gbr), "missing gerber layer " + w
    drl = [f for f in files if f.endswith(".drl")]
    assert any("-PTH" in f for f in drl) and any("NPTH" in f for f in drl), "missing drill files: %s" % drl
    return len(gbr), len(drl)


def main():
    offline = "--offline" in sys.argv
    # ---------------------------------------------------------------- fab: gerbers, drill, positions
    fresh(FAB)
    g = os.path.join(FAB, "gerbers")
    os.makedirs(g)
    run("pcb", "export", "gerbers", "-l", LAYERS, "--subtract-soldermask", "-o", g + "/", PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map",
        "--map-format", "pdf", "-o", g + "/", PCB)
    files = zip_dir(g, os.path.join(FAB, PROJECT + "_gerbers.zip"))
    run("pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm",
        "--use-drill-file-origin", "-o", os.path.join(FAB, PROJECT + "_positions_top.csv"), PCB)

    # ---------------------------------------------------------------- JLC: their gerber settings
    os.makedirs(JLC, exist_ok=True)
    tmp = os.path.join(JLC, "_gerbers")
    fresh(tmp)
    run("pcb", "export", "gerbers", "-l", LAYERS, "--subtract-soldermask", "--no-x2", "--no-netlist",
        "--use-drill-file-origin", "-o", tmp + "/", PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot", "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate", "--excellon-separate-th",
        "-o", tmp + "/", PCB)
    for f in os.listdir(tmp):
        if f.endswith(".gbrjob"):
            os.remove(os.path.join(tmp, f))
    jfiles = zip_dir(tmp, os.path.join(JLC, PROJECT + "_gerbers_jlcpcb.zip"))
    shutil.rmtree(tmp)
    n_gbr, n_drl = check_gerber_set(jfiles)

    # ---------------------------------------------------------------- docs
    fresh(DOC)
    run("sch", "export", "pdf", "-o", os.path.join(DOC, PROJECT + "_schematic.pdf"), SCH)
    run("pcb", "export", "pdf", "-l", "F.Cu,F.SilkS,F.Fab,Edge.Cuts", "--include-border-title", "--mode-single",
        "-o", os.path.join(DOC, PROJECT + "_assembly_top.pdf"), PCB)
    for side in ("top", "bottom"):
        run("pcb", "render", "--side", side, "--width", "1600", "--height", "2200", "--quality", "high",
            "--use-board-stackup-colors", "--background", "opaque", "--zoom", "0.95",
            "-o", os.path.join(DOC, "render_%s.png" % side), PCB)
    run("pcb", "render", "--side", "top", "--width", "2000", "--height", "1500", "--quality", "high",
        "--use-board-stackup-colors", "--background", "opaque", "--rotate", "-40,0,30", "--perspective",
        "--zoom", "0.85",
        "-o", os.path.join(DOC, "render_3d.png"), PCB)
    run("pcb", "export", "step", "--subst-models", "--include-soldermask", "--include-silkscreen", "--force",
        "-o", os.path.join(HW, PROJECT + "_board.step"), PCB)          # mask and silk faces: black board, white print

    # ---------------------------------------------------------------- BOMs and order lists
    sys.argv = [sys.argv[0]] + (["--offline"] if offline else [])
    print("gerbers: %d layers + %d drill files" % (n_gbr, n_drl))
    bom.main()
    print("outputs done")


if __name__ == "__main__":
    main()
