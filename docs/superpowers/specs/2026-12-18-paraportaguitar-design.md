# paraPortaGuitar: design

*18 December 2026. Approved in conversation: XMOS platform, guitar jack on the left edge.*

## What it is and why

A one-channel USB-C audio interface for recording guitar into GarageBand on an iPhone or iPad.
It keeps the footprint and style of the microDAC Zver Edition (64 × 95 mm, MagSafe-wallet size,
clips to the back of the phone), so it can travel with the phone: guitar in, amp sims from
GarageBand in the headphones, ideas recorded anywhere.

Success: plug guitar and headphones in, plug the phone in, GarageBand shows a 24-bit input; the
gain knob gets a clean level for any guitar without hiss under high-gain amp sims; the volume
knob sets the headphones.

## Goals

- Hi-Z guitar input (about 1 MΩ) on a 6.35 mm jack, low noise, enough headroom for hot pickups.
- Gain: a knob that sets a **programmable** gain (stored, recalled at power-up).
- 3.5 mm headphone output with its own volume knob.
- USB-C, class compliant (USB Audio 2.0): no app or driver on iOS, iPadOS, macOS, Android,
  Windows 10+, Linux. Bus powered from the phone.
- Good parts, not extravagant ones. Everything at LCSC except the XU316 (as on the microDAC).
- Same board size and outline family as the microDAC: 64 × 95 mm, 6 mm corners, 4 layers,
  the bottom-left plug notch for the headphone plug, USB-C centred on the bottom edge.

## Non-goals

- No charge-through (no second USB-C port, no PD controller). Long sessions run on the phone's
  battery.
- No mic preamp, phantom power, second input, MIDI, display, DSP effects. GarageBand does the amps.
- No case in this round (the board STEP model is provided to design one round).
- No rain sealing (open 6.35 mm jack and knobs).

## Anti-goals

- Anything on the top edge (it would clip the phone's camera) or on the right edge (the phone is
  tilted on its side for recording).
- Audible hiss with high-gain amp sims at normal gain settings.
- A design that needs a computer or an app to use day to day.

## Constraints

- **Edges.** "Left" means the left edge looking at the board's top face (the face away from the
  phone), the same edge the microDAC's headphone jack sits on. The guitar jack sits there, above the
  headphone jack; its plug leaves sideways. Tall parts (jack, knobs) stay in the lower two-thirds,
  away from the camera.
- **Thickness.** The 6.35 mm jack (Neutrik NMJ6HCD2, 15.7 mm body) and the knobs set the height:
  about 20 mm with knobs. The microDAC's 10 mm can't be kept with a standard guitar jack.
- **Power.** Phone USB-C bus power at 5 V (an iPhone supplies up to 4.5 W to accessories).
- **I/O voltage.** XU316-1024-QF60A runs its I/O at 1.8 V: every chip on its pins talks 1.8 V.
- **Firmware toolchain.** The XMOS tools need an account; firmware can't be built here. The C
  logic is host-tested; the XC parts are written against lib_xua 5.5.0 like the microDAC's.
- **Fab.** JLCPCB 4-layer, 1.6 mm, JLC04161H-7628, 0.1 mm track/space, 0.25/0.5 mm vias.
  Nothing passive below 0603 (hand assembly), as on microDAC rev 3.1+.

## Approaches considered

1. **XMOS XU316 + audio codec (chosen).** USB Audio 2.0 at 24-bit, asynchronous clocking,
   firmware controls gain/volume/monitoring and saves them. Builds on the microDAC's XMOS core
   (power, clocks, flash, USB, debug header) and firmware structure. Costs a QFN-60, 4 layers,
   XMOS tools and an XTAG for the first flash.
2. **Fixed-function USB codec (TI PCM2900 class).** No firmware, 2 layers, about 12 CHF; but
   16-bit with about 89 dB range (hiss under high-gain amp sims) and plain analog pots.
   Rejected for sound quality.

Codec choice within approach 1:

- **TI TAC5212 (chosen):** one chip with a 119 dB stereo ADC and a 120 dB DAC with a 62.5 mW
  headphone driver (16 Ω), I²C, VQFN-24 4 × 4 mm 0.5 mm pitch, at LCSC (431 in stock,
  7.87 USD, 18 Dec 2026).
