ENTRY(hud_hook_entry)
MEMORY {
    ROM (rx) : ORIGIN = 0x0875C244, LENGTH = 0x000A3DBB
}
SECTIONS {
    .text 0x0875C244 : {
        *(.text.hud_hook_entry)
        *(.text*)
        *(.rodata*)
    } > ROM
    /DISCARD/ : {
        *(.comment)
        *(.ARM.attributes)
        *(.eh_frame)
    }
}
