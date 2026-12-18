// Input level meter: six LEDs at -36, -24, -18, -12, -6 and -1 dBFS with a 1 s peak hold, a bar
// display for knob values, and dBFS from a sample. Levels are dB x 256 (Q8). Plain C, host-tested.
#ifndef METER_H
#define METER_H
#include <stdint.h>

#define METER_HOLD_MS 1000u
#define METER_SILENT (-32768)

typedef struct {
    int hold_q8;
    unsigned hold_ms;
} meter_t;

void meter_init(meter_t *m);
unsigned meter_leds(meter_t *m, int peak_dbfs_q8, unsigned now_ms);
unsigned knob_leds(int value, int lo, int hi);
// 20 log10(abs / 2^31) in Q8, METER_SILENT for 0
int meter_dbfs_q8(uint32_t abs_sample);

#endif
