# Ordering from JLCPCB

## Bare boards (hand assembly)

Upload `paraportaguitar_gerbers_jlcpcb.zip` on the PCB order page:

- Layers **4**, size 64 × 95 mm (read from the gerbers), thickness **1.6 mm**. The outline has a
  12 × 38 mm notch at the bottom left for the headphone plug; JLC mills it with the outline.
- Stack-up **JLC04161H-7628** (the board's design rules assume it).
- Surface finish **ENIG**, so the QFN pads are flat (XU316 0.4 mm pitch, TAC5212 0.5 mm).
- PCB colour **black** with white silkscreen (the renders and the board's stack-up use these;
  any colour works electrically).
- Via covering: tented.
- **Add a stencil** (framework-less is fine).
- Leave PCB Assembly off.

Buy the parts from `../parts/paraportaguitar_order_LCSC.csv` (LCSC's BOM tool reads it) and
the XU316 from DigiKey (`../parts/paraportaguitar_user_sourced.csv`).

## Assembly quote

`paraportaguitar_BOM_jlcpcb.csv` and `paraportaguitar_CPL_jlcpcb.csv` are in JLC's formats and
line up with the gerbers (both use the board's bottom-left corner as origin).

1. Upload the gerbers zip and set the board options as above. Quantity **2** is JLC's assembly
   minimum.
2. Turn on **PCB Assembly**, top side only.
3. Upload the BOM and the CPL. JLC matches the lines by their LCSC numbers.
4. **U9** (XMOS XU316-1024-QF60A-C24) is not at LCSC: search it under **Global Sourcing**, or
   mark it *Do not place*, buy it from DigiKey (880-XU316-1024-QF60A-C24-ND) and solder it
   yourself (QFN-60 0.4 mm, stencil and hot air).
5. The through-hole parts, **J5** (the 6.35 mm jack) and **SW1, SW2** (the knobs), are easiest
   soldered by hand: mark them *Do not place* unless you want JLC's through-hole assembly.
6. Check the placement preview: pin 1 of U7 (TAC5212), U8, U9, U10, U11, the SOT-23 regulators,
   the LEDs' polarity (cathode to the expander), the oscillators X1 / X2, D1's cathode band, and
   J1's two staggered pad rows. The CPL's rotations for SOT-23, QFN, TSSOP, SOIC and the USB-C
   socket follow the community JLC rotation table; the preview is the final word.
