# paraPortaGuitar

**Guitar → USB-C → GarageBand.** A one-channel guitar interface the size of a MagSafe wallet
(64 × 95 mm), made to ride on the back of an iPhone or iPad. Plug in the guitar, plug in your
headphones, plug in the phone, and play through GarageBand's amps. Class compliant (USB Audio
2.0), so there's no app and no driver: iOS, iPadOS, Android, macOS, Windows and Linux.

Board silkscreen: *PARAKHNEVICH DESIGN · PROJECT_PARAPORTAGUITAR rev 1.0*. The sibling of the
[microDAC — Zver Edition](https://github.com/Micr0wave3/microDAC_Zver_Edition), with the same
footprint, the same XMOS core and the same way of building it.

![paraPortaGuitar, 3D render](hardware/docs/render_3d.png)

| Top | Bottom |
|---|---|
| ![top](hardware/docs/render_top.png) | ![bottom](hardware/docs/render_bottom.png) |

*Renders: KiCad 10 from `hardware/paraportaguitar.kicad_pcb`, black solder mask, white
silkscreen, ENIG.*

**Current state:** board rev 1.0, firmware 1.0. The board passes KiCad DRC and ERC. Not built
yet, and the firmware has not been compiled for the XU316 yet (see [Status](#status)).

## Highlights

- **A real guitar input.** 6.35 mm jack, 1 MΩ, into a low-noise CMOS buffer (TI OPA2376) and
  differentially into a 119 dB ADC (TI TAC5212). Full scale at 1.41 V peak, so even hot
  humbuckers don't clip at the lowest gain.
- **GAIN knob**, 0 to +40 dB in 1 dB steps, remembered at power-up. **Push it** for direct
  monitoring: the dry guitar in your headphones with about 1 ms of delay.
- **VOLUME knob** for the headphones, −80 to 0 dB, faster when you spin it. **Push it** to mute.
- **Six-LED meter** from −36 dBFS to clip with peak hold, which shows each knob's position while
  you turn it. MON and USB lights.
- **3.5 mm headphone out** driven straight from the codec, up to 62.5 mW into 16 Ω.
- **XMOS XU316** USB Audio Class 2.0 in asynchronous mode: the audio runs from its own two
  oscillators (44.1 and 48 kHz families) and USB jitter never reaches it. 44.1 to 96 kHz,
  24-bit, firmware updates over USB.
- **Out of the camera's way.** The guitar jack sticks out of the left edge and the headphones
  plug into the notch, so nothing covers the lenses and the right edge stays free when the phone
  lies on its side. USB-C on the bottom edge, the MagSafe ring on the back.
- **Bus powered** from the phone. Parts cost about USD 35 a board (LCSC plus the XU316 from
  DigiKey), plus the PCB.
- **A cyberpunk case** to 3D print: graphite body, neon hood over the guitar jack, neon knobs,
  light windows over the meter, a MagSafe ring recess on the back. No supports needed.

![The case](hardware/case/render_case.png)

```
guitar ─6.35 mm─▶ ESD + 1 MΩ ─▶ OPA2376 buffer ─┬─ + ─▶ IN1P ┐
                                                 └─ inverter ─▶ IN1M ┘ TAC5212 ADC ──I²S──┐
                                                                                          ▼
phone / iPad ◀──USB-C, USB Audio 2.0 (1 in, 2 out)──▶ XMOS XU316 ◀── knobs, I²C ──▶ LED expander
                                                          │ I²S  (+ direct monitor mix)
                                                          ▼
                                    TAC5212 DAC + headphone driver ─▶ 3.5 mm (L, R, common)
```

## Repository layout

| Path | What's in it |
|---|---|
| [`hardware/`](hardware/) | The hardware project. Its [README](hardware/README.md) is the full design document: parts and why, board details, the check-before-you-order list, assembly, use |
| `hardware/paraportaguitar.kicad_pro` / `.kicad_sch` / `.kicad_pcb` | KiCad 10 project: one-sheet schematic and 4-layer board |
| `hardware/paraportaguitar_board.step` | Populated board as a STEP model, to design your own case around |
| `hardware/jlcpcb/` | Ready-to-upload JLCPCB gerbers, BOM and CPL for assembly, [ordering notes](hardware/jlcpcb/README_JLCPCB.md) |
| `hardware/fab/` | Generic gerbers, drill and pick-and-place files for other fabs |
| `hardware/parts/` | LCSC BOM-tool order list and the one part you buy elsewhere |
| `hardware/docs/` | Schematic PDF, assembly drawing, renders |
| [`hardware/case/`](hardware/case/) | The 3D-printable case and knobs: STL, STEP, renders, print notes |
| `hardware/gen/` | The Python that generated the schematic, board, 3D models, outputs and case |
| `firmware/app_usb_aud_paraportaguitar/` | XMOS `lib_xua` 5.5.0 application |
| `firmware/test/` | Host tests for the firmware's C parts |

## Getting started

**Order and build a board**

1. Upload `hardware/jlcpcb/paraportaguitar_gerbers_jlcpcb.zip` to JLCPCB: 4 layers, 1.6 mm,
   ENIG, black solder mask, impedance stack-up JLC04161H-7628, with a stencil. Or let JLC
   assemble it from the BOM and CPL in the same folder: see the
   [ordering notes](hardware/jlcpcb/README_JLCPCB.md).
2. Upload `hardware/parts/paraportaguitar_order_LCSC.csv` to LCSC's BOM Tool, and buy the
   XU316 at DigiKey (`hardware/parts/paraportaguitar_user_sourced.csv`).
3. Paste, place and reflow, then solder the jacks and knobs. Every passive is 0603 or bigger;
   the QFNs need paste and hot air or a hot plate. Check the supply rails from a
   current-limited supply before you plug it into a phone. Details:
   [Assembly](hardware/README.md#assembly).

**Build and flash the firmware** (XMOS XTC tools 15.3+ and an XTAG-4 on the debug header J3)

```
cd firmware/app_usb_aud_paraportaguitar
cmake -G "Unix Makefiles" -B build        # fetches lib_xua 5.5.0, lib_i2c, lib_i2s, ...
xmake -C build
xflash --boot-partition-size 0x200000 --factory bin/app_usb_aud_paraportaguitar.xe
```

After that, updates go over USB with `xmosdfu`. Flash it before you close the case: the case
covers J3.

**Host tests** for the firmware's C parts, on any PC with a C compiler (or
`pip install ziglang` and `CC="python -m ziglang cc"`):

```
sh firmware/test/run_tests.sh
```

**Print the case**: see [hardware/case/](hardware/case/).

**Play**

1. Guitar into the side, headphones into the notch, VOLUME down.
2. USB-C into the iPhone or iPad: it shows up as *paraPortaGuitar*, input and output.
3. GarageBand: a new Amp track, input 1, monitoring on.
4. Play hard and turn GAIN up until the red LED flashes on the loudest notes, then back off a
   step or two. Set VOLUME.

## Status

- **Hardware, rev 1.0:** KiCad 10. DRC shows 0 errors and 0 unconnected items, the board and
  schematic match, and ERC shows no errors. The netlist is also checked pin for pin against
  the design script. Not built yet.
- **Firmware:** written against the `lib_xua` 5.5.0, `lib_i2c` and `lib_i2s` sources. The C
  parts (encoders, knob logic, meter, settings record, oscillator plan, the codec's register
  sequences and the sample hook) pass 205 host checks, but the XC parts have never been built
  with the XMOS tools, so expect compile fixes on the first build.
- Before ordering, read [Check before you order](hardware/README.md#check-before-you-order).
  It lists what still needs checking on real parts. The big one: the headphone jack's sleeve
  sits at about 1.65 V, not ground.
- The firmware uses XMOS's evaluation USB VID/PID. That's fine for personal use, but get your
  own IDs before making more than a few.

## Roadmap

**Done**

- [x] Rev 1.0 board: schematic and 4-layer layout, DRC/ERC clean, gerbers, BOM and CPL for JLCPCB
- [x] Firmware 1.0: USB Audio 2.0 at 44.1–96 kHz, gain/volume knobs, meter, direct monitoring,
      settings in flash, DFU; host tests passing
- [x] 3D-printable case and knobs

**Next: bring-up**

- [ ] First build of the firmware with the XMOS tools, and the compile fixes
- [ ] Assemble the first board; check the rails on a current-limited supply
- [ ] Flash over XTAG-4; check it enumerates on iPhone, iPad, Android, macOS and Windows
- [ ] Check the TAC5212 setup: input level and noise, the headphone output, both clock families
- [ ] Knobs, LEDs, direct monitoring, the settings surviving a power cycle

**Then: measure and tune**

- [ ] Input noise, THD+N and headroom against real pickups; set the default gain from them
- [ ] Headphone output power and noise into 16 and 32 Ω
- [ ] Round-trip latency in GarageBand
- [ ] Fit check of the printed case

**Later**

- [ ] Rev 1.1 with whatever bring-up finds
- [ ] Own USB VID/PID before building more than a few

## License

MIT, see [LICENSE](LICENSE). Libraries fetched at build time come under their own licences.
