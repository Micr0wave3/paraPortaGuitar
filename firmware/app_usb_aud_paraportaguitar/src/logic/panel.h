// The front panel: the two knobs on port 8D (turn and push), the eight LEDs, and when to save.
// One instance, called from board_ctrl.xc on tile 0 every millisecond. Plain C, host-tested;
// the prototypes use only plain types and arrays so XC can call them.
#ifndef PANEL_H
#define PANEL_H
#include <stdint.h>

// port 8D bits (XU316 pins 43, 47, 46, 50, 48, 51); pulled up, a closed contact reads 0
#define PANEL_GAIN_A    0
#define PANEL_GAIN_B    3
#define PANEL_GAIN_SW   4
#define PANEL_VOL_A     5
#define PANEL_VOL_B     6
#define PANEL_VOL_SW    7
#define PANEL_PUSH_MS   20u         // a push counts once it has read closed this long

#define PANEL_REC_SIZE  16          // = SETTINGS_SIZE (settings.h)

// what panel_tick() changed
#define PANEL_GAIN      1u
#define PANEL_VOL       2u          // volume or mute
#define PANEL_MON       4u

void panel_init(const uint8_t rec[PANEL_REC_SIZE], int have_rec, unsigned knob_bits);
unsigned panel_tick(unsigned knob_bits, unsigned now_ms);
int panel_gain(void);
int panel_vol(void);
int panel_mute(void);
int panel_monitor(void);
// LED expander pins P0-P7, 1 = lit: P0-P5 meter or knob value, P6 monitor, P7 USB streaming
unsigned panel_leds(uint32_t peak_abs, int streaming, unsigned now_ms);
// 1 when the settings record in rec should be written to flash now
int panel_save_due(unsigned now_ms, uint8_t rec[PANEL_REC_SIZE]);

#endif
