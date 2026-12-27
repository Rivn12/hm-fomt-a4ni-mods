#!/usr/bin/env python3
"""
Extracts structured gameplay tables and RIFF SCR event script index
directly from baserom_a4ni.gba into clean JSON files ready for modding.
"""

import json
import os
import struct

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM_PATH = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
OUT_DIR = os.path.join(BASE_DIR, "extracted")
EVENT_PTR_MAP = os.path.join(BASE_DIR, "decomp_ref", "assets", "mapa_punteros_eventos.txt")


def read_cstr(rom: bytes, gba_ptr: int) -> str:
    if not (0x08000000 <= gba_ptr < 0x08000000 + len(rom)):
        return ""
    off = gba_ptr - 0x08000000
    end = rom.find(b"\x00", off, min(len(rom), off + 512))
    if end == -1:
        return ""
    return rom[off:end].decode("cp932", errors="replace")


def extract_items(rom: bytes, start: int = 0x0EDCD8, count: int = 171) -> list:
    items = []
    for idx in range(count):
        off = start + idx * 16
        raw = rom[off:off + 16]
        p_name, b0, b1, b2, b3, val32, p_desc = struct.unpack("<IBBBBII", raw)
        items.append({
            "id": idx,
            "offset": f"0x{off:06X}",
            "name_ptr": f"0x{p_name:08X}",
            "name": read_cstr(rom, p_name),
            "desc_ptr": f"0x{p_desc:08X}",
            "desc": read_cstr(rom, p_desc),
            "attrs": [b0, b1, b2, b3],
            "val32": val32,
            "val32_hex": f"0x{val32:08X}",
            "raw_hex": raw.hex(),
        })
    return items


def extract_npcs(rom: bytes, start: int = 0x104260, count: int = 42) -> list:
    npcs = []
    for idx in range(count):
        off = start + idx * 8
        raw = rom[off:off + 8]
        p_name, b1, b2, b3, b4 = struct.unpack("<IBBBB", raw)
        npcs.append({
            "id": idx,
            "offset": f"0x{off:06X}",
            "name_ptr": f"0x{p_name:08X}",
            "name": read_cstr(rom, p_name),
            "meta_bytes": [b1, b2, b3, b4],
            "raw_hex": raw.hex(),
        })
    return npcs


def extract_riff_events(rom: bytes) -> list:
    """
    Scan ROM for all valid RIFF....SCR  event containers.
    Also records sub-chunks (CODE, DATA, etc.) and printable strings inside them.
    """
    events = []
    pos = 0
    evt_id = 0
    while True:
        idx = rom.find(b"RIFF", pos)
        if idx == -1 or idx + 12 > len(rom):
            break
        size = struct.unpack_from("<I", rom, idx + 4)[0]
        form = rom[idx + 8:idx + 12]
        if form == b"SCR " and 12 <= size <= 0x20000 and idx + 8 + size <= len(rom):
            evt_end = idx + 8 + size
            chunks = []
            cpos = idx + 12
            while cpos + 8 <= evt_end:
                cid = rom[cpos:cpos + 4].decode("ascii", errors="replace")
                csize = struct.unpack_from("<I", rom, cpos + 4)[0]
                chunks.append({"id": cid, "offset": f"0x{cpos:06X}", "size": csize})
                step = 8 + csize + (csize & 1)
                if step <= 8 or cpos + step > evt_end + 2:
                    break
                cpos += step

            events.append({
                "id": evt_id,
                "offset": f"0x{idx:06X}",
                "end_offset": f"0x{evt_end:06X}",
                "gba_ptr": f"0x08{idx:06X}",
                "size": size + 8,
                "chunks": chunks,
            })
            evt_id += 1
            pos = evt_end
        else:
            pos = idx + 4
    return events


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(ROM_PATH, "rb") as f:
        rom = f.read()

    items = extract_items(rom)
    npcs = extract_npcs(rom)
    events = extract_riff_events(rom)

    with open(os.path.join(OUT_DIR, "items_a4ni.json"), "w", encoding="utf-8") as f:
        json.dump({"table_offset": "0x0EDCD8", "struct_size": 16, "count": len(items), "entries": items}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "npcs_a4ni.json"), "w", encoding="utf-8") as f:
        json.dump({"table_offset": "0x104260", "struct_size": 8, "count": len(npcs), "entries": npcs}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "events_index_a4ni.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(events), "entries": events}, f, indent=2, ensure_ascii=False)

    print(f"[+] Extracted items: {len(items)} (sample: {[x['name'] for x in items[:5]]})")
    print(f"[+] Extracted NPCs:  {len(npcs)} (sample: {[x['name'] for x in npcs[:6]]})")
    print(f"[+] Extracted RIFF SCR events: {len(events)}")
    if events:
        print(f"    First event: {events[0]['offset']} ({events[0]['size']}B) | Last event: {events[-1]['offset']} ({events[-1]['size']}B)")


if __name__ == "__main__":
    main()