- microDAC's TLV320ADC3120 + CS43131: two chips, 10.7 USD together, 17 and 54 in stock, more
  supporting parts (charge pumps, three supplies). More than a monitoring output needs.

## The design

### Signal path

```
guitar ─6.35 mm─▶ protection ─▶ OPA2376 buffer ──┬─ leg + ──▶ IN1P ┐
          (1 MΩ)                 (unity)          └─ inverter ─▶ IN1M ┘ TAC5212 ADC (diff, 2 Vrms FS)
                                                                            │ I²S
phone ◀─USB-C─▶ XU316 (USB Audio 2.0, 1 in / 2 out) ◀───────────────────────┘
                     │ I²S          ┌────────────── direct monitor mix (firmware, switchable)
                     ▼              ▼
                TAC5212 DAC ─▶ pseudo-differential headphone driver ─▶ 3.5 mm TRS
                                (L, R, common sensed at the jack)
```

- **Input stage.** Tip → 1 kΩ series → 100 pF + ESD diode to ground → 100 nF C0G coupling →
  1 MΩ bias to VBIAS (about 2.0 V) → OPA2376 (CMOS, 7.5 nV/√Hz, 2 fA/√Hz current noise) as a
  unity-gain buffer. The second half inverts it (10 k / 10 k). The two legs go AC-coupled into
  the TAC5212's differential input 1. Differential gain 2: a guitar peak of 1.41 V reaches full
  scale, more than hot humbuckers deliver. The op-amp runs from filtered 5 V (ferrite + RC), biased
  at 2.0 V, inside its input range. The jack's tip switch shorts the input to ground when nothing is
  plugged in.
- **Gain is digital, and that is enough.** The ADC's noise at 0 dB (about 2.2 µV over 2 Vrms,
  1.1 µV referred to the guitar) sits below the pickup's own thermal noise (about 1.8 µV for a
  10 kΩ pickup), so analog gain would add nothing audible. The knob sets the ADC's digital gain,
  0 to +40 dB in 1 dB steps.
- **Headphones.** TAC5212 OUT1P = left, OUT2P = right, OUT1M = common (VCOM), OUT2M senses the
  common at the jack (TI's capacitor-free pseudo-differential mode). 1 Vrms full scale, 62.5 mW
  into 16 Ω. The jack's sleeve is at VCOM, not ground: noted in the README (don't connect the
  headphone output to a grounded input while the guitar side is earthed).
- **Clocks.** As on the microDAC: 24.576 and 22.5792 MHz oscillators (SCTF SX2M) on a clean 1.8 V
  LDO, but **no mux** (the 74LVC1G157 is out of stock): both outputs are tri-state and are wired
  together through 33 Ω, each enabled by its own XU316 pin (break-before-make in firmware).
  The XU316 is I²S master; the TAC5212 is I²S target and runs its own PLL from BCLK.
- **Rates.** 44.1, 48, 88.2, 96 kHz; 24-bit (16 and 32 also offered).

### Controls and lights

