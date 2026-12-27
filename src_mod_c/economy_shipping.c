#include "fomt_gba.h"

/*
 * Pure-C shipping bin / economy price calculator hook.
 * multiplier_percent: 100 = vanilla, 200 = double profit, etc.
 */
u32 fomt_mod_calc_shipping_value(u32 base_price, u16 qty, u16 multiplier_percent) {
    u32 total = (base_price * (u32)qty * (u32)multiplier_percent) / 100U;
    /* Cap at GBA Harvest Moon max gold (999,999,999 G) */
    if (total > 999999999U) {
        return 999999999U;
    }
    return total;
}
