"""Where things are: KiCad 10 install, its libraries, and this project's hardware folder."""
import os

KICAD = os.environ.get("KICAD_DIR", r"C:/Program Files/KiCad/10.0")
KICAD_CLI = os.path.join(KICAD, "bin", "kicad-cli.exe")
SHARE = os.path.join(KICAD, "share", "kicad")
SYMBOLS = os.path.join(SHARE, "symbols")
FOOTPRINTS = os.path.join(SHARE, "footprints")
MODELS = os.path.join(SHARE, "3dmodels")
GEN = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(GEN)
REPO = os.path.dirname(HW)
PROJECT = "paraportaguitar"
PRJ_SYM = os.path.join(HW, PROJECT + ".kicad_sym")
PRJ_PRETTY = os.path.join(HW, PROJECT + ".pretty")
SCH = os.path.join(HW, PROJECT + ".kicad_sch")
PCB = os.path.join(HW, PROJECT + ".kicad_pcb")
PRO = os.path.join(HW, PROJECT + ".kicad_pro")
