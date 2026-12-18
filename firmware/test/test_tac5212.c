// Host test for the TAC5212 register sequences (tac5212.c): order, values and volume codes.
#include <stdio.h>
#include <stdint.h>
#include "tac5212.h"

static int fails, checks;
#define EQ(a, b) do { long _a = (long)(a), _b = (long)(b); checks++; \
    if (_a != _b) { fails++; printf("FAIL %s:%d: %s = %ld, want %ld\n", __FILE__, __LINE__, #a, _a, _b); } } while (0)

static int find(const tac5212_write_t *w, int n, uint8_t reg)
{
    for (int i = 0; i < n; i++)
        if (w[i].reg == reg)
            return i;
    return -1;
}

static int value(const tac5212_write_t *w, int n, uint8_t reg)
{
    int i = find(w, n, reg);
    return i < 0 ? -1 : w[i].val;
}

static void test_init(void)
{
    tac5212_write_t w[TAC5212_INIT_MAX];
    int n = tac5212_init_seq(w, 12, -20, 0);
    EQ(n > 0 && n <= TAC5212_INIT_MAX, 1);
    EQ(w[0].reg, 0x00);                                    // page 0
    EQ(w[1].reg, 0x01);                                    // software reset...
    EQ(w[1].val, 0x01);
    EQ(w[1].delay_ms >= 1, 1);                             // ...then wait
    int first = 0;
    while (first < n && (w[first].reg == 0x00 || w[first].reg == 0x01))
        first++;
    EQ(w[first].reg, 0x02);                                // first configuration write: DEV_MISC_CFG
    EQ(w[first].val & 0x02, 0x02);                         // IOVDD_IO_MODE: IOVDD is 1.8 V
    EQ(w[first].val & 0x01, 0x01);                         // SLEEP_ENZ: wake
    EQ(w[first].val & 0x08, 0x08);                         // VREF on at wake
    EQ(w[first].val & 0x04, 0x00);                         // AVDD_MODE stays 0: AVDD is 3.3 V
    EQ(w[first].delay_ms >= 10, 1);                        // channel registers 10 ms after wake
    EQ(value(w, n, 0x1A), 0x70);                           // I2S, 32-bit words
    EQ(value(w, n, 0x1E), 0x20);                           // ADC ch1 -> left slot 0
    EQ(value(w, n, 0x28), 0x20);                           // left slot 0 -> DAC ch1 (OUT1P, HP_L)
    EQ(value(w, n, 0x29), 0x30);                           // right slot 0 -> DAC ch2 (OUT2P, HP_R)
    EQ(value(w, n, 0x50), 0x00);                           // ch1 differential, 5 kOhm, AC coupled
    EQ(value(w, n, 0x52), 161 + 2 * 12);                   // ADC gain +12 dB
    EQ(value(w, n, 0x05) >> 6, 1);                         // 12.5 ms quick charge for 2.2 uF
    EQ(value(w, n, 0x64), 0x34);                           // OUT1: DAC, pseudo-diff, OUT1M VCOM, OUT2M sense
    EQ(value(w, n, 0x6B), 0x30);                           // OUT2: DAC, pseudo-diff
    EQ(value(w, n, 0x65) >> 6, 1);                         // headphone drive on all four pins
    EQ(value(w, n, 0x66) >> 6, 1);
    EQ(value(w, n, 0x6C) >> 6, 1);
    EQ(value(w, n, 0x6D) >> 6, 1);
    EQ(value(w, n, 0x67), 201 - 40);                       // DAC volume -20 dB on all four DACs
    EQ(value(w, n, 0x69), 201 - 40);
    EQ(value(w, n, 0x6E), 201 - 40);
    EQ(value(w, n, 0x70), 201 - 40);
    EQ(w[n - 2].reg, 0x76);                                // channel enables second to last
    EQ(w[n - 2].val, 0x8C);                                // IN1, OUT1, OUT2
    EQ(w[n - 1].reg, 0x78);                                // power-up last
    EQ(w[n - 1].val, 0xC0);                                // ADC and DAC, no MICBIAS
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            if (w[i].reg == w[j].reg && w[i].reg > 0x01)
                EQ(w[i].reg, -1);                          // no configuration register twice
    n = tac5212_init_seq(w, 12, -20, 1);
    EQ(value(w, n, 0x67), 0);                              // muted at start
}

static void test_codes(void)
{
    EQ(tac5212_adc_code(0), 161);
    EQ(tac5212_adc_code(40), 241);
    EQ(tac5212_adc_code(55), 241);                         // clamped to +40 dB
    EQ(tac5212_adc_code(-3), 161);
    EQ(tac5212_dac_code(0, 0), 201);
    EQ(tac5212_dac_code(-80, 0), 41);
    EQ(tac5212_dac_code(-120, 0), 41);                     // clamped to -80 dB
    EQ(tac5212_dac_code(6, 0), 201);                       // never above 0 dB
    EQ(tac5212_dac_code(-10, 1), 0);                       // mute
}

static void test_runtime(void)
{
    tac5212_write_t w[4];
    EQ(tac5212_gain_seq(w, 33), 1);
    EQ(w[0].reg, 0x52);
    EQ(w[0].val, 161 + 66);
    EQ(tac5212_volume_seq(w, -30, 0), 4);
    EQ(w[0].reg, 0x67);
    EQ(w[1].reg, 0x69);
    EQ(w[2].reg, 0x6E);
    EQ(w[3].reg, 0x70);
    EQ(w[3].val, 201 - 60);
    tac5212_volume_seq(w, -30, 1);
    EQ(w[0].val, 0);
    EQ(w[2].val, 0);
}

int main(void)
{
    test_init();
    test_codes();
    test_runtime();
    printf("%d/%d codec checks passed\n", checks - fails, checks);
    return fails ? 1 : 0;
}
