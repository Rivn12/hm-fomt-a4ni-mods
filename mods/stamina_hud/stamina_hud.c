/*
 * In-Game Stamina, Fatigue & Water HUD Mod for Harvest Moon: Friends of Mineral Town (A4NI)
 * v7 — Expands to full 64x32 sprite (256 u32 words, zero extra OAM/VRAM):
 *   1. Adds Watering Can water indicator row (y=22..28) reading farmer+0x44 bits 23..30
 *   2. Fixes Fatigue bitshift to exact game formula: (bits >> 16) & 0x7F (0x0800E4FC)
 *   3. Auto-hides on ALL menus (Rucksack/Alat, Diari, Status, Map), NPC dialogue,
 *      cutscenes, title screen, naming screen, and fades using a single-cycle
 *      hardware check: (REG_DISPCNT & 0x7F00U) == 0x3F00U
 *   4. Eliminates tool-swing / stamina-change flicker via ROM template + dirty cache
 *   5. Clean post-OAM-flush hook at 0x08009834, OBJ VRAM 0x06017000 (tile 896),
 *      OBJ Palette Bank 9 (0x05000320), OAM slot 127.
 */

typedef unsigned char  u8;
typedef unsigned short u16;
typedef unsigned int   u32;

#include "hud_base_data.h"

#define REG_DISPCNT    (*(volatile u16 *)0x04000000U)
#define OBJ_PAL_BASE   ((volatile u16 *)0x05000320U)  /* OBJ Palette Bank 9 (empty in gameplay) */
#define OBJ_VRAM_BASE  ((volatile u32 *)0x06017000U)  /* Tile 896..927 */
#define OAM_SLOT_127   ((volatile u16 *)0x070003F8U)  /* Last hardware sprite slot */

/* v6/v7: Dynamic Farmer* pointer captured from Farmer_GetFatigue (0x0800E4FC)!
 * Works on ANY save file, ANY day, New Game, Imported .sav, and Power Berries!
 * Exact A4NI Farmer bitfield at (farmer + 0x44), verified in baserom_a4ni.gba:
 *   bits  0..3 : Power Berry count (0..10), max_sta = 150 + berries * 10  (0x0800E51C)
 *   bits  7..14: Stamina (0..250, exact displayed value — NOT halved!)     (0x0800E4F0)
 *   bits 15..22: Fatigue raw (0..200), displayed = (bits >> 16) & 0x7F     (0x0800E4FC)
 *   bits 23..30: Watering Can water (0..255; standard capacity = 40)       (0x0800E94C)
 */
#define RAM_FARMER_PTR (*(volatile u32 *)0x0203FFF8U)
#define RAM_HUD_CACHE  (*(volatile u32 *)0x0203FFFCU) /* Unused EWRAM tail cache */

#define HUD_TILE_ID    896U
#define HUD_PAL_BANK   9U
#define HUD_X          4U
#define HUD_Y          4U
#define HUD_TILE0_SIG  0x11111110U

#define RGB5(r, g, b) ((u16)(((r) & 31) | (((g) & 31) << 5) | (((b) & 31) << 10)))

/* 16-color palette matching FoMT warm wood & cream parchment UI */
static const u16 k_hud_pal[16] = {
    0x0000,               /* 0: transparent */
    RGB5(10,  6,  2),     /* 1: dark wood outline */
    RGB5(18, 11,  5),     /* 2: medium wood bevel */
    RGB5(31, 28, 21),     /* 3: cream parchment fill */
    RGB5(31, 30, 26),     /* 4: cream top highlight */
    RGB5( 7,  5,  3),     /* 5: dark bar track background */
    RGB5( 6, 26,  8),     /* 6: stamina green bright */
    RGB5( 3, 18,  4),     /* 7: stamina green dark */
    RGB5(31, 25,  4),     /* 8: stamina yellow (mid) */
    RGB5(29,  6,  6),     /* 9: stamina/fatigue red (danger) */
    RGB5( 8, 20, 31),     /* 10: fatigue blue (low) */
    RGB5(31, 17,  4),     /* 11: fatigue orange (mid) */
    RGB5(31, 29,  7),     /* 12: lightning bolt icon */
    RGB5(28, 29, 31),     /* 13: moon icon */
    RGB5( 8,  4,  1),     /* 14: crisp dark brown digits */
    RGB5(27, 23, 16),     /* 15: subtle inner shadow */
};

