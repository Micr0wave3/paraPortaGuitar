// Extra tasks in lib_xua's main() par statement.
// Tile 0: XUD, endpoint 0, the endpoint buffer and decouple (lib_xua), the I2C master and the
// board controller. Tile 1: the audio hub (lib_xua) and the codec controller.

/* I2C master, two clients: 0 = TAC5212 (tile 1), 1 = TCA6408A LEDs (tile 0) */
on tile[0]: board_i2c_master(i2c);

/* Knobs, LEDs, settings store */
on tile[0]: board_ctrl_task(i2c[1], i_codec);

/* Hand the codec's I2C client to the audio tile, then serve the board controller */
on tile[1]: {
                unsafe
                {
                    i_i2c_client = i2c[0];
                }
                codec_ctrl_task(i_codec);
            }
