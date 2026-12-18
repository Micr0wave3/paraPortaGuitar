// The settings record in the flash data partition: 16 bytes, magic "PG", version, gain, volume,
// CRC-8 (SMBus polynomial 0x07). Anything that doesn't check out boots with the defaults.
#ifndef SETTINGS_H
#define SETTINGS_H
#include <stdint.h>
#include "controls.h"

#define SETTINGS_SIZE 16
#define SETTINGS_VERSION 1

int settings_pack(const ctl_t *c, uint8_t out[SETTINGS_SIZE]);      // returns SETTINGS_SIZE
int settings_unpack(ctl_t *c, const uint8_t in[SETTINGS_SIZE]);     // 1 = loaded, 0 = defaults
uint8_t settings_crc8(const uint8_t *p, int n);

#endif
