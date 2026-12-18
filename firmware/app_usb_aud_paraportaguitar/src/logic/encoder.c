#include "encoder.h"

// quarter-step direction for prev -> cur; 0 for no change or an impossible jump (both bits)
static const signed char QUARTER[4][4] = {
    /* from 00 */ {0, -1, +1, 0},
    /* from 01 */ {+1, 0, 0, -1},
    /* from 10 */ {-1, 0, 0, +1},
    /* from 11 */ {0, +1, -1, 0},
};

void enc_init(enc_t *e, unsigned ab)
{
    e->state = (unsigned char)(ab & 3);
    e->acc = 0;
}

int enc_step(enc_t *e, unsigned ab)
{
    ab &= 3;
    if (ab == e->state)
        return 0;
    e->acc += QUARTER[e->state][ab];
    e->state = (unsigned char)ab;
    if (ab == 0 || ab == 3) {           // a rest position: count a detent only for two quarters one way
        int acc = e->acc;
        e->acc = 0;
        if (acc >= 2)
            return 1;
        if (acc <= -2)
            return -1;
    }
    return 0;
}
