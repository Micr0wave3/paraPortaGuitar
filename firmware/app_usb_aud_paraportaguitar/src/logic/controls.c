#include "controls.h"
#include "meter.h"

static int clamp(int v, int lo, int hi)
{
    return v < lo ? lo : (v > hi ? hi : v);
}

void ctl_init(ctl_t *c)
{
    c->gain_db = GAIN_DEFAULT;
    c->vol_db = VOL_DEFAULT;
    c->monitor = 0;
    c->mute = 0;
    c->last_ms[0] = c->last_ms[1] = 0;
    c->burst[0] = c->burst[1] = 0;
    c->shown = KNOB_NONE;
    c->shown_ms = 0;
    c->dirty = 0;
    c->changed_ms = 0;
    c->saved_gain = GAIN_DEFAULT;
    c->saved_vol = VOL_DEFAULT;
}

void ctl_turn(ctl_t *c, knob_t k, int steps, unsigned now_ms)
{
    if (k != KNOB_GAIN && k != KNOB_VOL)
        return;
    if (c->burst[k] > 0 && (unsigned)(now_ms - c->last_ms[k]) < ACCEL_WINDOW_MS)
        c->burst[k]++;
    else
        c->burst[k] = 1;
    c->last_ms[k] = now_ms;
    if (k == KNOB_GAIN) {
        c->gain_db = clamp(c->gain_db + steps, GAIN_MIN, GAIN_MAX);
    } else {
        int mult = c->burst[k] >= ACCEL_AFTER ? ACCEL_FACTOR : 1;
        c->vol_db = clamp(c->vol_db + steps * mult, VOL_MIN, VOL_MAX);
        c->mute = 0;
    }
    c->shown = k;
    c->shown_ms = now_ms;
    c->dirty = 1;
    c->changed_ms = now_ms;
}

void ctl_push(ctl_t *c, knob_t k)
{
    if (k == KNOB_GAIN)
        c->monitor = !c->monitor;
    else if (k == KNOB_VOL)
        c->mute = !c->mute;
}

int ctl_save_due(ctl_t *c, unsigned now_ms)
{
    if (!c->dirty || (unsigned)(now_ms - c->changed_ms) < SAVE_DELAY_MS)
        return 0;
    c->dirty = 0;
    return c->gain_db != c->saved_gain || c->vol_db != c->saved_vol;
}

void ctl_saved(ctl_t *c)
{
    c->saved_gain = c->gain_db;
    c->saved_vol = c->vol_db;
    c->dirty = 0;
}

knob_t ctl_shown(const ctl_t *c, unsigned now_ms)
{
    if (c->shown != KNOB_NONE && (unsigned)(now_ms - c->shown_ms) < KNOB_SHOW_MS)
        return c->shown;
    return KNOB_NONE;
}

int32_t ctl_mix(int32_t usb, int32_t input, int monitor)
{
    if (!monitor)
        return usb;
    int64_t s = (int64_t)usb + input;
    if (s > INT32_MAX)
        return INT32_MAX;
    if (s < INT32_MIN)
        return INT32_MIN;
    return (int32_t)s;
}

unsigned leds_compose(const ctl_t *c, unsigned meter_bits, int streaming, unsigned now_ms)
{
    unsigned bar = meter_bits & 0x3F;
    knob_t k = ctl_shown(c, now_ms);
    if (k == KNOB_GAIN)
        bar = knob_leds(c->gain_db, GAIN_MIN, GAIN_MAX);
    else if (k == KNOB_VOL)
        bar = c->mute ? 0 : knob_leds(c->vol_db, VOL_MIN, VOL_MAX);
    return bar | (c->monitor ? 0x40u : 0) | (streaming ? 0x80u : 0);
}
