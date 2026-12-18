// paraPortaGuitar: oscillator selection, TAC5212 control and the codec controller task.
//
// Clocking: two oscillators, X1 24.576 MHz (48 kHz family) and X2 22.5792 MHz (44.1 kHz family),
// with their outputs joined through 33 ohm resistors onto MCLK_X, which feeds both XU316 tiles
// (X0D11 for the USB feedback count, X1D11 for the I2S clock block). Only one may run: each
// change switches the running one off before the other is switched on (osc.c). The XU316 is
// I2S master; the TAC5212 has no MCLK pin and locks its PLL to BCLK, detecting the rate itself.
//
// lib_xua calls AudioHwInit() once and AudioHwConfig() on every rate change, from the audio
// thread on tile 1. codec_ctrl_task() (also tile 1) takes gain, volume and monitor from the
// board controller on tile 0. Both use the codec's I2C client under codec_lock() (usermix.c).
// Register sequences: tac5212.c (host-tested).

#include <xs1.h>
#include <platform.h>
#include <stdint.h>
#include <stddef.h>
#include <timer.h>
#include "xua.h"
#include "i2c.h"
#include "board.h"
#include "tac5212.h"
#include "osc.h"

/* ---------------------------------------------------------------- board I/O */
/* Tile 1. 100k pull-downs keep both oscillators off until the firmware drives these. */
on tile[1]: out port p_osc_en_48 = XS1_PORT_1G;    /* X1D22, pin 39: X1 24.576 MHz enable */
on tile[1]: out port p_osc_en_44 = XS1_PORT_1F;    /* X1D13, pin 32: X2 22.5792 MHz enable */

/* Tile 0. 4.7k pull-ups to +1V8_D. */
on tile[0]: port p_i2c_scl = XS1_PORT_1N;          /* X0D37, pin 44 */
on tile[0]: port p_i2c_sda = XS1_PORT_1O;          /* X0D38, pin 45 */

/* Set on tile 1 from xua_conf_tasks.h; the I2C master runs on tile 0 */
unsafe client interface i2c_master_if i_i2c_client;

void board_i2c_master(server interface i2c_master_if i2c[2])
{
    i2c_master(i2c, 2, p_i2c_scl, p_i2c_sda, 100);
}

/* ---------------------------------------------------------------- codec writes (hold codec_lock) */
static unsigned s_i2c_errors = 0;

static void tac_send(tac5212_write_t w[], int n)
{
    i2c_regop_res_t res;
    for (int i = 0; i < n; i++)
    {
        unsafe
        {
            res = ((client interface i2c_master_if) i_i2c_client).write_reg(I2C_ADDR_TAC5212, w[i].reg, w[i].val);
        }
        if (res != I2C_REGOP_SUCCESS)
            s_i2c_errors++;
        if (w[i].delay_ms)
            delay_milliseconds(w[i].delay_ms);
    }
}

static void tac_volume(int vol_db, int mute)
{
    tac5212_write_t w[4];
    int n;
    n = tac5212_volume_seq(w, vol_db, mute);
    tac_send(w, n);
}

/* ---------------------------------------------------------------- oscillators (audio thread only) */
static int s_osc = -1;                              /* 0 = X1 (48 kHz family), 1 = X2 (44.1 kHz) */

static void osc_select(unsigned rate)
{
    unsigned en48, en44;
    int off_first, want;
    osc_plan(rate, en48, en44, off_first);
    want = en44 ? 1 : 0;
    if (want == s_osc)
        return;
    if (off_first)
    {
        p_osc_en_48 <: 0;                           /* break before make: the outputs share MCLK_X */
        p_osc_en_44 <: 0;
        delay_microseconds(100);
    }
    p_osc_en_48 <: en48;
    p_osc_en_44 <: en44;
    s_osc = want;
    delay_milliseconds(OSC_START_MS);
}

/* ---------------------------------------------------------------- lib_xua callbacks */
void AudioHwInit()
{
    tac5212_write_t w[TAC5212_INIT_MAX];
    int n;

    unsafe
    {
        while (!(unsigned) i_i2c_client);           /* wait for the I2C client from xua_conf_tasks.h */
    }
    osc_select(DEFAULT_FREQ);
    codec_lock();
    /* muted until the board controller has sent the saved volume (codec_state starts muted) */
    n = tac5212_init_seq(w, codec_state_gain(), codec_state_vol(), codec_state_mute());
    tac_send(w, n);
    codec_state_set_ready(1);
    codec_unlock();
}

/* Before AudioHwConfig() on every rate change: mute so the clock change makes no noise */
void AudioHwConfig_Mute()
{
    codec_lock();
    if (codec_state_ready())
        tac_volume(0, 1);
    codec_unlock();
}

void AudioHwConfig(unsigned samFreq, unsigned mClk, unsigned dsdMode, unsigned sampRes_DAC, unsigned sampRes_ADC)
{
    osc_select(samFreq);            /* the TAC5212 follows BCLK and re-detects the rate itself */
    (void) mClk;
    (void) dsdMode;
    (void) sampRes_DAC;             /* the I2S slots are always 32 bits */
    (void) sampRes_ADC;
}

/* After AudioHwConfig(): back to the knob's volume (the codec ramps it) */
void AudioHwConfig_UnMute()
{
    codec_lock();
    if (codec_state_ready())
        tac_volume(codec_state_vol(), codec_state_mute());
    codec_unlock();
}

/* ---------------------------------------------------------------- codec controller (tile 1) */
void codec_ctrl_task(server interface codec_if i_codec)
{
    tac5212_write_t w[1];
    int n;

    while (1)
    {
        select
        {
            case i_codec.set_gain(int gain_db):
                codec_lock();
                codec_state_set(gain_db, codec_state_vol(), codec_state_mute());
                if (codec_state_ready())
                {
                    n = tac5212_gain_seq(w, gain_db);
                    tac_send(w, n);
                }
                codec_unlock();
                break;

            case i_codec.set_volume(int vol_db, int mute):
                codec_lock();
                codec_state_set(codec_state_gain(), vol_db, mute);
                if (codec_state_ready())
                    tac_volume(vol_db, mute);
                codec_unlock();
                break;

            case i_codec.set_monitor(int on):
                usermix_set_monitor(on);
                break;

            case i_codec.get_peak(void) -> unsigned peak:
                peak = usermix_take_peak();
                break;
        }
    }
}