/* Crisp 3x5 pixel bitmap font for digits 0-9 */
static const u8 k_digits[10][5] = {
    { 7, 5, 5, 5, 7 }, /* 0 */
    { 2, 6, 2, 2, 7 }, /* 1 */
    { 7, 1, 7, 4, 7 }, /* 2 */
    { 7, 1, 7, 1, 7 }, /* 3 */
    { 5, 5, 7, 1, 1 }, /* 4 */
    { 7, 4, 7, 1, 7 }, /* 5 */
    { 7, 4, 7, 5, 7 }, /* 6 */
    { 7, 1, 1, 2, 2 }, /* 7 */
    { 7, 5, 7, 5, 7 }, /* 8 */
    { 7, 5, 7, 1, 7 }, /* 9 */
};

/* Precomputed 8-pixel repeated color masks for fast bar filling */
static const u32 k_bar_fill[16] = {
    0x00000000U, 0x11111111U, 0x22222222U, 0x33333333U,
    0x44444444U, 0x55555555U, 0x66666666U, 0x77777777U,
    0x88888888U, 0x99999999U, 0xAAAAAAAAU, 0xBBBBBBBBU,
    0xCCCCCCCCU, 0xDDDDDDDDU, 0xEEEEEEEEU, 0xFFFFFFFFU,
};

static u32 div_small(u32 num, u32 den) {
    u32 q = 0;
    while (num >= den) {
        num -= den;
        q++;
    }
    return q;
}

/* Write one 8-pixel horizontal span inside VRAM tile (tx, ty) row py */
static void put_bar_span(volatile u32 *dst, u32 x0, u32 y, u32 fill_end, u8 col_fg, u8 col_bg, u32 first_px, u32 last_px) {
    u32 ty = y >> 3;
    u32 py = y & 7U;
    u32 tx = x0 >> 3;
    u32 word_idx = (((ty << 3) + tx) << 3) + py;
    u32 word = dst[word_idx];
    for (u32 px = first_px; px <= last_px; px++) {
        u32 x = x0 + px;
        u32 shift = px << 2;
        u32 c = (x < fill_end) ? (u32)col_fg : (u32)col_bg;
        word = (word & ~(0x0FU << shift)) | (c << shift);
    }
    dst[word_idx] = word;
}

/* Super-fast bar patch: ONLY touches the 4 interior tiles (x=12..43) across 5 rows! */
static void patch_bar(volatile u32 *dst, u32 y_top, u32 y_split, u32 y_bot, u32 bar_w, u8 col_top, u8 col_shd) {
    u32 fill_end = 12U + bar_w;
    for (u32 y = y_top; y <= y_bot; y++) {
        u8 fg = (y < y_split) ? col_top : col_shd;
        /* Tile tx=1 (x=8..15): only pixels 4..7 (x=12..15) */
        put_bar_span(dst, 8U, y, fill_end, fg, 5U, 4U, 7U);

        /* Full middle tiles tx=2,3,4 (x=16..39) — single 32-bit write each! */
        u32 ty = y >> 3;
        u32 py = y & 7U;
        for (u32 tx = 2U; tx <= 4U; tx++) {
            u32 base_x = tx << 3;
            u32 widx = (((ty << 3) + tx) << 3) + py;
            if (fill_end >= base_x + 8U) {
                dst[widx] = k_bar_fill[fg];
            } else if (fill_end <= base_x) {
                dst[widx] = k_bar_fill[5U];
            } else {
                u32 word = 0;
                for (u32 px = 0; px < 8U; px++) {
                    u32 c = (base_x + px < fill_end) ? (u32)fg : 5U;
                    word |= c << (px << 2);
                }
                dst[widx] = word;
            }
        }

        /* Tile tx=5 (x=40..47): only pixels 0..3 (x=40..43) */
        put_bar_span(dst, 40U, y, fill_end, fg, 5U, 0U, 3U);
    }
}

