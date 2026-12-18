"""Exports the schematic netlist with kicad-cli, compares it pin for pin with design.netmap(),
and runs ERC. Exit code 0 = schematic matches the design and ERC has no errors."""
import json, os, subprocess, sys, tempfile
import design, sexp
from sexp import find, find1
from paths import KICAD_CLI, SCH

tmp = tempfile.mkdtemp(prefix="ppg-")


def run(args):
    r = subprocess.run([KICAD_CLI] + args, capture_output=True, text=True)
    if r.returncode not in (0, 5):          # 5 = ERC found violations (reported below)
        print(r.stdout, r.stderr)
        sys.exit("kicad-cli failed: %s" % " ".join(args))


def sch_nets():
    out = os.path.join(tmp, "net.net")
    run(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, SCH])
    tree = sexp.parse(open(out, encoding="utf-8").read())
    nets = {}
    for n in find(find1(tree, "nets"), "net"):
        name = find1(n, "name")[1].lstrip("/")
        nodes = {(find1(x, "ref")[1], find1(x, "pin")[1]) for x in find(n, "node")}
        nodes = {rp for rp in nodes if not rp[0].startswith("#")}
        if name.startswith("unconnected-") or not nodes:
            continue
        nets[name] = nodes
    return nets


def main():
    want = {k: set(v) for k, v in design.netmap().items()}
    got = sch_nets()
    errs = []
    for net in sorted(set(want) | set(got)):
        a, b = want.get(net, set()), got.get(net, set())
        if a != b:
            errs.append("net %s: missing %s, extra %s" % (net, sorted(a - b), sorted(b - a)))
    rep = os.path.join(tmp, "erc.json")
    run(["sch", "erc", "--format", "json", "--severity-error", "--severity-warning", "-o", rep, SCH])
    erc = json.load(open(rep, encoding="utf-8"))
    n_err = n_warn = 0
    for sheet in erc.get("sheets", []):
        for v in sheet.get("violations", []):
            if v["severity"] == "error":
                n_err += 1
                errs.append("ERC error: %s: %s" % (v["type"], "; ".join(i["description"] for i in v.get("items", []))))
            else:
                n_warn += 1
                print("ERC warning: %s: %s" % (v["type"], v["description"]))
    if errs:
        print("\n".join(errs[:60]))
        sys.exit("schematic FAILED: %d problems" % len(errs))
    print("schematic OK: %d nets match the design, ERC 0 errors, %d warnings" % (len(got), n_warn))


if __name__ == "__main__":
    main()
