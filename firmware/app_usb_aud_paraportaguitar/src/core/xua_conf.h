// paraPortaGuitar: lib_xua configuration. Anything not set here takes the lib_xua default
// (lib_xua/api/xua_conf_default.h). Board options are in src/extensions/board.h.
#ifndef _XUA_CONF_H_
#define _XUA_CONF_H_

/*** Function ***/
#define AUDIO_CLASS             (2)         /* USB Audio Class 2.0: iPadOS, iOS, macOS, Android, Windows 10+ */
#define XUA_SYNCMODE            (XUA_SYNCMODE_ASYNC)   /* the board oscillators clock the audio, not USB */
#define XUA_USE_SW_PLL          (0)         /* MCLK comes from X1 / X2, not the XU316 app PLL */
#define CODEC_MASTER            (0)         /* XU316 drives BCLK and LRCK; the TAC5212's PLL locks to BCLK */
#define XUA_PCM_FORMAT          (XUA_PCM_FORMAT_I2S)
#define XUA_I2S_N_BITS          (32)
#define MIDI                    (0)
#define XUA_SPDIF_TX_EN         (0)
#define XUA_SPDIF_RX_EN         (0)
#define XUA_ADAT_TX_EN          (0)
#define XUA_ADAT_RX_EN          (0)
#define MIXER                   (0)
#define MAX_MIX_COUNT           (0)
#define HID_CONTROLS            (0)
#define DSD_CHANS_DAC           (0)

/*** Channels: guitar in (one USB channel), stereo headphones out. The codec sends two I2S slots;
 *** the left one carries the guitar, the right one is unused. ***/
#define I2S_CHANS_DAC           (2)
#define I2S_CHANS_ADC           (2)
#define NUM_USB_CHAN_IN         (1)
#define NUM_USB_CHAN_OUT        (2)

/*** Clocks ***/
#define MCLK_441                (512 * 44100)   /* X2, 22.5792 MHz */
#define MCLK_48                 (512 * 48000)   /* X1, 24.576 MHz */
#define MIN_FREQ                (44100)
#define MAX_FREQ                (96000)
#define DEFAULT_FREQ            (48000)         /* GarageBand on iPad records at 44.1 or 48 kHz */

/*** Tiles ***/
#define XUA_XUD_TILE_NUM        (0)
#define XUA_AUDIO_IO_TILE_NUM   (1)

/*** USB identity ***/
/* XMOS VID with an XMOS evaluation PID: fine for your own use. Get your own VID/PID (or an
 * XMOS-allocated PID) before making more than a handful. */
#define VENDOR_ID               (0x20B1)
#define PID_AUDIO_2             (0x0019)
#define PID_AUDIO_1             (0x001A)
#define DFU_PID                 (0xD000 + PID_AUDIO_2)
#define VENDOR_STR              "PARAKHNEVICH DESIGN"
#define PRODUCT_STR_A2          "paraPortaGuitar"
#define PRODUCT_STR_A1          "paraPortaGuitar (UAC1)"

/*** Power: bus powered from the phone or iPad ***/
#define XUA_POWERMODE           (XUA_POWERMODE_BUS)
#define XUA_BMAX_POWER          (125)       /* 250 mA in 2 mA units */

/*** DFU: firmware updates over USB; the flash is a Winbond W25Q32JW (1.8 V, 4 MB) ***/
#define XUA_DFU_EN              (1)

#define FL_QUADDEVICE_W25Q32JW \
{ \
    0,                      /* UNKNOWN */ \
    256,                    /* page size */ \
    16384,                  /* num pages (4 MB) */ \
    3,                      /* address size */ \
    3,                      /* log2 clock divider */ \
    0x9F,                   /* QSPI_RDID */ \
    0,                      /* id dummy bytes */ \
    3,                      /* id size in bytes */ \
    0xEF6016,               /* JEDEC ID: Winbond W25Q32JW (1.8 V) */ \
    0x20,                   /* QSPI_SE: 4 KB sector erase */ \
    4096,                   /* sector erase size */ \
    0x06,                   /* QSPI_WREN */ \
    0x04,                   /* QSPI_WRDI */ \
    PROT_TYPE_NONE,         /* never rewrite the status registers (keeps the QE bit) */ \
    {{0,0},{0,0}},          /* QSPI_SP, QSPI_SU (unused) */ \
    0x02,                   /* QSPI_PP */ \
    0xEB,                   /* QSPI_READ_FAST: quad I/O read */ \
    1,                      /* 1 read dummy byte */ \
    SECTOR_LAYOUT_REGULAR,  /* sector layout */ \
    {4096,{0,{0}}},         /* regular sector sizes */ \
    0x05,                   /* QSPI_RDSR */ \
    0x01,                   /* QSPI_WRSR */ \
    0x01,                   /* QSPI_WIP_BIT_MASK */ \
}
#define DFU_USER_FLASH_DEVICE   FL_QUADDEVICE_W25Q32JW
#define DFU_FLASH_DEVICE        FL_QUADDEVICE_W25Q32JW

#endif
