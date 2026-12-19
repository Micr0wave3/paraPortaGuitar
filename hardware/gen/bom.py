"""Bills of materials from design.py: the plain BOM, JLCPCB's BOM and CPL, the LCSC order list
(stock and price read from LCSC on the day) and the list of parts bought elsewhere.

  bom.py            write all of them (needs the network for the LCSC order list)
  bom.py --offline  skip the LCSC lookups (stock/price columns left empty, no stock check)

Fails if any LCSC line has less than 5 x the quantity one board needs in stock."""
import csv, datetime, json, os, re, subprocess, sys, urllib.request
from collections import OrderedDict
import design
from paths import HW, PCB, PROJECT, KICAD_CLI

BOARDS = 2                       # JLC's assembly minimum; also what the LCSC order list buys for
STOCK_FACTOR = 5                 # a line with less than 5 x (qty per board) in stock fails the run
NOT_PLACED = {"H1", "H2", "H3", "H4", "NT1"}     # holes and the net tie are copper, not parts
USER_SOURCED = {
    "U9": dict(mpn="XU316-1024-QF60A-C24", man="XMOS", digikey="880-XU316-1024-QF60A-C24-ND",
               why="LCSC only has the QF60B (3.3 V I/O); this board runs the XU316's I/O at 1.8 V"),
}
# JLC's placement machines use their own zero rotation for some packages (community table,
# JLCKicadTools cpl_rotations_db.csv, as in the microDAC); JLC's placement preview is the final check
ROT_RULES = [
    (r"^USB_C_Receptacle_HRO_TYPE-C-31-M-12", 180),
    (r"^SOT-23", -90),
    (r"QFN-(24|60)", 270),
    (r"^TSSOP-", 270),
    (r"^SOIC-", 270),
]


def refkey(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return (m.group(1), int(m.group(2)))


def placed():
    return [p for p in design.PARTS if p["ref"] not in NOT_PLACED]


def split_mpn(s):
    """design.py keeps 'Maker MPN' in one field."""
    parts = s.split(" ", 1)
    return (parts[0], parts[1]) if len(parts) == 2 else ("", s)


def groups():
    g = OrderedDict()
    for p in placed():
        key = (p["value"], p["fp"].split(":")[1], p["lcsc"], p["mpn"])
        g.setdefault(key, []).append(p)
    rows = []
    for (val, fp, lcsc, mpn), ps in g.items():
        refs = sorted((p["ref"] for p in ps), key=refkey)
        descs = list(OrderedDict.fromkeys(p["desc"] for p in ps))
        rows.append(dict(value=val, fp=fp, lcsc=lcsc, mpn=mpn, refs=refs, desc="; ".join(descs)))
    rows.sort(key=lambda r: refkey(r["refs"][0]))
    return rows


def lcsc_detail(code):
    req = urllib.request.Request("https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=" + code,
                                 headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))["result"]


