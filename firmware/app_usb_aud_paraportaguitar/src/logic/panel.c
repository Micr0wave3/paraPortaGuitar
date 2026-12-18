#include "panel.h"
#include "controls.h"
#include "encoder.h"
#include "meter.h"
#include "settings.h"

typedef char rec_size_matches[(PANEL_REC_SIZE == SETTINGS_SIZE) ? 1 : -1];

typedef struct {
    unsigned closed_ms;     // how long the contact has read closed
    int fired;              // this push has been counted
} push_t;

static ctl_t s_ctl;
static meter_t s_meter;
static enc_t s_enc[2];
static push_t s_push[2];

static unsigned bit(unsigned v, int b)
{
    return (v >> b) & 1u;
}

static unsigned ab(unsigned v, int a, int b)
{
    return (bit(v, a) << 1) | bit(v, b);
}

void panel_init(const uint8_t rec[PANEL_REC_SIZE], int have_rec, unsigned knob_bits)
{
    ctl_init(&s_ctl);
    if (have_rec)
        settings_unpack(&s_ctl, rec);
    meter_init(&s_meter);
    enc_init(&s_enc[KNOB_GAIN], ab(knob_bits, PANEL_GAIN_A, PANEL_GAIN_B));
    enc_init(&s_enc[KNOB_VOL], ab(knob_bits, PANEL_VOL_A, PANEL_VOL_B));
    s_push[0].closed_ms = s_push[1].closed_ms = 0;
    s_push[0].fired = s_push[1].fired = 1;      // a knob held down at power-up does nothing
}

static int pushed(push_t *p, unsigned closed)
{
    if (!closed) {
        p->closed_ms = 0;
        p->fired = 0;
        return 0;
    }
    if (p->closed_ms < PANEL_PUSH_MS)
        p->closed_ms++;
    if (p->closed_ms >= PANEL_PUSH_MS && !p->fired) {
        p->fired = 1;
        return 1;
    }
    return 0;
}

unsigned panel_tick(unsigned v, unsigned now_ms)
{
    unsigned changed = 0;
    int g = enc_step(&s_enc[KNOB_GAIN], ab(v, PANEL_GAIN_A, PANEL_GAIN_B));
    int u = enc_step(&s_enc[KNOB_VOL], ab(v, PANEL_VOL_A, PANEL_VOL_B));
    if (g) {
        int before = s_ctl.gain_db;
        ctl_turn(&s_ctl, KNOB_GAIN, g, now_ms);
        if (s_ctl.gain_db != before)
            changed |= PANEL_GAIN;
    }
    if (u) {
        int before = s_ctl.vol_db, mute = s_ctl.mute;
        ctl_turn(&s_ctl, KNOB_VOL, u, now_ms);
        if (s_ctl.vol_db != before || s_ctl.mute != mute)
            changed |= PANEL_VOL;
    }
    if (pushed(&s_push[KNOB_GAIN], !bit(v, PANEL_GAIN_SW))) {
        ctl_push(&s_ctl, KNOB_GAIN);
        changed |= PANEL_MON;
    }
    if (pushed(&s_push[KNOB_VOL], !bit(v, PANEL_VOL_SW))) {
        ctl_push(&s_ctl, KNOB_VOL);
        changed |= PANEL_VOL;
    }
    return changed;
}

int panel_gain(void) { return s_ctl.gain_db; }
int panel_vol(void) { return s_ctl.vol_db; }
int panel_mute(void) { return s_ctl.mute; }
int panel_monitor(void) { return s_ctl.monitor; }

unsigned panel_leds(uint32_t peak_abs, int streaming, unsigned now_ms)
{
    unsigned bars = meter_leds(&s_meter, meter_dbfs_q8(peak_abs), now_ms);
    return leds_compose(&s_ctl, bars, streaming, now_ms);
}

int panel_save_due(unsigned now_ms, uint8_t rec[PANEL_REC_SIZE])
{
    if (!ctl_save_due(&s_ctl, now_ms))
        return 0;
    settings_pack(&s_ctl, rec);
    ctl_saved(&s_ctl);
    return 1;
}
