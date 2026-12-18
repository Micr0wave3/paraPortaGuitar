// Quadrature decoder for the Alps EC11E18244A5 (18 pulses, 36 detents): one detent is half a
// quadrature cycle, resting at AB = 11 or 00. Plain C, host-tested.
#ifndef ENCODER_H
#define ENCODER_H

typedef struct {
    unsigned char state;    // last AB, (A << 1) | B
    signed char acc;        // quarter steps since the last rest position
} enc_t;

void enc_init(enc_t *e, unsigned ab);
// Feed the current AB (sampled at 1 kHz or faster). Returns +1 (clockwise: A leads), -1, or 0.
int enc_step(enc_t *e, unsigned ab);

#endif