- **GAIN knob** (Alps EC11E18244A5, 18 pulses / 36 detents, push switch): 1 dB per detent,
  0 to +40 dB, default +12 dB. **Push** toggles direct monitoring (dry guitar mixed into the
  headphones in the XU316, about 1 ms; off by default so you hear GarageBand's amp).
- **VOLUME knob** (same part): headphone level in the TAC5212's DAC volume, 1 dB per detent,
  faster when turned quickly, −80 to 0 dB. **Push** mutes the headphones.
- The phone's own volume (USB volume control) still works on the playback, on top of the knob.
- **Meter**: six LEDs in a row above the GAIN knob, green-green-green-yellow-yellow-red at about
  −36, −24, −18, −12, −6 and −1 dBFS, peak-held for 1 s on red. While a knob turns, the row shows
  that knob's position for 1.5 s. **MON** LED (blue) when direct monitoring is on, **USB** LED
  (green) when the phone is streaming. All eight from a TI TCA6408A on the I²C bus (the XU316's
  1.8 V pins can't light green or blue LEDs), LEDs lit from 5 V.
- Gain, volume, monitor and mute are saved in the boot flash two seconds after the last change.

### Power

- USB-C (HRO TYPE-C-31-M-12; ordinary, not sealed): CC1/CC2 5.1 kΩ to ground (sink), SMF5.0A TVS
  on VBUS, USBLC6-2SC6 on D+/D−, ferrite into +5V.
- From the microDAC unchanged: TLV62569 bucks for +1V8_D (I/O, flash, codec IOVDD, expander) and
  +0V9 (XU316 core, enabled by 1.8 V), TLV75533 for the USB PHY's 3.3 V, TPS7A2018 for the
  oscillators.
- New: TPS7A2033 low-noise 3.3 V for the TAC5212's AVDD (3.3 V needed for the 2 Vrms mode);
  filtered +5V_OP for the op-amp.

### Board

- 64 × 95 mm, 6 mm corners, 12 × 38 mm notch at the bottom left for the headphone plug (as on the
  microDAC), 1.6 mm, 4 layers: F.Cu signals, In1 solid ground, In2 ground with power islands,
  B.Cu short hops + ground.
- Left edge, top to bottom: guitar jack (body front at the board edge, ferrule out 2.9 mm), then
  the headphone jack above the notch, mouth down into the notch.
- Bottom edge: USB-C centred (x = 32 mm).
- Right half, lower two-thirds: the two knobs (GAIN above VOLUME); the meter row above GAIN.
- Analog (input stage, codec, headphone jack) on the left; XU316, flash and regulators bottom
  centre/right, the XTAG header (2 × 10, 1.27 mm) bottom right.
- Back: no SMD parts; the through-hole pins of the jack and knobs come through. MagSafe ring
  outline in silkscreen (the ring goes on the case).
- Silkscreen in the microDAC's voice: PARAKHNEVICH DESIGN, PROJECT_PARAPORTAGUITAR, labels in
  English and Russian (GAIN / УСИЛЕНИЕ, VOLUME / ГРОМКОСТЬ, GUITAR / ГИТАРА, PHONES / УШИ).

### XU316 pins

Same as the microDAC where the function is the same: QSPI flash, MCLK into both tiles (pins 7,
14), I²S BCLK X1D10, LRCK X1D01, data out X1D00, ADC data in X1D34, I²C SCL X0D37 / SDA X0D38,
xSCOPE link to the XTAG header. New: oscillator enables X1D22 (48 kHz family) and X1D13 (44.1 kHz
family); the six encoder lines on port 8D bits 0, 3, 4, 5, 6, 7 (X0D36, X0D39–X0D43), pulled up to
1.8 V with RC debouncing.

### Firmware

lib_xua 5.5.0 application, like the microDAC's but small:
- USB Audio 2.0, asynchronous, 1 input / 2 output channels, DFU for updates over USB.
- Codec driver (TAC5212 over I²C at 0x50: IOVDD_IO_MODE first, wake, ADC ch1 differential AC
  coupled 10 kΩ, outputs pseudo-differential headphone with external sense, I²S 32-bit target).
- Oscillator switching per sample-rate family.
- Board control: encoder decoding, gain/volume/monitor/mute logic, meter, settings in flash.
- Direct monitor mix in lib_xua's sample hook.
- Pure C logic (encoder decoder, gain/volume mapping, meter, settings format) host-tested.

### Deliverables (pushed to github.com/Micr0wave3/paraPortaGuitar)

- `hardware/`: KiCad 10 project (schematic, 4-layer board, project symbols/footprints), the Python
  generators in `gen/`, gerbers + drill + placement, JLCPCB BOM/CPL, LCSC order list, schematic PDF,
  renders, board STEP.
- `firmware/`: the XMOS application, host tests, tools.
- `README.md`: what it is, how to order, build, flash, use; check-before-you-order list.

## Left to the builder

- Exact placement and routing inside the zones above; passive values not fixed here follow the
  datasheets' typical circuits.
- Choice of the C0G/film part for the input coupling capacitor and other commodity passives
  (cheapest in-stock LCSC part of the right value, rating and size).