/* Super-fast 3-digit patch: ONLY touches tiles tx=6..7 (x=48..59) across 5 rows! */
static void patch_num3(volatile u32 *dst, u32 val, u32 y0) {
    if (val > 999U) val = 999U;
    u32 d0 = div_small(val, 100U);
    val -= d0 * 100U;
    u32 d1 = div_small(val, 10U);
    u32 d2 = val - d1 * 10U;
    u8 d[3] = { (u8)d0, (u8)d1, (u8)d2 };
    int first_nz = (d0 != 0U) ? 0 : ((d1 != 0U) ? 1 : 2);

    /* Right-aligned at x_right = 60:
     *   hundreds: x=49..51 (tile 6, px 1..3)
     *   tens:     x=53..55 (tile 6, px 5..7)
     *   ones:     x=57..59 (tile 7, px 1..3)
     */
    for (u32 r = 0; r < 5U; r++) {
        u32 y = y0 + r;
        u32 ty = y >> 3;
        u32 py = y & 7U;
        u32 w6_idx = (((ty << 3) + 6U) << 3) + py;
        u32 w7_idx = (((ty << 3) + 7U) << 3) + py;

        /* Tile 6 (x=48..55): start from cream (3), stamp d0 & d1 */
        u32 w6 = k_bar_fill[3U];
        if (first_nz <= 0) {
            u8 g = k_digits[d[0]][r];
            if (g & 4U) w6 = (w6 & ~0x000000F0U) | 0x000000E0U;
            if (g & 2U) w6 = (w6 & ~0x00000F00U) | 0x00000E00U;
            if (g & 1U) w6 = (w6 & ~0x0000F000U) | 0x0000E000U;
        }
        if (first_nz <= 1) {
            u8 g = k_digits[d[1]][r];
            if (g & 4U) w6 = (w6 & ~0x00F00000U) | 0x00E00000U;
            if (g & 2U) w6 = (w6 & ~0x0F000000U) | 0x0E000000U;
            if (g & 1U) w6 = (w6 & ~0xF0000000U) | 0xE0000000U;
        }
        dst[w6_idx] = w6;

        /* Tile 7 (x=56..63): keep wood border at x=62..63 (px 6..7) intact! */
        u32 w7 = (dst[w7_idx] & 0xFF000000U) | (k_bar_fill[3U] & 0x00FFFFFFU);
        u8 g2 = k_digits[d[2]][r];
        if (g2 & 4U) w7 = (w7 & ~0x000000F0U) | 0x000000E0U;
        if (g2 & 2U) w7 = (w7 & ~0x00000F00U) | 0x00000E00U;
        if (g2 & 1U) w7 = (w7 & ~0x0000F000U) | 0x0000E000U;
        dst[w7_idx] = w7;
    }
}

