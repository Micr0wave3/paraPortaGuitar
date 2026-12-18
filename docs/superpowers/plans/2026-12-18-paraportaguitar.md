# paraPortaGuitar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An order-ready KiCad 10 board and an XMOS firmware for a one-channel USB-C guitar interface, pushed to github.com/Micr0wave3/paraPortaGuitar.

**Architecture:** One Python netlist (`hardware/gen/design.py`) is the single source of truth. Generators turn it into the schematic, the board (placement, zones, silkscreen), a grid router routes it, and kicad-cli checks it (ERC, DRC with schematic parity) and writes the fab files. The firmware is a lib_xua 5.5.0 app; its pure-C logic is host-tested with `zig cc`.

**Tech Stack:** KiCad 10.0 (`kicad-cli`, bundled `python.exe` with `pcbnew`, numpy, PIL), Python 3, XMOS XTC 15.3 + lib_xua 5.5.0 (not available here), zig cc (host tests).

**Spec:** `docs/superpowers/specs/2026-12-18-paraportaguitar-design.md`

## Global Constraints

- Board 64 × 95 mm, 6 mm corner radius, 12 × 38 mm notch bottom-left, 1.6 mm, 4 layers (F.Cu / In1 GND / In2 GND + power islands / B.Cu).
- JLCPCB rules: 0.1 mm track and space minimum (signals 0.15 mm default), vias 0.25 mm drill / 0.5 mm pad, nothing passive below 0603.
- No part on the top edge zone (y < 8 mm) except LEDs/passives; guitar jack on the left edge, nothing on the right edge.
- Every part an LCSC part in stock on 18 Dec 2026, except the XU316 (DigiKey).
- XU316 I/O is 1.8 V; I²C at 1.8 V; TAC5212 I²C address 0x50 (ADDR to GND); TCA6408A address 0x20.
- Gain 0…+40 dB in 1 dB steps, default +12; volume −80…0 dB in 1 dB steps; meter thresholds −36, −24, −18, −12, −6, −1 dBFS; peak hold 1 s; knob display 1.5 s; settings saved 2 s after the last change.
- Rates 44.1 / 48 / 88.2 / 96 kHz; 1 USB input, 2 USB outputs.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; author `Micr0wave3 <63541774+Micr0wave3@users.noreply.github.com>`.

## Review Focus

- Fast or bouncy knob turns: the decoder must count only valid quadrature steps; gain never leaves 0…40.
- Sample-rate change mid-stream: the two oscillator enables are never both on (break-before-make).
- Settings flash: written only when a value changed and 2 s have passed; a corrupt or blank sector boots to defaults.
- Unplugged guitar: the jack's tip switch grounds the input (netlist check), and the meter reads silence.
- Headphone common at VCOM: no ESD or other part ties the jack's sleeve to GND (netlist check).

---

### Task 1: Netlist and its checks

**Files:**
- Create: `hardware/gen/design.py`, `hardware/gen/check_design.py`, `hardware/gen/paths.py`

**Interfaces:**
- Produces: `design.PARTS` (list of dicts: `ref, lib, value, fp, nets{pin: net|None}, mpn, lcsc, desc, block`), `design.netmap() -> {net: [(ref, pin)]}`, `design.PROJECT = "paraportaguitar"`; `paths.KICAD`, `paths.SYMBOLS`, `paths.FOOTPRINTS`, `paths.MODELS`, `paths.HW`.

- [ ] Step 1: `check_design.py` asserts: refs unique; every net has ≥ 2 pins; every pin name exists on the symbol and on the footprint; every part has `lcsc` or is in `USER_SOURCED = {"U9"}`; `GTR_TIP` reaches J5 pin `TN`'s partner (TN on GND); no part connects `HP_COM` to `GND`; `OSC_EN_48` and `OSC_EN_44` go to different XU316 pins.
- [ ] Step 2: Run `python check_design.py` → fails (no design).
- [ ] Step 3: Write `design.py` from the spec (blocks: usb, pwr, xmos, clk, codec, input, phones, ctrl, led, mech), reusing the microDAC's XMOS core values.
- [ ] Step 4: Run → `design OK: N parts, M nets`.
- [ ] Step 5: Commit.

