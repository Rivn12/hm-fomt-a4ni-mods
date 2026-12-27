    .syntax unified
    .thumb
    .align 2
    .global hud_hook_entry
    .thumb_func
hud_hook_entry:
    @ Exact original logic of OamReset (0x08009834..0x08009860):
    @ Called by all 3 OAM flush functions right AFTER hardware OAM DMA finishes!
    push    {r4, lr}
    adds    r2, r0, #0
    ldrb    r4, [r2, #0]
    ldrb    r3, [r2, #1]
    cmp     r4, r3
    bls     .skip_clear
    lsls    r0, r3, #3
    adds    r0, #4
    adds    r1, r2, r0
    lsls    r0, r4, #3
    adds    r0, #4
    adds    r0, r2, r0
    movs    r4, #2
.clear_loop:
    strb    r4, [r1, #1]
    adds    r1, #8
    cmp     r1, r0
    bne     .clear_loop
.skip_clear:
    strb    r3, [r2, #0]
    ldrb    r0, [r2, #3]
    strb    r0, [r2, #2]

    @ Now hardware OAM (0x07000000) is fully flushed — safe to overlay our HUD sprite!
    bl      fomt_stamina_hud_update

    pop     {r4}
    pop     {r0}
    bx      r0

    .align 2
    .section .text.farmer_capture_hook,"ax",%progbits
    .global farmer_capture_hook
    .thumb_func
farmer_capture_hook:
    @ Hook installed at Farmer_GetFatigue (0x0800E4FC, 8 bytes):
    @ Captures live Farmer* pointer (r0) into unused EWRAM tail (0x0203FFF8),
    @ then executes the exact original 8 bytes of Farmer_GetFatigue!
    push    {r1, r2}
    ldr     r1, =0x0203FFF8
    str     r0, [r1]
    pop     {r1, r2}
    ldr     r0, [r0, #0x44]
    lsls    r0, r0, #9
    lsrs    r0, r0, #25
    bx      lr
    .pool

