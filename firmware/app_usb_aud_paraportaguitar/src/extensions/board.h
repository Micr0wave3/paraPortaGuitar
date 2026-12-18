// paraPortaGuitar rev 1.0: board constants and the interface between the two tiles.
#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>

#define I2C_ADDR_TAC5212        0x50        // U7, ADDR to GND
#define I2C_ADDR_TCA6408A       0x20        // U11, ADDR to GND
#define TCA_OUTPUT              0x01        // output port register: 0 sinks the LED's cathode (lit)
#define TCA_CONFIG              0x03        // 0 = output

#define OSC_START_MS            10          // SX2M: output stable after enable (datasheet max 10 ms)

#ifdef __XC__
// tile 0 (board controller) -> tile 1 (codec controller)
interface codec_if {
    void set_gain(int gain_db);                 // 0..+40 dB
    void set_volume(int vol_db, int mute);      // -80..0 dB
    void set_monitor(int on);                   // direct monitoring: guitar into the headphones
    unsigned get_peak(void);                    // largest |input sample| since the last call
};
#endif

// usermix.c, tile 1: the shared codec state and the sample hook's meter and monitor switch
void codec_lock(void);
void codec_unlock(void);
void codec_state_set(int gain_db, int vol_db, int mute);
int codec_state_gain(void);
int codec_state_vol(void);
int codec_state_mute(void);
int codec_state_ready(void);
void codec_state_set_ready(int ready);
void usermix_set_monitor(int on);
unsigned usermix_take_peak(void);

// usermix.c, tile 0: 1 while the host streams audio in either direction
int usb_streaming(void);

// flash_port.c, tile 0: the 16-byte settings record in the flash data partition
int settings_read(uint8_t rec[16]);             // 1 = read (may still be blank or invalid)
int settings_write(const uint8_t rec[16]);      // 1 = written

#endif