def write_plain(rows):
    path = os.path.join(HW, PROJECT + "_BOM.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["References", "Qty", "Value", "Footprint", "Manufacturer part", "LCSC", "Notes"])
        for r in rows:
            w.writerow([", ".join(r["refs"]), len(r["refs"]), r["value"], r["fp"], r["mpn"] or
                        " ".join(split_mpn(USER_SOURCED[r["refs"][0]]["man"] + " " + USER_SOURCED[r["refs"][0]]["mpn"])),
                        r["lcsc"], r["desc"]])
        w.writerow([])
        w.writerow(["H1, H2, H3, H4", 4, "M2", "MountingHole_2.2mm_M2", "-", "-", "Mounting holes (no part)"])
    return path


def write_jlc(rows):
    out = os.path.join(HW, "jlcpcb")
    os.makedirs(out, exist_ok=True)
    bom = os.path.join(out, PROJECT + "_BOM_jlcpcb.csv")
    with open(bom, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part", "Quantity", "Notes"])
        for r in rows:
            note = ""
            mpn = r["mpn"]
            if r["refs"][0] in USER_SOURCED:
                u = USER_SOURCED[r["refs"][0]]
                mpn = u["man"] + " " + u["mpn"]
                note = "Not at LCSC: Global Sourcing, or DigiKey %s and consign / hand-solder" % u["digikey"]
            w.writerow([r["value"], ",".join(r["refs"]), r["fp"], r["lcsc"], mpn, len(r["refs"]), note])
    pos = os.path.join(out, "_pos.csv")
    r = subprocess.run([KICAD_CLI, "pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm",
                        "--use-drill-file-origin", "-o", pos, PCB], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    cpl_rows, corrected = [], 0
    with open(pos, encoding="utf-8") as f:
        for p in csv.DictReader(f):
            ref = p["Ref"]
            if ref in NOT_PLACED:
                continue
            rot = float(p["Rot"])
            for pat, add in ROT_RULES:
                if re.search(pat, p["Package"]):
                    rot += add
                    corrected += 1
                    break
            cpl_rows.append([ref, "%.4f" % float(p["PosX"]), "%.4f" % float(p["PosY"]),
                             "Top" if p["Side"] == "top" else "Bottom", "%g" % (rot % 360)])
    os.remove(pos)
    cpl_rows.sort(key=lambda c: refkey(c[0]))
    cpl = os.path.join(out, PROJECT + "_CPL_jlcpcb.csv")
    with open(cpl, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl_rows)
    bom_refs = sorted(sum((r["refs"] for r in rows), []), key=refkey)
    cpl_refs = sorted((c[0] for c in cpl_rows), key=refkey)
    assert bom_refs == cpl_refs, set(bom_refs) ^ set(cpl_refs)
    return bom, cpl, len(rows), len(cpl_rows), corrected


def write_orders(rows, offline):
    out = os.path.join(HW, "parts")
    os.makedirs(out, exist_ok=True)
    day = datetime.date.today().strftime("%d %b %Y")
    short, total = [], 0.0
    lcsc_path = os.path.join(out, PROJECT + "_order_LCSC.csv")
    with open(lcsc_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Quantity", "LCSC Part Number", "Manufacturer Part Number", "Manufacturer", "Designator",
                    "Description", "Qty per board", "LCSC stock", "Stock checked", "Unit price USD", "Line USD"])
        for r in rows:
            if not r["lcsc"]:
                continue
            per = len(r["refs"])
            man, mpn = split_mpn(r["mpn"])
            qty, stock, price, line = per * BOARDS, "", "", ""
            if not offline:
                d = lcsc_detail(r["lcsc"])
                mpn = d.get("productModel") or mpn          # LCSC's own names for its BOM tool
                man = d.get("brandNameEn") or man
                step = max(1, int(d.get("split") or 1))
                qty = max(qty, int(d.get("minBuyNumber") or 1))
                qty = -(-qty // step) * step
                stock = int(d.get("stockNumber") or 0)
                ladder = [x for x in (d.get("productPriceList") or []) if x["ladder"] <= qty] or (d.get("productPriceList") or [])[:1]
                unit = float(ladder[-1]["usdPrice"]) if ladder else 0.0
                price, line = "%.4f" % unit, "%.2f" % (unit * qty)
                total += unit * qty
                if stock < STOCK_FACTOR * per:
                    short.append("%s %s: stock %d, one board needs %d" % (r["lcsc"], mpn, stock, per))
            w.writerow([qty, r["lcsc"], mpn, man, ",".join(r["refs"]), r["desc"], per,
                        "{:,}".format(stock) if stock != "" else "", "" if offline else day, price, line])
    user_path = os.path.join(out, PROJECT + "_user_sourced.csv")
    with open(user_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Quantity", "Manufacturer Part Number", "Manufacturer", "Designator", "Description",
                    "DigiKey Part Number (reference)", "Why not LCSC"])
        for ref, u in USER_SOURCED.items():
            p = design.BY_REF[ref]
            w.writerow([BOARDS, u["mpn"], u["man"], ref, p["desc"], u["digikey"], u["why"]])
    return lcsc_path, user_path, short, total


def main():
    offline = "--offline" in sys.argv
    rows = groups()
    missing = [r["refs"] for r in rows if not r["lcsc"] and r["refs"][0] not in USER_SOURCED]
    assert not missing, "parts with no LCSC number and no other source: %s" % missing
    plain = write_plain(rows)
    bom, cpl, nb, nc, corr = write_jlc(rows)
    lcsc_path, user_path, short, total = write_orders(rows, offline)
    print("BOM %s: %d lines" % (os.path.basename(plain), len(rows)))
    print("JLC BOM %d lines, CPL %d placements (%d rotation-corrected)" % (nb, nc, corr))
    print("LCSC order: %s%s" % (os.path.basename(lcsc_path), "" if offline else ", about USD %.2f for %d boards" % (total, BOARDS)))
    if short:
        print("LOW STOCK:\n  " + "\n  ".join(short))
        sys.exit(1)


if __name__ == "__main__":
    main()
