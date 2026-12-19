# paraPortaGuitar case

A cyberpunk shell for the board: a graphite body with an armoured hood over the guitar jack
and knobs in a neon accent colour. Five parts print without supports. Four M2 screws hold it
together, and a MagSafe ring on the back sticks it to the phone.

![The case, assembled](render_case.png)

| Exploded | Back |
|---|---|
| ![Exploded view](render_exploded.png) | ![Back with the MagSafe ring recess](render_back.png) |

## Files

| File | What |
|---|---|
| `ppg_tray.stl` | The back half: MagSafe ring recess, screw posts, a cradle under the guitar jack's thread |
| `ppg_deck.stl` | The lid: light windows over the LEDs, holes for the knobs, vents over the XMOS chip |
| `ppg_hood.stl` | The cap over the 6.35 mm jack (the tallest part on the board) |
| `ppg_knob.stl` | The knob: print two |
| `ppg_*.step` | The same parts as STEP, in their assembled position |
| `render_*.png` | The renders on this page, and `render_print.png`, the print plate |

The STL files are already turned the way they print: the tray floor down, the deck, hood and
knobs upside down (their top faces on the bed).

![Print plate](render_print.png)

## Printing

- **Material**: PETG or PLA. Graphite or black for the tray and deck. Neon yellow (or magenta,
  or cyan) for the hood and knobs.
- **Supports**: none. Every overhang is 45 degrees or less.
- **Bridges**: the MagSafe recess on the back of the tray is a 7 mm wide ring the first layers
  bridge across. Keep bridge detection on (the default in PrusaSlicer, Bambu Studio, Cura).
- **Settings**: 0.2 mm layers, 3 walls, 20 % infill. The knobs print better at 0.12 to 0.16 mm,
  which keeps the D-bore round.
- **Bed face**: the labels and panel lines are engraved into faces that print on the bed. A
  textured PEI sheet gives the deck and hood a nice finish.

## What else you need

- 4 x M2 x 12 screws, cap or button head (thread-forming screws for plastic are best; plain
  machine screws also cut their own thread in the 1.7 mm pilot holes)
- 1 x MagSafe ring sticker, 56 mm across and up to 0.7 mm thick (the kind sold to make a phone
  case MagSafe-compatible)

## Assembly

1. **Flash the firmware first.** The deck covers J3, the XTAG debug header. After the first
   flash, updates go over USB.
2. Stick the MagSafe ring into the recess on the back of the tray. Its centre is 4 mm right of
   and 3.5 mm above the board's centre, so the ring clears the headphone notch.
3. Lay the board in the tray. The guitar jack's thread rests in the cradle on the left wall.
4. Drop the hood over the guitar jack. Its slot slides down over the thread.
5. Put the deck on. Its window goes over the hood, and the hood's 45-degree lip sits under the
   window's chamfer, so the deck holds the hood down.
6. Screw the four M2 screws through the deck into the tray. Stop when they are snug: they cut
   into plastic.
7. Push the knobs on. The pointer is over the shaft's flat. If a knob is tight, open the bore with
   a 6 mm drill turned by hand. If it is loose, use a drop of glue.

The encoders' M7 nuts are optional. The knobs have a recess for them, so you can fit a nut on
each bushing on top of the deck if you want the deck clamped there too.

## Size

68.8 x 99.4 mm. The body is 15.4 mm thick. The hood stands 24.6 mm above the phone and the
knobs 28 mm. The top wall, on the camera side, is only 1.6 mm thick so the case stays close to
the board's edge.

## Fit check

`gen_case.py` loads the 3D model of the populated board (`../paraportaguitar_board.step`) and
intersects every part with every component, the board and the other parts. The last run found
no overlaps. The jack, encoder and USB-C models are drawn from the makers' drawings (see
`../gen/gen_models.py`). Real parts and printers vary by a few tenths of a millimetre, so print
the hood and tray first and try them on the board before printing the rest.

## Regenerating

```
pip install cadquery          # Python 3.10 to 3.12
cd hardware/gen
python gen_case.py            # parts, fit check, renders; --no-render skips the renders
python gen_case.py --assembly # also case + board as one STEP (about 45 MB, not kept in git)
```

The dimensions are at the top of `gen_case.py`: wall thickness, clearance to the board, deck
height, knob size, the MagSafe ring recess.
