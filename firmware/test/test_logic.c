// Host tests for the board-control logic: encoder decoding, knob behaviour, LED frames, settings
// record and oscillator plan. Build and run with run_tests.sh.
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "encoder.h"
#include "controls.h"
#include "meter.h"
#include "settings.h"
#include "osc.h"
#include "panel.h"

static int fails, checks;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)
#define EQ(a, b) do { long _a = (long)(a), _b = (long)(b); checks++; \
    if (_a != _b) { fails++; printf("FAIL %s:%d: %s = %ld, want %ld\n", __FILE__, __LINE__, #a, _a, _b); } } while (0)

// AB as (A << 1) | B. Clockwise: A changes first. 36 detents, rest at 11 and 00.
static const unsigned CW[] = {3, 1, 0, 2, 3, 1, 0, 2, 3};

static int feed(enc_t *e, const unsigned *seq, int n)
{
    int sum = 0;
    for (int i = 0; i < n; i++)
        sum += enc_step(e, seq[i]);
    return sum;
}

static void test_encoder(void)
{
    enc_t e;
    enc_init(&e, 3);
    unsigned one[] = {1, 0};
    EQ(feed(&e, one, 2), 1);                       // one detent clockwise: 11 -> 01 -> 00
    unsigned two[] = {2, 3};
    EQ(feed(&e, two, 2), 1);                       // next detent: 00 -> 10 -> 11
    enc_init(&e, 3);
    EQ(feed(&e, CW + 1, 8), 4);                    // two full cycles = 4 detents
    enc_init(&e, 3);
    unsigned ccw[] = {2, 0, 1, 3, 2, 0};
    EQ(feed(&e, ccw, 6), -3);                      // counter-clockwise
    enc_init(&e, 3);
    unsigned bounce[] = {1, 3, 1, 3, 1, 3};
    EQ(feed(&e, bounce, 6), 0);                    // contact bounce on A at rest: nothing
    enc_init(&e, 3);
    unsigned bounce2[] = {1, 0, 1, 0, 1, 0};
    EQ(feed(&e, bounce2, 6), 1);                   // bounce on B at the end of a detent: one step
    enc_init(&e, 3);
    unsigned invalid[] = {0, 3, 0, 3};
    EQ(feed(&e, invalid, 4), 0);                   // both bits change at once: not counted
    enc_init(&e, 3);
    unsigned same[] = {3, 3, 3};
    EQ(feed(&e, same, 3), 0);
    enc_init(&e, 3);
    unsigned halfback[] = {1, 3};
    EQ(feed(&e, halfback, 2), 0);                  // half a detent and back
}

static void test_controls(void)
{
    ctl_t c;
    ctl_init(&c);
    EQ(c.gain_db, 12);
    EQ(c.vol_db, -20);
    EQ(c.monitor, 0);
    EQ(c.mute, 0);
    ctl_turn(&c, KNOB_GAIN, 50, 1000);
    EQ(c.gain_db, 40);                             // clamps high
    ctl_turn(&c, KNOB_GAIN, -100, 3000);
    EQ(c.gain_db, 0);                              // clamps low
    ctl_turn(&c, KNOB_GAIN, 1, 5000);
    ctl_turn(&c, KNOB_GAIN, 1, 5010);
    ctl_turn(&c, KNOB_GAIN, 1, 5020);
    ctl_turn(&c, KNOB_GAIN, 1, 5030);
    EQ(c.gain_db, 4);                              // gain never accelerates
    ctl_init(&c);
    ctl_turn(&c, KNOB_VOL, 1, 1000);
    ctl_turn(&c, KNOB_VOL, 1, 1100);
    EQ(c.vol_db, -18);                             // slow turns: 1 dB a detent
    ctl_turn(&c, KNOB_VOL, -1, 2000);
    ctl_turn(&c, KNOB_VOL, -1, 2020);
    ctl_turn(&c, KNOB_VOL, -1, 2040);
    EQ(c.vol_db, -24);                             // -1, -1, then the third fast detent counts 4
    ctl_turn(&c, KNOB_VOL, 100, 2060);
    EQ(c.vol_db, 0);                               // clamps at 0 dB
    ctl_turn(&c, KNOB_VOL, -400, 4000);
    EQ(c.vol_db, -80);                             // and at -80 dB
    ctl_push(&c, KNOB_VOL);
    EQ(c.mute, 1);
    ctl_push(&c, KNOB_VOL);
    EQ(c.mute, 0);
    ctl_push(&c, KNOB_VOL);
    ctl_turn(&c, KNOB_VOL, 1, 6000);
    EQ(c.mute, 0);                                 // turning the volume unmutes
    ctl_push(&c, KNOB_GAIN);
    EQ(c.monitor, 1);
    ctl_push(&c, KNOB_GAIN);
    EQ(c.monitor, 0);
}

static void test_save_timing(void)
{
    ctl_t c;
    ctl_init(&c);
    EQ(ctl_save_due(&c, 100000), 0);               // nothing changed
    ctl_turn(&c, KNOB_GAIN, 3, 1000);
    EQ(ctl_save_due(&c, 2500), 0);                 // 1.5 s after the change
    ctl_turn(&c, KNOB_GAIN, 1, 2500);
    EQ(ctl_save_due(&c, 4000), 0);                 // the last change restarts the 2 s
    EQ(ctl_save_due(&c, 4500), 1);
    ctl_saved(&c);
    EQ(ctl_save_due(&c, 9000), 0);                 // saved: nothing more
    ctl_turn(&c, KNOB_GAIN, 1, 10000);
    ctl_turn(&c, KNOB_GAIN, -1, 10100);
    EQ(ctl_save_due(&c, 13000), 0);                // changed and back: no flash write
    ctl_push(&c, KNOB_GAIN);
    EQ(ctl_save_due(&c, 20000), 0);                // monitor is not saved
    ctl_turn(&c, KNOB_VOL, -2, 0xFFFFFF00u);
    EQ(ctl_save_due(&c, 0x00000700u), 1);          // millisecond counter wraps
}

static void test_mix(void)
{
    EQ(ctl_mix(1000, 500, 0), 1000);
    EQ(ctl_mix(1000, 500, 1), 1500);
    EQ(ctl_mix(0x7FFFFF00, 0x7FFFFF00, 1), 0x7FFFFFFF);          // saturates
    EQ(ctl_mix(-0x7FFFFF00, -0x7FFFFF00, 1), -0x7FFFFFFF - 1);
}

static void test_meter(void)
{
    meter_t m;
    meter_init(&m);
    EQ(meter_leds(&m, -32768, 0), 0);              // silence (unplugged guitar)
    EQ(meter_leds(&m, -40 * 256, 10), 0);
    EQ(meter_leds(&m, -36 * 256, 20), 0x01);
    meter_init(&m);
    EQ(meter_leds(&m, -20 * 256, 0), 0x03);
    meter_init(&m);
    EQ(meter_leds(&m, -18 * 256, 0), 0x07);
    meter_init(&m);
    EQ(meter_leds(&m, -1 * 256, 0), 0x3F);         // clip LED at -1 dBFS
    EQ(meter_leds(&m, -60 * 256, 500), 0x3F);      // peak held for 1 s
    EQ(meter_leds(&m, -60 * 256, 999), 0x3F);
    EQ(meter_leds(&m, -60 * 256, 1001), 0);        // then released
    EQ(meter_leds(&m, -10 * 256, 1100), 0x0F);
    EQ(meter_leds(&m, -5 * 256, 1200), 0x1F);      // a higher peak replaces the hold at once
    EQ(knob_leds(0, 0, 40), 0x00);
    EQ(knob_leds(1, 0, 40), 0x01);
    EQ(knob_leds(20, 0, 40), 0x07);
    EQ(knob_leds(40, 0, 40), 0x3F);
    EQ(knob_leds(-80, -80, 0), 0x00);
    EQ(knob_leds(0, -80, 0), 0x3F);
    // dBFS from a 32-bit sample, Q8, within half a dB
    int full = meter_dbfs_q8(0x7FFFFFFFu);
    CHECK(full > -128 && full <= 0);
    int half = meter_dbfs_q8(0x40000000u);
    CHECK(half > -6 * 256 - 128 && half < -6 * 256 + 128);
    int low = meter_dbfs_q8(0x00080000u);                   // 2^19 / 2^31 = -72.2 dB
    CHECK(low > (int)(-72.25 * 256) - 128 && low < (int)(-72.25 * 256) + 128);
    EQ(meter_dbfs_q8(0), -32768);
}

static void test_leds_compose(void)
{
    ctl_t c;
    ctl_init(&c);
    EQ(leds_compose(&c, 0x07, 0, 100), 0x07);              // meter only
    EQ(leds_compose(&c, 0x07, 1, 100), 0x87);              // USB streaming LED (bit 7)
    ctl_push(&c, KNOB_GAIN);
    EQ(leds_compose(&c, 0x00, 0, 100) & 0x40, 0x40);       // monitor LED (bit 6)
    ctl_turn(&c, KNOB_GAIN, 8, 1000);                      // gain 20: knob display
    EQ(leds_compose(&c, 0x01, 0, 1200) & 0x3F, knob_leds(20, 0, 40));
    EQ(leds_compose(&c, 0x01, 0, 2499) & 0x3F, knob_leds(20, 0, 40));
    EQ(leds_compose(&c, 0x01, 0, 2501) & 0x3F, 0x01);      // 1.5 s later: back to the meter
    ctl_turn(&c, KNOB_VOL, -10, 3000);                     // volume display, muted shows nothing
    EQ(leds_compose(&c, 0, 0, 3100) & 0x3F, knob_leds(-30, -80, 0));
    ctl_push(&c, KNOB_VOL);
    EQ(leds_compose(&c, 0, 0, 3200) & 0x3F, 0);
}

static void test_settings(void)
{
    ctl_t a, b;
    uint8_t rec[16];
    ctl_init(&a);
    a.gain_db = 33;
    a.vol_db = -47;
    EQ(settings_pack(&a, rec), 16);
    ctl_init(&b);
    EQ(settings_unpack(&b, rec), 1);
    EQ(b.gain_db, 33);
    EQ(b.vol_db, -47);
    rec[3] ^= 1;
    EQ(settings_unpack(&b, rec), 0);                       // bad CRC: defaults
    EQ(b.gain_db, 12);
    EQ(b.vol_db, -20);
    memset(rec, 0xFF, sizeof rec);
    EQ(settings_unpack(&b, rec), 0);                       // blank flash: defaults
    EQ(b.gain_db, 12);
    a.gain_db = 33;
    settings_pack(&a, rec);
    rec[2] = 9;                                            // unknown version
    EQ(settings_unpack(&b, rec), 0);
    ctl_init(&a);
    settings_pack(&a, rec);
    rec[3] = 99;                                           // out-of-range value with a good CRC
    rec[15] = settings_crc8(rec, 15);
    EQ(settings_unpack(&b, rec), 0);
    EQ(b.gain_db, 12);
    EQ(settings_crc8((const uint8_t *)"123456789", 9), 0xF4);   // CRC-8/SMBUS check value
}

static void test_osc(void)
{
    static const unsigned rates[] = {44100, 48000, 88200, 96000, 176400, 192000, 0, 22050, 12345, 352800};
    for (unsigned i = 0; i < sizeof rates / sizeof rates[0]; i++) {
        unsigned e48 = 9, e44 = 9;
        int off_first = 0;
        osc_plan(rates[i], &e48, &e44, &off_first);
        CHECK(!(e48 && e44));                              // never both on
        CHECK(e48 || e44);                                 // one always runs
        EQ(off_first, 1);                                  // break before make
    }
    unsigned e48, e44;
    int off;
    osc_plan(44100, &e48, &e44, &off);
    EQ(e44, 1);
    osc_plan(88200, &e48, &e44, &off);
    EQ(e44, 1);
    osc_plan(48000, &e48, &e44, &off);
    EQ(e48, 1);
    osc_plan(96000, &e48, &e44, &off);
    EQ(e48, 1);
    osc_plan(0, &e48, &e44, &off);
    EQ(e48, 1);                                            // unknown rate: 48 kHz family
}

// Port 8D as the XU316 reads it: bit 0 GAIN A, 3 GAIN B, 4 GAIN push, 5 VOL A, 6 VOL B, 7 VOL push;
// pulled up, so idle reads all ones.
#define IDLE 0xFFu
static unsigned knobs(unsigned ga, unsigned gb, unsigned gsw, unsigned va, unsigned vb, unsigned vsw)
{
    unsigned v = IDLE & ~(1u << 0 | 1u << 3 | 1u << 4 | 1u << 5 | 1u << 6 | 1u << 7);
    return v | ga << 0 | gb << 3 | gsw << 4 | va << 5 | vb << 6 | vsw << 7;
}

static void test_panel(void)
{
    uint8_t rec[PANEL_REC_SIZE];
    unsigned t = 0, ch;
    panel_init(rec, 0, IDLE);                              // no record: defaults, mute and monitor off
    EQ(panel_gain(), 12);
    EQ(panel_vol(), -20);
    EQ(panel_mute(), 0);
    EQ(panel_monitor(), 0);
    ctl_t c;
    ctl_init(&c);
    c.gain_db = 30;
    c.vol_db = -10;
    settings_pack(&c, rec);
    panel_init(rec, 1, IDLE);
    EQ(panel_gain(), 30);
    EQ(panel_vol(), -10);
    // one GAIN detent clockwise: A falls first (11 -> 01 -> 00)
    EQ(panel_tick(knobs(0, 1, 1, 1, 1, 1), ++t), 0);
    ch = panel_tick(knobs(0, 0, 1, 1, 1, 1), ++t);
    EQ(ch, PANEL_GAIN);
    EQ(panel_gain(), 31);
    // one VOLUME detent counter-clockwise from rest at 11: B falls first
    panel_tick(knobs(0, 0, 1, 1, 0, 1), ++t);
    ch = panel_tick(knobs(0, 0, 1, 0, 0, 1), ++t);
    EQ(ch, PANEL_VOL);
    EQ(panel_vol(), -11);
    // VOLUME push: a 5 ms glitch does nothing, 25 ms held toggles mute once
    unsigned i, changes = 0;
    for (i = 0; i < 5; i++)
        changes |= panel_tick(knobs(0, 0, 1, 0, 0, 0), ++t);
    for (i = 0; i < 30; i++)
        changes |= panel_tick(knobs(0, 0, 1, 0, 0, 1), ++t);
    EQ(changes, 0);
    EQ(panel_mute(), 0);
    for (i = 0; i < 200; i++)
        changes |= panel_tick(knobs(0, 0, 1, 0, 0, 0), ++t);
    EQ(changes, PANEL_VOL);
    EQ(panel_mute(), 1);
    for (i = 0; i < 30; i++)
        panel_tick(knobs(0, 0, 1, 0, 0, 1), ++t);
    for (i = 0; i < 30; i++)
        panel_tick(knobs(0, 0, 1, 0, 0, 0), ++t);
    EQ(panel_mute(), 0);                                   // second press: unmuted
    for (i = 0; i < 30; i++)
        panel_tick(knobs(0, 0, 1, 0, 0, 1), ++t);
    changes = 0;
    for (i = 0; i < 30; i++)
        changes |= panel_tick(knobs(0, 0, 0, 0, 0, 1), ++t);   // GAIN push: monitor
    EQ(changes, PANEL_MON);
    EQ(panel_monitor(), 1);
    // LEDs: lit bits; monitor (bit 6) and streaming (bit 7); a turn shows the knob for 1.5 s
    unsigned l = panel_leds(0x7FFFFFFFu, 1, t + 2000);
    EQ(l, 0xFF);
    EQ(panel_leds(0, 0, t + 4000), 0x40);                  // peak hold over, only the monitor LED
    // settings saved 2 s after the last turn, monitor and mute not part of it
    unsigned last_turn = 4;
    uint8_t out[PANEL_REC_SIZE];
    EQ(panel_save_due(last_turn + 1000, out), 0);
    EQ(panel_save_due(last_turn + 2100, out), 1);
    ctl_init(&c);
    EQ(settings_unpack(&c, out), 1);
    EQ(c.gain_db, 31);
    EQ(c.vol_db, -11);
    EQ(panel_save_due(last_turn + 9000, out), 0);
}

int main(void)
{
    test_encoder();
    test_controls();
    test_save_timing();
    test_mix();
    test_meter();
    test_leds_compose();
    test_settings();
    test_osc();
    test_panel();
    printf("%d/%d checks passed\n", checks - fails, checks);
    return fails ? 1 : 0;
}
