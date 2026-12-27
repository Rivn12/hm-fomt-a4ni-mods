#!/usr/bin/env python3
"""
Builds the in-game Stamina & Fatigue HUD .ips mod for Harvest Moon: FoMT (A4NI).
Compiles C + THUMB trampoline into free tail space (0x0875C244),
installs an 8-byte trampoline at IntrWait (0x080D3754),
recalculates GBA header checksum (0xBD), and outputs a clean .ips patch.
"""

import os
import struct
import subprocess

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(os.path.dirname(MOD_DIR))
ROM_IN = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
OUT_DIR = os.path.join(BASE_DIR, "build")
ROM_OUT = os.path.join(OUT_DIR, "fomt_stamina_hud_test.gba")
IPS_OUT = os.path.join(OUT_DIR, "fomt_stamina_hud.ips")

HOOK_SITE_OFF = 0x009834   # OamReset after hardware OAM flush (0x08009834)
TAIL_OFF = 0x75C244        # Verified free 0xFF tail in baserom_a4ni.gba
TAIL_ADDR = 0x08000000 + TAIL_OFF


def fix_gba_checksum(rom: bytearray) -> int:
    chk = 0
    for i in range(0xA0, 0xBD):
        chk = (chk - rom[i]) & 0xFF
    chk = (chk - 0x19) & 0xFF
    rom[0xBD] = chk
    return chk


def make_ips(orig: bytes, modded: bytes) -> bytes:
    out = bytearray(b"PATCH")
    n = min(len(orig), len(modded))
    i = 0
    while i < n:
        if orig[i] == modded[i]:
            i += 1
            continue
        start = i
        while i < n and orig[i] != modded[i] and (i - start) < 0xFFFF:
            i += 1
        chunk = modded[start:i]
        out += start.to_bytes(3, "big")
        out += len(chunk).to_bytes(2, "big")
        out += chunk
    out += b"EOF"
    return bytes(out)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    obj_s = os.path.join(MOD_DIR, "trampoline.o")
    obj_c = os.path.join(MOD_DIR, "stamina_hud.o")
    elf = os.path.join(MOD_DIR, "hud.elf")
    bin_path = os.path.join(MOD_DIR, "hud.bin")
    ld = os.path.join(MOD_DIR, "link.ld")

    # 0. Pre-render static HUD base tiles (192 u32 words) into hud_base_data.h
    subprocess.run([
        "python3", os.path.join(MOD_DIR, "gen_hud_base.py")
    ], check=True)

    # 1. Assemble trampoline & compile C renderer (pure freestanding THUMB)
    subprocess.run([
        "arm-none-eabi-as", "-mcpu=arm7tdmi", "-mthumb",
        os.path.join(MOD_DIR, "trampoline.s"), "-o", obj_s
    ], check=True)
    subprocess.run([
        "arm-none-eabi-gcc", "-mcpu=arm7tdmi", "-mthumb", "-O2",
        "-Wall", "-Wextra", "-ffreestanding", "-fno-builtin",
        "-fno-stack-protector", "-std=c11",
        "-c", os.path.join(MOD_DIR, "stamina_hud.c"), "-o", obj_c
    ], check=True)
    subprocess.run([
        "arm-none-eabi-ld", "-T", ld, "-nostdlib",
        obj_s, obj_c, "-o", elf
    ], check=True)
    subprocess.run([
        "arm-none-eabi-objcopy", "-O", "binary", elf, bin_path
    ], check=True)

    payload = open(bin_path, "rb").read()
    orig = open(ROM_IN, "rb").read()
    modded = bytearray(orig)

    # 2. Verify free tail space is clean 0xFF
    assert all(b == 0xFF for b in orig[TAIL_OFF:TAIL_OFF + len(payload)]), "Tail space not empty!"
    modded[TAIL_OFF:TAIL_OFF + len(payload)] = payload

    # 3. Resolve symbol addresses from ELF
    nm_out = subprocess.check_output(["arm-none-eabi-nm", elf], text=True)
    syms = {}
    for line in nm_out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            syms[parts[2]] = int(parts[0], 16)
    hud_addr = syms["hud_hook_entry"]
    farmer_hook_addr = syms["farmer_capture_hook"]
    assert hud_addr == TAIL_ADDR, f"hud_hook_entry moved to {hex(hud_addr)}"

    # Install 8-byte THUMB long-branch trampolines:
    #   ldr r3, [pc, #0]   (0x4B00)
    #   bx  r3             (0x4718)
    #   .word TARGET | 1   (THUMB bit set!)
    trampoline = struct.pack("<HHI", 0x4B00, 0x4718, hud_addr | 1)
    assert len(trampoline) == 8
    modded[HOOK_SITE_OFF:HOOK_SITE_OFF + 8] = trampoline

    FARMER_HOOK_OFF = 0x00E4FC   # Farmer_GetFatigue (0x0800E4FC, exactly 8 bytes)
    farmer_tramp = struct.pack("<HHI", 0x4B00, 0x4718, farmer_hook_addr | 1)
    modded[FARMER_HOOK_OFF:FARMER_HOOK_OFF + 8] = farmer_tramp

    # 4. Update GBA header checksum
    chk = fix_gba_checksum(modded)

    with open(ROM_OUT, "wb") as f:
        f.write(modded)

    ips = make_ips(orig, bytes(modded))
    with open(IPS_OUT, "wb") as f:
        f.write(ips)

    print(f"[+] Payload size: {len(payload)} bytes @ 0x{TAIL_OFF:06X} (0x{TAIL_ADDR:08X})")
    print(f"[+] OamReset hook @ 0x{HOOK_SITE_OFF:06X} -> 0x{hud_addr | 1:08X}")
    print(f"[+] Farmer hook   @ 0x{FARMER_HOOK_OFF:06X} -> 0x{farmer_hook_addr | 1:08X}")
    print(f"[+] Checksum updated -> 0x{chk:02X}")
    print(f"[+] Output ROM: {ROM_OUT} ({len(modded):,} bytes)")
    print(f"[+] Output IPS: {IPS_OUT} ({len(ips):,} bytes)")


if __name__ == "__main__":
    main()
