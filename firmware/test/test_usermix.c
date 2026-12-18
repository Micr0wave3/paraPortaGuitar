// Host test for the sample hook (usermix.c): meter peak and direct monitoring.
#include <stdio.h>
#include <stdint.h>
#include "board.h"

void UserBufferManagement(unsigned sampsFromUsbToAudio[], unsigned sampsFromAudioToUsb[]);

static int fails, checks;
#define EQ(a, b) do { long long _a = (long long)(a), _b = (long long)(b); checks++; \
    if (_a != _b) { fails++; printf("FAIL %s:%d: %s = %lld, want %lld\n", __FILE__, __LINE__, #a, _a, _b); } } while (0)

static void frame(int32_t l, int32_t r, int32_t in, int32_t *ol, int32_t *or_)
{
    unsigned out[2] = {(unsigned) l, (unsigned) r}, inp[2] = {(unsigned) in, 0};
    UserBufferManagement(out, inp);
    *ol = (int32_t) out[0];
    *or_ = (int32_t) out[1];
}

int main(void)
{
    int32_t l, r;
    EQ(usermix_take_peak(), 0);
    frame(100, -100, -5000, &l, &r);
    EQ(l, 100);                                    // monitor off: playback untouched
    EQ(r, -100);
    frame(0, 0, 3000, &l, &r);
    EQ(usermix_take_peak(), 5000);                 // largest |input| since the last read
    EQ(usermix_take_peak(), 0);                    // and reset by reading
    frame(0, 0, INT32_MIN, &l, &r);
    EQ(usermix_take_peak(), 0x7FFFFFFF);           // -full scale doesn't overflow
    usermix_set_monitor(1);
    frame(100, -100, 50, &l, &r);
    EQ(l, 150);                                    // guitar into both ears
    EQ(r, -50);
    frame(0x7FFFFFF0, 0, 0x100, &l, &r);
    EQ(l, 0x7FFFFFFF);                             // saturates
    usermix_set_monitor(0);
    frame(7, 7, 1000, &l, &r);
    EQ(l, 7);
    EQ(codec_state_mute(), 1);                     // the codec starts muted until the panel speaks
    EQ(codec_state_ready(), 0);
    printf("%d/%d sample hook checks passed\n", checks - fails, checks);
    return fails ? 1 : 0;
}
