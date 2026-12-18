#include "meter.h"

static const int THRESH_DB[6] = {-36, -24, -18, -12, -6, -1};

void meter_init(meter_t *m)
{
    m->hold_q8 = METER_SILENT;
    m->hold_ms = 0;
}

unsigned meter_leds(meter_t *m, int peak, unsigned now_ms)
{
    int expired = (unsigned)(now_ms - m->hold_ms) > METER_HOLD_MS;
    if (peak >= m->hold_q8 || expired) {
        m->hold_q8 = peak;
        m->hold_ms = now_ms;
    }
    int level = m->hold_q8 > peak ? m->hold_q8 : peak;
    unsigned bits = 0;
    for (int i = 0; i < 6; i++)
        if (level >= THRESH_DB[i] * 256)
            bits |= 1u << i;
    return bits;
}

unsigned knob_leds(int value, int lo, int hi)
{
    if (hi <= lo || value <= lo)
        return 0;
    if (value >= hi)
        return 0x3F;
    int n = ((value - lo) * 6 + (hi - lo) - 1) / (hi - lo);    // any value above lo lights one
    return (1u << n) - 1;
}

int meter_dbfs_q8(uint32_t a)
{
    if (a == 0)
        return METER_SILENT;
    // log2 in Q8: integer part from the top bit, fraction from a 16-entry table with interpolation
    static const unsigned short LOG2_Q8[17] = {0, 22, 44, 63, 82, 100, 118, 134, 150, 165, 179,
                                               193, 207, 220, 232, 244, 256};
    int msb = 31;
    while (!(a & (1u << msb)))
        msb--;
    uint32_t frac = msb >= 8 ? (a >> (msb - 8)) & 0xFF : (a << (8 - msb)) & 0xFF;   // 8 bits below the MSB
    int idx = frac >> 4, rem = frac & 15;
    int lg = msb * 256 + LOG2_Q8[idx] + ((LOG2_Q8[idx + 1] - LOG2_Q8[idx]) * rem) / 16;
    // dB = 6.0206 * (log2(a) - 31); 6.0206 in Q8 = 1541
    return (int)(((long long)(lg - 31 * 256) * 1541) / 256);
}
