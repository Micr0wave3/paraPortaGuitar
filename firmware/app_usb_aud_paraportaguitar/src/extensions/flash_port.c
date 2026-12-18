// paraPortaGuitar: the settings record in the W25Q32JW's data partition, shared with lib_dfu.
//
// lib_dfu (USB firmware updates, endpoint 0 on tile 0) opens the flash through two weak
// functions, flash_enable_ports() and flash_disable_ports(); this file replaces them with
// versions that take a lock, so a settings write and a firmware update never run into each
// other. lib_dfu waits for the lock; the settings store only tries.
//
// The data partition is what xflash leaves after the boot partition:
//     xflash --boot-partition-size 0x200000 --factory app_usb_aud_paraportaguitar.xe
// The record (16 bytes, settings.c) lives at the start of the first data sector.
#include <stdint.h>
#include <string.h>
#include "board.h"

#if defined(__xcore__)

#include <platform.h>
#include <quadflashlib.h>
#include "xua_conf.h"
#include "swlock.h"
#include "dfu_flash.h"

static fl_QSPIPorts s_ports = {PORT_SQI_CS, PORT_SQI_SCLK, PORT_SQI_SIO, XS1_CLKBLK_3};
static fl_QuadDeviceSpec s_spec[] = {DFU_USER_FLASH_DEVICE};
static swlock_t s_flash_lock = SWLOCK_INITIAL_VALUE;

/* lib_dfu: replaces the weak versions in dfu_flashlib_user.c */
enum flash_status flash_enable_ports()
{
    swlock_acquire(&s_flash_lock);
    if (fl_connectToDevice(&s_ports, s_spec, sizeof(s_spec) / sizeof(fl_QuadDeviceSpec)) != 0)
    {
        swlock_release(&s_flash_lock);
        return DFU_FLASH_OPEN_ERROR;
    }
    return DFU_FLASH_OK;
}

enum flash_status flash_disable_ports()
{
    fl_disconnect();
    swlock_release(&s_flash_lock);
    return DFU_FLASH_OK;
}

static int open_flash(void)
{
    if (swlock_try_acquire(&s_flash_lock) == SWLOCK_NOT_ACQUIRED)
        return 0;                               /* a firmware update has the flash */
    if (fl_connectToDevice(&s_ports, s_spec, sizeof(s_spec) / sizeof(fl_QuadDeviceSpec)) != 0)
    {
        swlock_release(&s_flash_lock);
        return 0;
    }
    if (fl_getNumDataSectors() == 0)            /* flashed without a data partition */
    {
        fl_disconnect();
        swlock_release(&s_flash_lock);
        return 0;
    }
    return 1;
}

static void close_flash(void)
{
    fl_disconnect();
    swlock_release(&s_flash_lock);
}

int settings_read(uint8_t rec[16])
{
    uint8_t page[256];
    if (!open_flash())
        return 0;
    int ok = fl_readDataPage(0, page) == 0;
    close_flash();
    if (ok)
        memcpy(rec, page, 16);
    return ok;
}

int settings_write(const uint8_t rec[16])
{
    uint8_t page[256];
    if (!open_flash())
        return 0;
    memset(page, 0xFF, sizeof page);
    memcpy(page, rec, 16);
    int ok = fl_eraseDataSector(0) == 0 && fl_writeDataPage(0, page) == 0;
    close_flash();
    return ok;
}

#endif