### Task 2: Project symbols and footprints

**Files:**
- Create: `hardware/gen/libgen.py`, output `hardware/paraportaguitar.kicad_sym`, `hardware/paraportaguitar.pretty/*.kicad_mod`

**Interfaces:**
- Produces: symbols `paraportaguitar:XU316-1024-QF60A`, `paraportaguitar:TAC5212`; footprints `paraportaguitar:XMOS_QFN-60_7x7mm_P0.4mm_5EP` (copied from microDAC), `paraportaguitar:TI_RGE0024R_VQFN-24_4x4mm_P0.5mm` (24 pads 0.24 × 0.6 at ±1.9 mm, corner pads A1–A4 0.25 mm square at ±1.725, EP "25" 2.1 mm with 4 vias), `paraportaguitar:USB_C_HRO_TYPE-C-31-M-12` (library copy with shield pads named `S1`).

- [ ] Step 1: Extend `check_design.py` to load pin numbers from these files; run → fails.
- [ ] Step 2: Write `libgen.py`; run it.
- [ ] Step 3: `check_design.py` passes.
- [ ] Step 4: Commit.

### Task 3: Schematic

**Files:**
- Create: `hardware/gen/sexp.py`, `hardware/gen/schlib.py` (from microDAC, paths from `paths.py`), `hardware/gen/gen_sch.py`; output `hardware/paraportaguitar.kicad_sch`, `.kicad_pro`

**Interfaces:**
- Consumes: `design.PARTS`. Produces: symbol UUIDs `schlib.Sheet.U("sym-" + ref)` used by the board for parity.

- [ ] Step 1: Run `kicad-cli sch erc --severity-error --exit-code-violations` on the (missing) file → fails.
- [ ] Step 2: Write `gen_sch.py` (one block per area, labels on every pin, power symbols for GND and rails, no-connect flags on `None` pins).
- [ ] Step 3: ERC → 0 errors; `kicad-cli sch export netlist` compared with `design.netmap()` by `check_netlist.py` → identical.
- [ ] Step 4: Commit.

### Task 4: Board: outline, rules, placement, zones, silkscreen

**Files:**
- Create: `hardware/gen/gen_pcb.py`, `hardware/gen/placement.py`; output `hardware/paraportaguitar.kicad_pcb`

**Interfaces:**
- Consumes: `design.PARTS`, footprints, symbol UUIDs. Produces: a board where every pad carries its net, footprints carry their symbol paths, zones on In1 (GND), In2 (GND + islands +0V9 under the XU316, +5V), B.Cu (GND), F.Cu (GND fill last).

- [ ] Step 1: `check_pcb.py`: every footprint inside the outline, no courtyard overlaps (`kicad-cli pcb drc` courtyard items = 0), jack J5 mouth within 0.1 mm of x = 0, USB-C J1 at x = 32, no part with height > 5 mm above y = 20 mm except none; run → fails.
- [ ] Step 2: Write placement (zones from the spec) and generator.
- [ ] Step 3: `check_pcb.py` passes; DRC shows only unconnected items.
- [ ] Step 4: Commit.

### Task 5: Router

**Files:**
- Create: `hardware/gen/router.py`, `hardware/gen/route_all.py`

**Interfaces:**
- `router.Router(board).route(net, a_xy_layer, b_xy_layer, width) -> bool` on a 0.05 mm grid, F.Cu/B.Cu, through vias, clearance from netclass; GND and plane rails connect by vias into the inner zones.

- [ ] Step 1: Run `kicad-cli pcb drc --schematic-parity --exit-code-violations` → many unconnected.
- [ ] Step 2: Write router (A* with octile moves, via cost, rip-up of the blocking net and retry, shortest-first order, power nets wider).
- [ ] Step 3: Route; refill zones; DRC → 0 errors, 0 unconnected, 0 parity issues.
- [ ] Step 4: Commit.

### Task 6: Fab outputs and docs

**Files:**
- Create: `hardware/gen/make_outputs.py`, `hardware/gen/bom.py`; output `hardware/fab/*`, `hardware/jlcpcb/*`, `hardware/parts/*`, `hardware/docs/*`

