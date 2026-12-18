#include <string.h>
#include "settings.h"

uint8_t settings_crc8(const uint8_t *p, int n)
{
    uint8_t crc = 0;
    for (int i = 0; i < n; i++) {
        crc ^= p[i];
        for (int b = 0; b < 8; b++)
            crc = (uint8_t)((crc & 0x80) ? (crc << 1) ^ 0x07 : crc << 1);
    }
    return crc;
}

int settings_pack(const ctl_t *c, uint8_t out[SETTINGS_SIZE])
{
    memset(out, 0, SETTINGS_SIZE);
    out[0] = 'P';
    out[1] = 'G';
    out[2] = SETTINGS_VERSION;
    out[3] = (uint8_t)c->gain_db;
    out[4] = (uint8_t)(int8_t)c->vol_db;
    out[15] = settings_crc8(out, 15);
    return SETTINGS_SIZE;
}

int settings_unpack(ctl_t *c, const uint8_t in[SETTINGS_SIZE])
{
    int gain = in[3], vol = (int8_t)in[4];
    if (in[0] != 'P' || in[1] != 'G' || in[2] != SETTINGS_VERSION || settings_crc8(in, 15) != in[15] ||
        gain < GAIN_MIN || gain > GAIN_MAX || vol < VOL_MIN || vol > VOL_MAX) {
        c->gain_db = c->saved_gain = GAIN_DEFAULT;
        c->vol_db = c->saved_vol = VOL_DEFAULT;
        return 0;
    }
    c->gain_db = c->saved_gain = gain;
    c->vol_db = c->saved_vol = vol;
    return 1;
}
