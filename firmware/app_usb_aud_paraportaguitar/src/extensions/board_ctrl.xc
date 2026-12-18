// paraPortaGuitar: the board controller on tile 0. Every millisecond it reads the two knobs
// (port 8D) and hands them to the front-panel logic (panel.c, host-tested); every 20 ms it
// updates the eight LEDs through the TCA6408A and saves the settings when they are due.
//
// A settings write (sector erase + page program, up to ~400 ms worst case) blocks the 1 ms tick;
// it only happens 2 s after the last turn, so at most a detent or two of a new turn is lost.

#include <xs1.h>
#include <platform.h>
#include <stdint.h>
#include <timer.h>
#include "i2c.h"
#include "board.h"
#include "panel.h"

#define TICK            (XS1_TIMER_KHZ)     /* 1 ms of the 100 MHz reference clock */
#define LED_EVERY_MS    (20)

/* Knobs: bit 0 X0D36 (pin 43), bits 3-7 X0D39-X0D43 (pins 47, 46, 50, 48, 51). Bits 1 and 2 are
 * the I2C pins, which belong to ports 1N / 1O (narrower ports take precedence on shared pins). */
on tile[0]: in port p_knobs = XS1_PORT_8D;

static void leds_write(client interface i2c_master_if i2c, unsigned lit)
{
    (void) i2c.write_reg(I2C_ADDR_TCA6408A, TCA_OUTPUT, (~lit) & 0xFF);
}

void board_ctrl_task(client interface i2c_master_if i2c, client interface codec_if i_codec)
{
    timer t;
    unsigned t_next, now_ms = 0, knobs, leds = 0x100, changed, lit;
    uint8_t rec[PANEL_REC_SIZE];
    int have;

    have = settings_read(rec);
    p_knobs :> knobs;
    panel_init(rec, have, knobs);

    /* LEDs off (outputs high) before the pins become outputs */
    (void) i2c.write_reg(I2C_ADDR_TCA6408A, TCA_OUTPUT, 0xFF);
    (void) i2c.write_reg(I2C_ADDR_TCA6408A, TCA_CONFIG, 0x00);

    i_codec.set_gain(panel_gain());
    i_codec.set_monitor(panel_monitor());
    i_codec.set_volume(panel_vol(), panel_mute());

    t :> t_next;
    while (1)
    {
        select
        {
            case t when timerafter(t_next) :> void:
                t_next += TICK;
                now_ms++;
                p_knobs :> knobs;
                changed = panel_tick(knobs, now_ms);
                if (changed & PANEL_GAIN)
                    i_codec.set_gain(panel_gain());
                if (changed & PANEL_VOL)
                    i_codec.set_volume(panel_vol(), panel_mute());
                if (changed & PANEL_MON)
                    i_codec.set_monitor(panel_monitor());
                if ((now_ms % LED_EVERY_MS) == 0)
                {
                    lit = panel_leds(i_codec.get_peak(), usb_streaming(), now_ms);
                    if (lit != leds)
                    {
                        leds = lit;
                        leds_write(i2c, lit);
                    }
                    if (panel_save_due(now_ms, rec))
                    {
                        (void) settings_write(rec);
                        t :> t_next;                /* don't try to catch up the missed ticks */
                        t_next += TICK;
                    }
                }
                break;
        }
    }
}
