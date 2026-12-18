#include "tac5212.h"

static int clamp(int v, int lo, int hi)
{
    return v < lo ? lo : (v > hi ? hi : v);
}

uint8_t tac5212_adc_code(int gain_db)
{
    return (uint8_t)(161 + 2 * clamp(gain_db, 0, 40));
}

uint8_t tac5212_dac_code(int vol_db, int mute)
{
    return mute ? 0 : (uint8_t)(201 + 2 * clamp(vol_db, -80, 0));
}

static int put(tac5212_write_t out[], int n, uint8_t reg, uint8_t val, uint8_t delay_ms)
{
    out[n].reg = reg;
    out[n].val = val;
    out[n].delay_ms = delay_ms;
    return n + 1;
}

int tac5212_gain_seq(tac5212_write_t out[], int gain_db)
{
    return put(out, 0, TAC_ADC_CH1_DVOL, tac5212_adc_code(gain_db), 0);
}

int tac5212_volume_seq(tac5212_write_t out[], int vol_db, int mute)
{
    uint8_t v = tac5212_dac_code(vol_db, mute);
    int n = 0;
    n = put(out, n, TAC_DAC_CH1A_DVOL, v, 0);
    n = put(out, n, TAC_DAC_CH1B_DVOL, v, 0);
    n = put(out, n, TAC_DAC_CH2A_DVOL, v, 0);
    n = put(out, n, TAC_DAC_CH2B_DVOL, v, 0);
    return n;
}

int tac5212_init_seq(tac5212_write_t out[], int gain_db, int vol_db, int mute)
{
    int n = 0;
    n = put(out, n, TAC_PAGE_CFG, 0x00, 0);
    n = put(out, n, TAC_SW_RESET, 0x01, 2);                 // back to defaults (asleep) after a DFU restart
    n = put(out, n, TAC_PAGE_CFG, 0x00, 0);
    // IOVDD_IO_MODE (1.8 V I/O, full speed) | SLEEP_EXIT_VREF_EN | SLEEP_ENZ; AVDD_MODE 0 for 3.3 V.
    // Channel registers may be written 10 ms after leaving sleep (datasheet 7.4.2).
    n = put(out, n, TAC_DEV_MISC_CFG, 0x0B, 10);
    n = put(out, n, TAC_MISC_CFG1, 0x55, 0);                // INCAP_QCHG 12.5 ms: 2.2 uF caps x 800 R
    n = put(out, n, TAC_PASI_CFG0, 0x70, 0);                // I2S, 32-bit words, target mode
    n = put(out, n, TAC_PASI_TX_CH1_CFG, 0x20, 0);          // ADC ch1 on the left slot
    n = put(out, n, TAC_PASI_TX_CH2_CFG, 0x00, 0);          // ch2 not sent
    n = put(out, n, TAC_PASI_RX_CH1_CFG, 0x20, 0);          // left slot to DAC ch1 (OUT1P)
    n = put(out, n, TAC_PASI_RX_CH2_CFG, 0x30, 0);          // right slot (16) to DAC ch2 (OUT2P)
    n = put(out, n, TAC_VREF_MICBIAS, 0x00, 0);             // VREF 2.75 V: 2 Vrms differential in
    n = put(out, n, TAC_ADC_CH1_CFG0, 0x00, 0);             // differential, 5 kOhm, AC coupled
    n = put(out, n, TAC_ADC_CH1_DVOL, tac5212_adc_code(gain_db), 0);
    n = put(out, n, TAC_OUT1X_CFG0, 0x34, 0);               // SRC DAC, CFG 5: OUT1P signal, OUT1M VCOM, OUT2M sense
    n = put(out, n, TAC_OUT1X_CFG1, 0x60, 0);               // OUT1P headphone drive, 0 dB
    n = put(out, n, TAC_OUT1X_CFG2, 0x60, 0);               // OUT1M headphone drive (carries both returns)
    n = put(out, n, TAC_OUT2X_CFG0, 0x30, 0);               // SRC DAC, CFG 4: pseudo-differential (TI E2E for the sense setup)
    n = put(out, n, TAC_OUT2X_CFG1, 0x60, 0);               // OUT2P headphone drive, 0 dB
    n = put(out, n, TAC_OUT2X_CFG2, 0x60, 0);
    n += tac5212_volume_seq(out + n, vol_db, mute);
    n = put(out, n, TAC_CH_EN, 0x8C, 0);                    // IN1, OUT1, OUT2 (datasheet: after all other registers)
    n = put(out, n, TAC_PWR_CFG, 0xC0, 0);                  // ADC and DAC up, MICBIAS off; last
    return n;
}
