// TI TAC5212 codec (U7) register sequences. The driver only builds lists of register writes; the
// XC side (audiohw.xc) sends them over I2C to TAC5212_I2C_ADDR and waits delay_ms after each.
// That keeps this file plain C (host-tested) and the I2C interface in XC.
//
// Board: AVDD 3.3 V (internal AREG, AVDD_MODE 0), IOVDD 1.8 V (IOVDD_IO_MODE 1), ADDR to GND.
// No MCLK pin: the PLL locks to BCLK (CLK_SRC_SEL 0, sample rate auto-detected).
// Record: guitar buffer + inverter into IN1P/IN1M through 2.2 uF, channel 1 differential.
// Playback: OUT1P = left, OUT2P = right, OUT1M = VCOM to the sleeve, OUT2M senses the sleeve.
// Register numbers and fields: TAC5212 datasheet SLASF23A section 8.1.1.
#ifndef TAC5212_H
#define TAC5212_H
#include <stdint.h>

#define TAC5212_I2C_ADDR 0x50
#define TAC5212_INIT_MAX 32

// page 0 registers
#define TAC_PAGE_CFG        0x00
#define TAC_SW_RESET        0x01
#define TAC_DEV_MISC_CFG    0x02    // VREF_QCHG[5:4] SLEEP_EXIT_VREF_EN[3] AVDD_MODE[2] IOVDD_IO_MODE[1] SLEEP_ENZ[0]
#define TAC_MISC_CFG1       0x05    // INCAP_QCHG[7:6] SHDN_CFG[5:4] DREG_KA_TIME[3:2]
#define TAC_PASI_CFG0       0x1A    // FORMAT[7:6] WLEN[5:4]
#define TAC_PASI_TX_CH1_CFG 0x1E    // [5] enable, [4:0] slot (I2S: 0-15 left, 16-31 right)
#define TAC_PASI_TX_CH2_CFG 0x1F
#define TAC_PASI_RX_CH1_CFG 0x28
#define TAC_PASI_RX_CH2_CFG 0x29
#define TAC_VREF_MICBIAS    0x4D    // VREF_FSCALE[1:0]: 0 = 2.75 V, 2 Vrms differential full scale
#define TAC_ADC_CH1_CFG0    0x50    // INSRC[7:6] IMP[5:4] CM_TOL[3:2] FULLSCALE[1]
#define TAC_ADC_CH1_DVOL    0x52    // 0 mute, 1 = -80 dB ... 161 = 0 dB ... 255 = +47 dB, 0.5 dB steps
#define TAC_OUT1X_CFG0      0x64    // SRC[7:5] CFG[4:2] VCOM[1]
#define TAC_OUT1X_CFG1      0x65    // OUT1P DRIVE[7:6] LVL[5:3]
#define TAC_OUT1X_CFG2      0x66    // OUT1M DRIVE[7:6] LVL[5:3]
#define TAC_DAC_CH1A_DVOL   0x67    // 0 mute, 1 = -100 dB ... 201 = 0 dB ... 255 = +27 dB
#define TAC_DAC_CH1B_DVOL   0x69
#define TAC_OUT2X_CFG0      0x6B
#define TAC_OUT2X_CFG1      0x6C
#define TAC_OUT2X_CFG2      0x6D
#define TAC_DAC_CH2A_DVOL   0x6E
#define TAC_DAC_CH2B_DVOL   0x70
#define TAC_CH_EN           0x76    // IN_CH1..4 [7:4], OUT_CH1..4 [3:0]
#define TAC_PWR_CFG         0x78    // ADC_PDZ[7] DAC_PDZ[6] MICBIAS_PDZ[5]

typedef struct {
    uint8_t reg;
    uint8_t val;
    uint8_t delay_ms;       // wait after this write
} tac5212_write_t;

// Full start-up: reset, wake, configure, enable, power up. Returns the number of writes.
int tac5212_init_seq(tac5212_write_t out[], int gain_db, int vol_db, int mute);
// Input gain 0..+40 dB (ADC digital volume). Returns 1.
int tac5212_gain_seq(tac5212_write_t out[], int gain_db);
// Headphone volume -80..0 dB on both channels, or mute. Returns 4.
int tac5212_volume_seq(tac5212_write_t out[], int vol_db, int mute);

uint8_t tac5212_adc_code(int gain_db);
uint8_t tac5212_dac_code(int vol_db, int mute);

#endif
