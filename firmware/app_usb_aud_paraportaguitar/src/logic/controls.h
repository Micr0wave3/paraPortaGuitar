// Knob behaviour: GAIN 0..+40 dB (push: direct monitoring), VOLUME -80..0 dB (push: mute),
// knob display window, when to save, the direct-monitor mix and the LED frame. Plain C, host-tested.
#ifndef CONTROLS_H
#define CONTROLS_H
#include <stdint.h>

#define GAIN_MIN 0
#define GAIN_MAX 40
#define GAIN_DEFAULT 12
#define VOL_MIN (-80)
#define VOL_MAX 0
#define VOL_DEFAULT (-20)
#define KNOB_SHOW_MS 1500u      // LEDs show the knob's value this long after a turn
#define SAVE_DELAY_MS 2000u     // settings go to flash this long after the last change
#define ACCEL_WINDOW_MS 40u     // volume: a detent within 40 ms of the previous one...
#define ACCEL_AFTER 3           // ...from the third such detent on...
#define ACCEL_FACTOR 4          // ...counts 4 dB

typedef enum { KNOB_GAIN = 0, KNOB_VOL = 1, KNOB_NONE = 2 } knob_t;

typedef struct {
    int gain_db;
    int vol_db;
    int monitor;
    int mute;
    unsigned last_ms[2];
    int burst[2];
    knob_t shown;
    unsigned shown_ms;
    int dirty;
    unsigned changed_ms;
    int saved_gain, saved_vol;
} ctl_t;

void ctl_init(ctl_t *c);
void ctl_turn(ctl_t *c, knob_t k, int steps, unsigned now_ms);
void ctl_push(ctl_t *c, knob_t k);
// 1 when gain or volume differ from what was saved and the last change is SAVE_DELAY_MS old
int ctl_save_due(ctl_t *c, unsigned now_ms);
void ctl_saved(ctl_t *c);
// the knob whose value the LEDs show now, or KNOB_NONE
knob_t ctl_shown(const ctl_t *c, unsigned now_ms);
// headphone sample: USB playback plus, with monitoring on, the input; saturating
int32_t ctl_mix(int32_t usb, int32_t input, int monitor);
// LED port: bits 0-5 meter (or the knob value), bit 6 monitor, bit 7 USB streaming; 1 = lit
unsigned leds_compose(const ctl_t *c, unsigned meter_bits, int streaming, unsigned now_ms);

#endif
