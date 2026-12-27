#ifndef FOMT_GBA_H
#define FOMT_GBA_H

typedef unsigned char  u8;
typedef unsigned short u16;
typedef unsigned int   u32;
typedef signed char    s8;
typedef signed short   s16;
typedef signed int     s32;

/* Verified ROM & Table Addresses (A4NI / A4NE aligned) */
#define ROM_BASE          0x08000000U
#define ITEMS_TABLE_ADDR  (ROM_BASE + 0x0EDCD8U)  /* 171 entries, 16B each */
#define MAPS_TABLE_ADDR   (ROM_BASE + 0x105EDCU)  /* 66 entries, 40B each  */
#define NPCS_TABLE_ADDR   (ROM_BASE + 0x104260U)  /* 42 entries, 8B each   */
#define FREE_SPACE_ADDR   (ROM_BASE + 0x75C244U)  /* ~655 KB free tail     */

/* Common GBA MMIO Registers */
#define REG_DISPCNT  (*(volatile u16 *)0x04000000U)
#define REG_KEYINPUT (*(volatile u16 *)0x04000130U)
#define REG_IE       (*(volatile u16 *)0x04000200U)
#define REG_IF       (*(volatile u16 *)0x04000202U)
#define REG_WAITCNT  (*(volatile u16 *)0x04000204U)

/* Item struct (16 bytes) matching extracted/items_a4ni.json */
typedef struct {
    const char *name;
    u8 attr0;
    u8 attr1;
    u8 attr2;
    u8 attr3;
    u32 val32;
    const char *desc;
} FomtItemDef;

/* NPC struct (8 bytes) matching extracted/npcs_a4ni.json */
typedef struct {
    const char *name;
    u8 meta[4];
} FomtNpcDef;

/* Farm Grid constants */
#define FARM_WIDTH   43
#define FARM_HEIGHT  25
#define FARM_PLOTS   (FARM_WIDTH * FARM_HEIGHT)

typedef enum {
    SOIL_EMPTY   = 0,
    SOIL_TILLED  = 1,
    SOIL_WATERED = 2,
    SOIL_WEED    = 3,
    SOIL_ROCK    = 4,
    SOIL_BRANCH  = 5
} SoilState;

typedef struct {
    u8 soil;
    u8 crop_id;
    u8 stage;
    u8 days_grown;
} FarmPlot;

#endif /* FOMT_GBA_H */
