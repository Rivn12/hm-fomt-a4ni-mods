#!/usr/bin/env python3
"""
Mod ROM Builder & IPS Patch Generator for Harvest Moon: FoMT (A4NI).

Supports:
- In-place string patches (with overflow check)
- Pointer-repointing string patches into free tail space (0x75C244+)
- Item table patches by ID (name/desc repointing or raw attr bytes)
- Raw hex byte patches
- Automatic GBA header complement checksum (0xBD) fix
- Standard .ips patch file generation (no full ROM redistribution needed)
"""

import argparse
import json
import os
import struct
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROM = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
ITEMS_TABLE_OFF = 0x0EDCD8
ITEM_STRUCT_SIZE = 16
FREE_SPACE_START = 0x75C244  # Verified free 0xFF tail in baserom_a4ni.gba


def align4(n: int) -> int:
    return (n + 3) & ~3


def fix_gba_checksum(rom: bytearray) -> int:
    """Recompute Nintendo GBA header complement checksum at offset 0xBD."""
    chk = 0
    for i in range(0xA0, 0xBD):
        chk = (chk - rom[i]) & 0xFF
    chk = (chk - 0x19) & 0xFF
    rom[0xBD] = chk
    return chk


def make_ips(orig: bytes, modded: bytes) -> bytes:
    """Generate a standard IPS patch from original vs modified ROM bytes."""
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
    if len(modded) > len(orig):
        pos = len(orig)
        while pos < len(modded):
            chunk = modded[pos:pos + 0xFFFF]
            out += pos.to_bytes(3, "big")
            out += len(chunk).to_bytes(2, "big")
            out += chunk
            pos += len(chunk)
    out += b"EOF"
    return bytes(out)


def replace_all_u32_ptr(rom: bytearray, old_ptr: int, new_ptr: int) -> int:
    old_b = struct.pack("<I", old_ptr)
    new_b = struct.pack("<I", new_ptr)
    count = 0
    pos = 0
    while True:
        idx = rom.find(old_b, pos)
        if idx == -1:
            break
        # Only rewrite 4-byte aligned pointers
        if (idx & 3) == 0:
            rom[idx:idx + 4] = new_b
            count += 1
        pos = idx + 1
    return count


def apply_mod_spec(orig: bytes, spec: dict) -> tuple[bytearray, list[str]]:
    rom = bytearray(orig)
    logs = []
    free_cursor = align4(int(spec.get("free_space_start", f"0x{FREE_SPACE_START:06X}"), 16))

    # 1. Raw byte patches
    for p in spec.get("byte_patches", []):
        off = int(p["offset"], 16) if isinstance(p["offset"], str) else int(p["offset"])
        data = bytes.fromhex(p["hex"].replace(" ", ""))
        rom[off:off + len(data)] = data
        logs.append(f"byte_patch @ 0x{off:06X} ({len(data)}B)")

    # 2. String patches (in-place or repointed)
    for sp in spec.get("string_patches", []):
        off = int(sp["offset"], 16) if isinstance(sp["offset"], str) else int(sp["offset"])
        new_bytes = sp["text"].encode("cp932", errors="replace") + b"\x00"
        end = rom.find(b"\x00", off)
        old_cap = (end - off + 1) if end != -1 else 0
        if sp.get("repoint", False) or len(new_bytes) > old_cap:
            new_off = free_cursor
            new_ptr = 0x08000000 + new_off
            old_ptr = 0x08000000 + off
            if new_off + len(new_bytes) > len(rom):
                raise RuntimeError(f"Out of free tail space at 0x{new_off:06X}")
            rom[new_off:new_off + len(new_bytes)] = new_bytes
            free_cursor = align4(new_off + len(new_bytes))
            refs = replace_all_u32_ptr(rom, old_ptr, new_ptr)
            logs.append(f"string_repoint 0x{off:06X} -> 0x{new_off:06X} ({len(new_bytes)}B, {refs} ptr refs updated)")
        else:
            rom[off:off + len(new_bytes)] = new_bytes
            for z in range(off + len(new_bytes), off + old_cap):
                rom[z] = 0
            logs.append(f"string_inplace @ 0x{off:06X} ({len(new_bytes)}/{old_cap}B)")

    # 3. Item patches by ID
    for ip in spec.get("item_patches", []):
        item_id = int(ip["id"])
        struct_off = ITEMS_TABLE_OFF + item_id * ITEM_STRUCT_SIZE
        if "name" in ip:
            new_bytes = ip["name"].encode("cp932", errors="replace") + b"\x00"
            new_off = free_cursor
            new_ptr = 0x08000000 + new_off
            rom[new_off:new_off + len(new_bytes)] = new_bytes
            free_cursor = align4(new_off + len(new_bytes))
            struct.pack_into("<I", rom, struct_off, new_ptr)
            logs.append(f"item[{item_id}].name -> '{ip['name']}' (0x{new_off:06X})")
        if "desc" in ip:
            new_bytes = ip["desc"].encode("cp932", errors="replace") + b"\x00"
            new_off = free_cursor
            new_ptr = 0x08000000 + new_off
            rom[new_off:new_off + len(new_bytes)] = new_bytes
            free_cursor = align4(new_off + len(new_bytes))
            struct.pack_into("<I", rom, struct_off + 12, new_ptr)
            logs.append(f"item[{item_id}].desc -> repointed (0x{new_off:06X})")
        if "attrs" in ip:
            attrs = ip["attrs"]
            for k in range(min(4, len(attrs))):
                rom[struct_off + 4 + k] = int(attrs[k]) & 0xFF
            logs.append(f"item[{item_id}].attrs -> {attrs}")

    new_chk = fix_gba_checksum(rom)
    logs.append(f"header_checksum @ 0xBD updated -> 0x{new_chk:02X}")
    return rom, logs


def main():
    ap = argparse.ArgumentParser(description="Build modded Harvest Moon FoMT (A4NI) GBA ROM / IPS patch.")
    ap.add_argument("--rom", default=DEFAULT_ROM, help="Base A4NI GBA ROM path")
    ap.add_argument("--mod", required=True, help="JSON mod spec file")
    ap.add_argument("--out", required=True, help="Output modded .gba path")
    ap.add_argument("--ips", default="", help="Optional output .ips patch path")
    args = ap.parse_args()

    with open(args.rom, "rb") as f:
        orig = f.read()
    with open(args.mod, "r", encoding="utf-8") as f:
        spec = json.load(f)

    modded, logs = apply_mod_spec(orig, spec)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(modded)

    print(f"[+] Built modded ROM: {args.out} ({len(modded):,} bytes)")
    for line in logs:
        print(f"    - {line}")

    if args.ips:
        ips_bytes = make_ips(orig, bytes(modded))
        os.makedirs(os.path.dirname(os.path.abspath(args.ips)), exist_ok=True)
        with open(args.ips, "wb") as f:
            f.write(ips_bytes)
        print(f"[+] Generated IPS patch: {args.ips} ({len(ips_bytes):,} bytes)")


if __name__ == "__main__":
    main()
