"""Read pin numbers of KiCad symbols and pad names of footprints (KiCad libraries or this project's)."""
import os, functools
import sexp
from sexp import find, find1
from paths import SYMBOLS, FOOTPRINTS, PROJECT, PRJ_SYM, PRJ_PRETTY


@functools.lru_cache(None)
def _symlib(name):
    path = PRJ_SYM if name == PROJECT else os.path.join(SYMBOLS, name + ".kicad_sym")
    return sexp.parse(open(path, encoding="utf-8").read())


def symbol(lib_id):
    lib, name = lib_id.split(":")
    for s in find(_symlib(lib), "symbol"):
        if s[1] == name:
            return s
    raise KeyError(lib_id)


def _pins(sym, out):
    for x in sym:
        if isinstance(x, list) and x and x[0] == "pin":
            num = find1(x, "number")[1]
            nm = find1(x, "name")[1]
            out.setdefault(num, nm)
        elif isinstance(x, list):
            _pins(x, out)


def symbol_pins(lib_id):
    """{pin number: pin name}, following 'extends'."""
    s = symbol(lib_id)
    out = {}
    ext = find1(s, "extends")
    if ext:
        _pins(symbol(lib_id.split(":")[0] + ":" + ext[1]), out)
    _pins(s, out)
    return out


@functools.lru_cache(None)
def footprint(fp_id):
    lib, name = fp_id.split(":")
    d = PRJ_PRETTY if lib == PROJECT else os.path.join(FOOTPRINTS, lib + ".pretty")
    return sexp.parse(open(os.path.join(d, name + ".kicad_mod"), encoding="utf-8").read())


def footprint_pads(fp_id):
    return {p[1] for p in find(footprint(fp_id), "pad") if p[1] != ""}
