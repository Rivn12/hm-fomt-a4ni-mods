#!/usr/bin/env python3
"""
Generates compact studio_data.json for FoMT Mod Studio (Fase 4).
Indexes:
  - ROM header slice (0xA0..0xBD) for exact GBA checksum calculation in JS
  - All 171 items with exact table offsets + Nuansa Indonesia defaults
  - All pointer-verified UI/dialog strings (with exact aligned ROM pointer ref lists)
  - Verified QoL preset offsets (clock tick thresholds & dynamic currency slots)
"""

import json
import os
import struct
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
ROM_PATH = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
ITEMS_JSON = os.path.join(BASE_DIR, "extracted", "items_a4ni.json")
STRINGS_JSON = os.path.join(BASE_DIR, "extracted", "strings_a4ni.json")
OUT_JSON = "/home/antigravity/hm-fomt-launcher-android/app/src/main/assets/web/studio_data.json"

# Import Nuansa Indonesia overrides so Studio defaults align with Fase 1!
sys.path.insert(0, os.path.join(BASE_DIR, "mods", "nuansa_id"))
import build_nuansa_id as nid


def main():
    orig = open(ROM_PATH, "rb").read()
    items_raw = json.load(open(ITEMS_JSON, "r", encoding="utf-8"))
    strs_raw = json.load(open(STRINGS_JSON, "r", encoding="utf-8"))

    # Build fast index of aligned u32 pointers into text pool
    ptr_index: dict[int, list[int]] = {}
    for j in range(0, len(orig) - 4, 4):
        v = struct.unpack_from("<I", orig, j)[0]
        if 0x080E8000 <= v < 0x08116000:
            ptr_index.setdefault(v, []).append(j)

    # 1. Header slice (0xA0..0xBC inclusive = 29 bytes) for exact checksum in JS
    header_bytes = list(orig[0xA0:0xBD])

    # 2. All 171 items
    items = []
    for e in items_raw["entries"]:
        item_id = e["id"]
        nid_name, nid_desc = nid.ITEM_OVERRIDES.get(item_id, (e["name"].strip(), e["desc"].strip()))
        nid_desc = nid.wrap_desc(nid_desc, 27)
        items.append({
            "id": item_id,
            "off": nid.ITEMS_TABLE_OFF + item_id * nid.ITEM_STRUCT_SIZE,
            "name": nid_name,
            "desc": nid_desc,
            "origName": e["name"].strip(),
        })

    # 3. Pointer-verified editable strings (prioritize clean readable Indonesian/UI strings)
    item_ptrs = set()
    for e in items_raw["entries"]:
        item_ptrs.add(int(e["name_ptr"], 16))
        item_ptrs.add(int(e["desc_ptr"], 16))

    skip_substrs = ("bad_alloc", "SRAMイメージ")
    strings = []
    seen_offs = set()

    # First ensure every REPOINT_PATCHES string from Nuansa Indonesia is included
    repoint_map = getattr(nid, "REPOINT_PATCHES", {})
    raw_by_off = {int(e["offset"], 16): e["text"] for e in strs_raw["entries"]}

    for off, nid_text in sorted(repoint_map.items()):
        ptr = 0x08000000 + off
        refs = ptr_index.get(ptr, [])
        if not refs:
            continue
        seen_offs.add(off)
        cat = "harga" if ("Rp " in nid_text or "Rp." in nid_text) else "tempat"
        strings.append({
            "off": off,
            "refs": refs,
            "text": nid_text,
            "orig": raw_by_off.get(off, nid_text),
            "cat": cat,
            "nid": True,
        })

    # Next add remaining clean pointer-referenced strings (skip item strings & internal C++ strings)
    for e in strs_raw["entries"]:
        off = int(e["offset"], 16)
        if off in seen_offs:
            continue
        ptr = 0x08000000 + off
        if ptr in item_ptrs:
            continue
        if off in nid.INPLACE_PATCHES:
            continue
        txt = e["text"]
        if len(txt) < 3 or any(s in txt for s in skip_substrs):
            continue
        refs = ptr_index.get(ptr, [])
        if not refs:
            continue
        # Only keep strings with printable ASCII/Indonesian text (skip pure binary/garbled CJK noise)
        ascii_ratio = sum(1 for ch in txt if 32 <= ord(ch) < 127 or ch in "\r\n") / max(1, len(txt))
        if ascii_ratio < 0.8:
            continue
        seen_offs.add(off)
        cat = "harga" if (" G" in txt or "G/" in txt or "Rp" in txt) else "dialog"
        strings.append({
            "off": off,
            "refs": refs,
            "text": txt,
            "orig": txt,
            "cat": cat,
            "nid": False,
        })

    dataset = {
        "version": 1,
        "romCode": "A4NI",
        "romTailStart": 0x770000,
        "romTailEnd": 0x7FFFF0,
        "headerA0toBC": header_bytes,
        "clockSites": [0x017E3E, 0x01EBE6],
        "clockDefault": 25,
        "currencySlots": sorted(nid.INPLACE_PATCHES.keys()),
        "items": items,
        "strings": strings,
    }

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, separators=(",", ":"))

    sz = os.path.getsize(OUT_JSON)
    print(f"[+] Wrote {OUT_JSON}")
    print(f"    Items:   {len(items)}")
    print(f"    Strings: {len(strings)} (Nuansa ID curated: {sum(1 for s in strings if s['nid'])})")
    print(f"    Size:    {sz:,} bytes ({sz / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
