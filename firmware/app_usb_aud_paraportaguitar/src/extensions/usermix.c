// paraPortaGuitar: lib_xua's sample hook (direct monitoring and the input meter), the codec state
// shared by the two threads on tile 1 that talk to the codec, and the USB streaming flag.
//
// Each tile has its own copy of these globals: the codec state and the mix live on tile 1 (audio
// hub and codec controller), the streaming flag is read on tile 0 next to lib_xua's endpoint 0.
#include <stdint.h>
#include "board.h"
#include "controls.h"

#if defined(__xcore__)
#include "swlock.h"
static swlock_t s_lock = SWLOCK_INITIAL_VALUE;
void codec_lock(void) { swlock_acquire(&s_lock); }
void codec_unlock(void) { swlock_release(&s_lock); }
#endif

static volatile int s_gain = GAIN_DEFAULT, s_vol = VOL_DEFAULT, s_mute = 1, s_ready = 0;
static volatile int s_monitor = 0;
static volatile uint32_t s_peak = 0;

void codec_state_set(int gain_db, int vol_db, int mute)
{
    s_gain = gain_db;
    s_vol = vol_db;
    s_mute = mute;
}

int codec_state_gain(void) { return s_gain; }
int codec_state_vol(void) { return s_vol; }
int codec_state_mute(void) { return s_mute; }
int codec_state_ready(void) { return s_ready; }
void codec_state_set_ready(int ready) { s_ready = ready; }
void usermix_set_monitor(int on) { s_monitor = on; }

unsigned usermix_take_peak(void)
{
    uint32_t p = s_peak;
    s_peak = 0;             /* a peak landing between these two lines is lost: harmless for a meter */
    return p;
}

/* lib_xua, once per frame in the audio hub thread (tile 1): sampsFromAudioToUsb[0] is the guitar
 * (I2S left slot from the codec), sampsFromUsbToAudio[0..1] go to the headphones. The guitar is
 * mixed in after the host's volume and before the codec's, so the VOLUME knob sets both. */
void UserBufferManagement(unsigned sampsFromUsbToAudio[], unsigned sampsFromAudioToUsb[])
{
    int32_t in = (int32_t) sampsFromAudioToUsb[0];
    uint32_t a = in < 0 ? (in == INT32_MIN ? 0x7FFFFFFFu : (uint32_t) -in) : (uint32_t) in;
    if (a > s_peak)
        s_peak = a;
    if (s_monitor)
    {
        sampsFromUsbToAudio[0] = (unsigned) ctl_mix((int32_t) sampsFromUsbToAudio[0], in, 1);
        sampsFromUsbToAudio[1] = (unsigned) ctl_mix((int32_t) sampsFromUsbToAudio[1], in, 1);
    }
}

#if defined(__xcore__)
/* lib_xua (endpoint 0, tile 0): the alternate settings of the audio interfaces, 0 = idle */
extern unsigned g_curStreamAlt_Out, g_curStreamAlt_In;

int usb_streaming(void)
{
    return g_curStreamAlt_Out != 0 || g_curStreamAlt_In != 0;
}
#endif
