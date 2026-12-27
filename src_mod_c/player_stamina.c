#include "fomt_gba.h"

typedef struct {
    s16 stamina;
    s16 max_stamina;
    s16 fatigue;
    s16 max_fatigue;
} PlayerVital;

/*
 * Mod-ready stamina/fatigue cost handler.
 * cost_percent: 100 = vanilla, 50 = half cost, 0 = infinite stamina
 */
void fomt_mod_apply_tool_cost(PlayerVital *p, s16 base_cost, u8 cost_percent) {
    if (!p || base_cost <= 0) {
        return;
    }
    s32 scaled = ((s32)base_cost * (s32)cost_percent) / 100;
    if (p->stamina >= scaled) {
        p->stamina = (s16)(p->stamina - scaled);
    } else {
        s32 overflow = scaled - p->stamina;
        p->stamina = 0;
        s32 new_fatigue = (s32)p->fatigue + overflow;
        p->fatigue = (new_fatigue > p->max_fatigue) ? p->max_fatigue : (s16)new_fatigue;
    }
}
