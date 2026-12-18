// Globals shared between lib_xua's main() and this board's extensions.
#ifndef XUA_CONF_GLOBALS_H_
#define XUA_CONF_GLOBALS_H_

#include "i2c.h"
#include "board.h"

/* I2C client 0 for the codec, used on tile 1 by AudioHwInit()/AudioHwConfig() and codec_ctrl_task() */
extern unsafe client interface i2c_master_if i_i2c_client;

/* tile 0: the I2C master (codec and LED expander share the bus) */
extern void board_i2c_master(server interface i2c_master_if i2c[2]);

/* tile 0: knobs, LEDs, settings in flash */
extern void board_ctrl_task(client interface i2c_master_if i2c, client interface codec_if i_codec);

/* tile 1: codec gain / volume / monitor, input meter */
extern void codec_ctrl_task(server interface codec_if i_codec);

#define USER_MAIN_DECLARATIONS  interface i2c_master_if i2c[2]; interface codec_if i_codec;

#endif
