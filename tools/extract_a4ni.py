#!/usr/bin/env python3
"""
Extractor & Analyzer for Harvest Moon: Friends of Mineral Town (A4NI / Indonesian GBA ROM).
Extracts ROM metadata, text strings with exact offsets, map table, and function index
aligned against FIO-DECOMP-HMFOMT (A4NE).
"""

import hashlib
import json
import os
import re
import struct

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM_PATH = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
OUT_DIR = os.path.join(BASE_DIR, "extracted")
ZERO_DIFF_DIR = os.path.join(BASE_DIR, "decomp_ref", "src_zero_diff")


def extract_rom_info(rom: bytes) -> dict:
    entry = struct.unpack_from("<I", rom, 0)[0]
    boot_target = None
    if (entry >> 24) == 0xEA:
        boot_target = f"0x08{(((entry & 0xFFFFFF) << 2) + 8):06X}"

    last_non_ff = len(rom) - 1
    while last_non_ff > 0 and rom[last_non_ff] == 0xFF:
        last_non_ff -= 1

    # Estimate free 0xFF tail space
    free_start = last_non_ff + 1
    free_bytes = len(rom) - free_start

    return {
        "file": os.path.basename(ROM_PATH),
        "size_bytes": len(rom),
        "size_mb": round(len(rom) / (1024 * 1024), 2),
        "sha1": hashlib.sha1(rom).hexdigest(),
        "md5": hashlib.md5(rom).hexdigest(),
        "title": rom[0xA0:0xAC].decode("ascii", errors="replace").strip("\x00"),
        "game_code": rom[0xAC:0xB0].decode("ascii", errors="replace"),
        "maker_code": rom[0xB0:0xB2].decode("ascii", errors="replace"),
        "version": rom[0xBC],
        "header_checksum": f"0x{rom[0xBD]:02X}",
        "boot_instruction": f"0x{entry:08X}",
        "boot_target": boot_target,
        "used_end_offset": f"0x{last_non_ff:06X}",
        "free_tail_start": f"0x{free_start:06X}",
        "free_tail_bytes": free_bytes,
    }


def extract_strings(rom: bytes, start: int = 0x0E6000, end: int = 0x116000) -> list:
    """
    Extract null-terminated strings from the main text region of A4NI.
    Decodes Shift-JIS/ASCII safely while preserving byte length for safe in-place modding.
    """
    results = []
    i = start
    while i < end:
        if rom[i] == 0:
            i += 1
            continue
        j = rom.find(b"\x00", i, end)
        if j == -1:
            break
        raw = rom[i:j]
        # Filter out pure binary junk: keep strings with >= 2 chars and mostly printable/ctrl bytes
        if len(raw) >= 2:
            printable_like = sum(
                1 for b in raw if (32 <= b <= 126) or b in (0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x0A, 0x0C, 0x0D) or b >= 0x80
            )
            ascii_alpha = sum(1 for b in raw if (65 <= b <= 90) or (97 <= b <= 122))
            if printable_like / len(raw) >= 0.85 and ascii_alpha >= 2:
                try:
                    text = raw.decode("cp932", errors="replace")
                except Exception:
                    text = raw.decode("latin1", errors="replace")
                results.append({
                    "offset": f"0x{i:06X}",
                    "gba_ptr": f"0x08{i:06X}",
                    "byte_len": len(raw),
                    "text": text,
                })
        i = j + 1
    return results


def extract_maps_table(rom: bytes, start_offset: int = 0x105EDC) -> dict:
    """Attempt to read the FoMT map table at the known A4NE offset."""
    curr = start_offset
    maps = []
    map_id = 0
    while curr + 40 <= len(rom) and map_id < 200:
        data = rom[curr:curr + 40]
        p_gfx, p_pal1, p_pal2, p_bg1, p_bg2, p_col, p_obj1, p_obj2, wh = struct.unpack("<IIIIIIIII", data[:36])
        if not (0x08000000 <= p_bg1 < 0x09000000):
            break
        w = wh & 0xFFFF
        h = (wh >> 16) & 0xFFFF
        maps.append({
            "map_id": map_id,
            "offset": f"0x{curr:06X}",
            "width": w,
            "height": h,
            "pointers": {
                "gfx": f"0x{p_gfx:08X}",
                "pal1": f"0x{p_pal1:08X}",
                "pal2": f"0x{p_pal2:08X}",
                "bg1": f"0x{p_bg1:08X}",
                "bg2": f"0x{p_bg2:08X}",
                "collision": f"0x{p_col:08X}",
                "obj1": f"0x{p_obj1:08X}",
                "obj2": f"0x{p_obj2:08X}",
            },
        })
        map_id += 1
        curr += 40
    return {"offset": f"0x{start_offset:06X}", "count": len(maps), "maps": maps}


def extract_function_index(rom: bytes) -> dict:
    funcs = []
    aligned_count = 0
    if not os.path.isdir(ZERO_DIFF_DIR):
        return {"count": 0, "functions": []}

    for fn in sorted(os.listdir(ZERO_DIFF_DIR)):
        if not fn.endswith(".c"):
            continue
        txt = open(os.path.join(ZERO_DIFF_DIR, fn), "r", errors="ignore").read()
        for m in re.finditer(r"/\* --- (func_[0-9A-Fa-f]{8}) @ 0x([0-9A-Fa-f]{8}) \((\d+)B\)", txt):
            name = m.group(1)
            addr = int(m.group(2), 16)
            size = int(m.group(3))
            off = addr - 0x08000000
            first_bytes = rom[off:off + 4].hex() if 0 <= off + 4 <= len(rom) else ""
            hw = int.from_bytes(rom[off:off + 2], "little") if 0 <= off + 2 <= len(rom) else 0
            is_thumb_std = (hw & 0xFE00) in (0xB400, 0xB500) or (hw & 0xFF00) == 0xB000 or hw == 0x4770
            if is_thumb_std:
                aligned_count += 1
            funcs.append({
                "module": fn,
                "name": name,
                "addr": f"0x{addr:08X}",
                "rom_offset": f"0x{off:06X}",
                "size": size,
                "first_bytes": first_bytes,
                "std_thumb_prologue": is_thumb_std,
            })

    return {
        "total_functions": len(funcs),
        "std_thumb_prologue_matches": aligned_count,
        "functions": funcs,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(ROM_PATH, "rb") as f:
        rom = f.read()

    info = extract_rom_info(rom)
    strings = extract_strings(rom)
    maps = extract_maps_table(rom)
    funcs = extract_function_index(rom)

    with open(os.path.join(OUT_DIR, "rom_info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "strings_a4ni.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(strings), "entries": strings}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "maps_table.json"), "w", encoding="utf-8") as f:
        json.dump(maps, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "functions_index.json"), "w", encoding="utf-8") as f:
        json.dump(funcs, f, indent=2, ensure_ascii=False)

    print(f"[+] ROM: {info['title']} ({info['game_code']}) | {info['size_mb']} MB | Free tail: {info['free_tail_bytes']:,} bytes")
    print(f"[+] Extracted strings (0x0E6000..0x116000): {len(strings):,}")
    print(f"[+] Map table entries @ {maps['offset']}: {maps['count']}")
    print(f"[+] Function index entries: {funcs['total_functions']:,} ({funcs['std_thumb_prologue_matches']:,} std THUMB prologues)")


if __name__ == "__main__":
    main()
