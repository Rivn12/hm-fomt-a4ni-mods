#!/usr/bin/env python3
"""
Builds fomt_waktu_santai.ips — Fase 2: Waktu Lebih Santai (~1.5x) for Harvest Moon: FoMT (A4NI).
Changes ONLY the 2 frame-per-minute clock thresholds from 25 frames/min -> 38 frames/min
(0x19 -> 0x26), making each 10 in-game minutes ~6.33s instead of ~4.17s (1.52x slower).
Zero hooks, zero extra RAM, zero conflicts with any other mod.
"""

import os

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(os.path.dirname(MOD_DIR))
ROM_IN = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
OUT_DIR = os.path.join(BASE_DIR, "build")
ROM_OUT = os.path.join(OUT_DIR, "fomt_waktu_santai_test.gba")
IPS_OUT = os.path.join(OUT_DIR, "fomt_waktu_santai.ips")

# Verified clock tick sites in baserom_a4ni.gba:
#   ldrb r0, [rX, #4]; adds r0, #1; cmp r0, #25 (0x2819); bcs ...
CLOCK_CMP_SITES = [
    0x017E3E,  # Main gameplay scene clock tick (scene + 0x1044)
    0x01EBE6,  # Alternate / festival scene clock tick
]
NEW_FRAMES_PER_MIN = 38  # 25 -> 38 (1.52x slower / lebih santai)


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
    orig = open(ROM_IN, "rb").read()
    modded = bytearray(orig)

    for off in CLOCK_CMP_SITES:
        hw = int.from_bytes(orig[off:off + 2], "little")
        assert hw == 0x2819, f"Unexpected opcode @ 0x{off:06X}: 0x{hw:04X} (expected 0x2819)"
        modded[off] = NEW_FRAMES_PER_MIN  # low byte of `cmp r0, #imm8`

    chk = fix_gba_checksum(modded)
    with open(ROM_OUT, "wb") as f:
        f.write(modded)

    ips = make_ips(orig, bytes(modded))
    with open(IPS_OUT, "wb") as f:
        f.write(ips)

    print(f"[+] Patched {len(CLOCK_CMP_SITES)} clock tick sites: 25 -> {NEW_FRAMES_PER_MIN} frames/min (1.52x slower)")
    print(f"[+] Checksum fixed: 0x{chk:02X}")
    print(f"[+] Output IPS: {IPS_OUT} ({len(ips)} bytes)")
    print(f"[+] Output ROM: {ROM_OUT}")


if __name__ == "__main__":
    main()