- [ ] Step 1: `make_outputs.py` writes gerbers + drill (zip), positions, JLC BOM/CPL, LCSC order with stock and price from LCSC on the day, user-sourced list, schematic PDF, top/bottom renders, board STEP; it fails if any LCSC line has stock < 5 × qty.
- [ ] Step 2: Run; check the zip opens in `gerbview`-free way (count of layers = 4 copper + masks + silk + edge + drill).
- [ ] Step 3: Commit.

### Task 7: Firmware logic (host-tested C)

**Files:**
- Create: `firmware/app_usb_aud_paraportaguitar/src/logic/{encoder,controls,meter,settings,osc}.{c,h}`, `firmware/test/test_logic.c`, `firmware/test/run_tests.sh`

**Interfaces:**
- `int enc_step(enc_t *e, unsigned ab)` → −1/0/+1 per detent (Alps EC11: 4 states per detent; invalid transitions ignored).
- `void ctl_turn(ctl_t *c, knob_t k, int steps, unsigned now_ms)`; `void ctl_push(ctl_t *c, knob_t k)`; fields `gain_db` (0…40), `vol_db` (−80…0), `monitor`, `mute`; acceleration ×4 when ≥ 3 steps within 40 ms (volume only).
- `unsigned meter_leds(meter_t *m, int peak_dbfs_q8, unsigned now_ms)` → bits 0–5; `unsigned knob_leds(int value, int lo, int hi)`.
- `int settings_pack(const ctl_t*, uint8_t out[16])`, `int settings_unpack(ctl_t*, const uint8_t in[16])` (magic, version, CRC-8; returns 0 on bad data → defaults).
- `osc_plan(unsigned rate, unsigned *en48, unsigned *en44, int *step_off_first)`.

- [ ] Step 1: Write `test_logic.c` with: full CW/CCW cycles → ±1 per detent; bounce sequences → 0 net; gain clamps at 0 and 40; default gain 12; volume acceleration; mute/monitor toggles; meter thresholds and 1 s peak hold; knob display window; settings round trip and corrupt CRC → defaults; osc plan never enables both.
- [ ] Step 2: `run_tests.sh` → fails (missing sources).
- [ ] Step 3: Implement.
- [ ] Step 4: `run_tests.sh` → all pass.
- [ ] Step 5: Commit.

### Task 8: Firmware application (XMOS)

**Files:**
- Create: `firmware/app_usb_aud_paraportaguitar/CMakeLists.txt`, `firmware/deps.cmake`, `src/core/{paraportaguitar.xn,xua_conf.h,xua_conf_tasks.h}`, `src/extensions/{audiohw.xc,tac5212.c,tac5212.h,board_ctrl.xc,board.h,usermix.c,flash_port.c}`

**Interfaces:**
- Consumes Task 7. lib_xua hooks: `AudioHwInit()`, `AudioHwConfig(unsigned samFreq, unsigned mClk, unsigned dsdMode, unsigned sampRes_DAC, unsigned sampRes_ADC)`, `UserBufferManagement(unsigned sampsFromUsbToAudio[], unsigned sampsFromAudioToUsb[])`.
- `tac5212_init(i2c)`, `tac5212_set_adc_gain(int db)`, `tac5212_set_dac_volume(int db, int mute)` (register writes listed in `tac5212.h` with datasheet references).

- [ ] Step 1: Host-compile `tac5212.c` against a fake I²C that records writes; test the init sequence starts with P0_R2 IOVDD_IO_MODE and the gain/volume register codes (161 + 2·dB).
- [ ] Step 2: Implement; test passes.
- [ ] Step 3: Write the XC application files (not buildable here; reviewed against lib_xua 5.5.0 API names from the microDAC firmware).
- [ ] Step 4: Commit.

### Task 9: README and publish

**Files:**
- Create: `README.md`, `LICENSE` (MIT), `.gitignore`, `.gitattributes`

- [ ] Step 1: README: what it is, renders, signal path, parts and why, cost, layout, ordering, assembly, firmware build/flash, use, check before you order, status.
- [ ] Step 2: Final checks: `check_design.py`, ERC, DRC (0/0/0), `run_tests.sh`.
- [ ] Step 3: Commit and `git push -u origin main`.
