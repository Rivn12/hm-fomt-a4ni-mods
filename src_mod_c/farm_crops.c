#include "fomt_gba.h"

/* Pure-C helper: advance one farm plot by a single day with optional mod multiplier */
void fomt_mod_advance_plot(FarmPlot *plot, u8 growth_bonus_days, u8 auto_water) {
    if (!plot || plot->crop_id == 0) {
        return;
    }
    if (plot->soil == SOIL_WATERED || auto_water) {
        u8 inc = (u8)(1 + growth_bonus_days);
        plot->days_grown = (u8)(plot->days_grown + inc);
        if (!auto_water) {
            plot->soil = SOIL_TILLED;
        }
    }
}

/* Pure-C helper: batch-water all tilled plots on the 43x25 farm grid */
u32 fomt_mod_water_all_tilled(FarmPlot *grid) {
    u32 count = 0;
    for (u32 i = 0; i < FARM_PLOTS; i++) {
        if (grid[i].soil == SOIL_TILLED) {
            grid[i].soil = SOIL_WATERED;
            count++;
        }
    }
    return count;
}