/* Entry point called right after game finishes flushing hardware OAM (0x08009834) */
void fomt_stamina_hud_update(void) {
    /*
     * EXACT free-roam gate (verified across house, farm, menus, dialogue, title):
     *   0x3F40 = Free-roam overworld (clock visible, player walking/swinging tools)
     *   0x7740 = Rucksack/Alat or Diari menu      -> AUTO-HIDDEN
     *   0x7F40 = Dialogue / Cutscene               -> AUTO-HIDDEN
     *   0x1F40 = Title / Map / Status / Summary    -> AUTO-HIDDEN
     *   0x0080 = Screen fade / map transition      -> AUTO-HIDDEN
     */
    if ((REG_DISPCNT & 0x7F00U) != 0x3F00U) {
        return;
    }

    u32 farmer = RAM_FARMER_PTR;
    if (farmer < 0x02000000U || farmer >= 0x0203FF00U || (farmer & 3U)) {
        return;
    }

    u32 bits = *(volatile u32 *)(farmer + 0x44U);
    u32 berries = bits & 0x0FU;
    if (berries > 10U) {
        return;
    }
    u32 max_sta = 150U + berries * 10U;
    u32 sta_disp = (bits >> 7) & 0xFFU;
    u32 fat_disp = (bits >> 16) & 0x7FU;
    u32 water = (bits >> 23) & 0xFFU;
    if (sta_disp > max_sta || fat_disp > 100U || (sta_disp == 0U && fat_disp == 0U && bits == 0U)) {
        return;
    }

    volatile u32 *dst = OBJ_VRAM_BASE;
    u32 base_missing = (dst[0] != k_hud_base[0])
                    || (dst[192] != k_hud_base[192])
                    || (dst[255] != k_hud_base[255]);
    u32 key = ((sta_disp & 0xFFU) << 20)
            | ((fat_disp & 0x7FU) << 13)
            | ((water    & 0xFFU) << 5)
            | ((berries  & 0x0FU) << 1)
            | 1U;

    /* Copy static ROM frame template (full 64x32 = 256 words) only once per VRAM clear */
    if (base_missing) {
        for (u32 i = 0; i < 16; i++) {
            OBJ_PAL_BASE[i] = k_hud_pal[i];
        }
        for (u32 i = 0; i < 256; i++) {
            dst[i] = k_hud_base[i];
        }
        RAM_HUD_CACHE = 0; /* force dynamic bar/digit update below */
    }

    /* Ultra-fast dynamic update: runs ONLY when stamina/fatigue/water/berries change! */
    if (base_missing || RAM_HUD_CACHE != key) {
        RAM_HUD_CACHE = key;

        u32 sta_w = div_small(sta_disp * 32U, max_sta);
        if (sta_w > 32U) sta_w = 32U;
        if (sta_disp > 0U && sta_w == 0U) sta_w = 1U;
        u8 sta_c = (sta_disp * 2U > max_sta) ? 6U : ((sta_disp * 5U > max_sta) ? 8U : 9U);
        u8 sta_s = (sta_disp * 2U > max_sta) ? 7U : sta_c;

        u32 fat_w = div_small(fat_disp * 32U, 100U);
        if (fat_w > 32U) fat_w = 32U;
        if (fat_disp > 0U && fat_w == 0U) fat_w = 1U;
        u8 fat_c = (fat_disp < 50U) ? 10U : ((fat_disp < 80U) ? 11U : 9U);
        u8 fat_s = (fat_disp < 50U) ? 10U : ((fat_disp < 80U) ? 2U : 1U);

        u32 max_water = (water <= 40U) ? 40U : ((water <= 100U) ? 100U : 255U);
        u32 water_w = div_small(water * 32U, max_water);
        if (water_w > 32U) water_w = 32U;
        if (water > 0U && water_w == 0U) water_w = 1U;
        u8 water_c = (water > 10U) ? 10U : ((water > 0U) ? 11U : 9U);
        u8 water_s = water_c;

        patch_bar(dst, 5U, 8U, 9U, sta_w, sta_c, sta_s);
        patch_bar(dst, 14U, 18U, 18U, fat_w, fat_c, fat_s);
        patch_bar(dst, 23U, 26U, 27U, water_w, water_c, water_s);
        patch_num3(dst, sta_disp, 5U);
        patch_num3(dst, fat_disp, 14U);
        patch_num3(dst, water, 23U);
    }

    /* Keep palette bank 9 intact on every frame? Only needed if base changed; safe & cheap! */
    if (OBJ_PAL_BASE[1] != k_hud_pal[1]) {
        for (u32 i = 0; i < 16; i++) {
            OBJ_PAL_BASE[i] = k_hud_pal[i];
        }
    }

    /*
     * Program hardware OAM slot 127 AFTER game's own OAM flush completes!
     * Shape=01 (Wide), Size=11 (64x32), 4bpp, Priority=0 (on top), Pal Bank=9, Tile=896
     */
    OAM_SLOT_127[0] = (u16)((HUD_Y & 0xFFU) | 0x4000U);
    OAM_SLOT_127[1] = (u16)((HUD_X & 0x1FFU) | 0xC000U);
    OAM_SLOT_127[2] = (u16)((HUD_PAL_BANK << 12) | HUD_TILE_ID);
}
