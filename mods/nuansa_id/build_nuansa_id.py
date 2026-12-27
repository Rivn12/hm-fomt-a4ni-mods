#!/usr/bin/env python3
"""
Builds fomt_nuansa_id.ips — Fase 1: Harvest Moon Desa Mineral (Nuansa Indonesia)
User preferences:
  - Bahasa Indonesia santai & hangat ("aku/kamu", "yuk")
  - Nama NPC tetap asli (Popuri, Elli, Ann, Mary, Karen, dll.)
  - Mata uang diganti G -> Rp (harga & gameplay tetap original)
  - 171 item & masakan Nusantara dirapikan (bebas typo & campur Inggris)
  - Nama tempat & info toko dirapikan (termasuk fix jam buka Poultry Farm & Bar Aja)
  - Lokasi ROM payload: 0x08762000+ (bebas bentrok dengan Stamina HUD v6 @ 0x0875C244)
"""

import os
import struct
import json

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(os.path.dirname(MOD_DIR))
ROM_IN = os.path.join(BASE_DIR, "rom", "baserom_a4ni.gba")
OUT_DIR = os.path.join(BASE_DIR, "build")
ROM_OUT = os.path.join(OUT_DIR, "fomt_nuansa_id_test.gba")
IPS_OUT = os.path.join(OUT_DIR, "fomt_nuansa_id.ips")

ITEMS_TABLE_OFF = 0x0EDCD8
ITEM_STRUCT_SIZE = 16
TAIL_START = 0x762000  # Verified free 0xFF tail, far from Stamina HUD v6 (0x75C244..0x75CBD0)


def align4(n: int) -> int:
    return (n + 3) & ~3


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


def enc_str(text: str) -> bytes:
    return text.encode("cp932", errors="replace") + b"\x00"


def wrap_desc(text: str, width: int = 27) -> str:
    """Wrap each body line cleanly at word boundaries to fit GBA item box."""
    import textwrap
    lines = text.split("\r\n")
    out = [lines[0]]  # keep title line intact
    for line in lines[1:]:
        if len(line) <= width:
            out.append(line)
        else:
            out.extend(textwrap.wrap(line, width=width, break_long_words=False))
    if len(out) > 3:
        out = [out[0], out[1], " ".join(out[2:])[:width]]
    return "\r\n".join(out)


# ---------------------------------------------------------------------------
# 171 Item & Masakan Nusantara (gaya santai, <= 26 karakter/baris)
# Format: id -> (name, description_without_title_or_full_desc)
# Note: in FoMT, item description starts with the name line, then 1-2 lines.
# ---------------------------------------------------------------------------
ITEM_OVERRIDES: dict[int, tuple[str, str]] = {
    0:   ("Lobak", "Lobak\r\nEnak dimakan atau dijual."),
    1:   ("Kentang", "Kentang\r\nBisa dimasak atau dijual."),
    2:   ("Mentimun", "Mentimun\r\nSegar banget! Bisa dijual."),
    3:   ("Stroberi", "Stroberi\r\nManis segar! Bisa dijual."),
    4:   ("Kubis", "Kubis\r\nSayur renyah hasil kebun."),
    5:   ("Tomat", "Tomat\r\nMerah segar dari kebunmu."),
    6:   ("Jagung", "Jagung\r\nManis buat dibakar/dijual."),
    7:   ("Bawang", "Bawang\r\nBumbu wajib buat masakan."),
    8:   ("Labu", "Labu\r\nBesar manis, pas buat kue."),
    9:   ("Nanas", "Nanas\r\nManis asam, mahal dijual!"),
    10:  ("Terung", "Terung\r\nEnak buat tumis & balado."),
    11:  ("Wortel", "Wortel\r\nBagus buat mata & masakan."),
    12:  ("Ubi", "Ubi\r\nManis pulen, enak dibakar."),
    13:  ("Bayam", "Bayam\r\nSayur hijau biar makin kuat."),
    14:  ("Cabai Hijau", "Cabai Hijau\r\nSedap buat masakan pedas."),
    15:  ("Telur Reguler", "Telur Reguler\r\nDari ayam. Makan atau jual!"),
    16:  ("Telur Bagus", "Telur Bagus\r\nKualitas mantap dari ayam."),
    17:  ("Telur Terbaik", "Telur Terbaik\r\nSuper segar, mahal dijual!"),
    18:  ("Telur Emas", "Telur Emas\r\nTelur juara kontes ayam!"),
    19:  ("Telur P", "Telur P\r\nTelur langka kualitas P."),
    20:  ("Telur X", "Telur X\r\nTelur langka super mahal!"),
    21:  ("Telur Rebus", "Telur Rebus\r\nCelup telur di pemandian\r\nair panas biar matang!"),
    22:  ("Mayones (S)", "Mayones (S)\r\nHasil olahan telur di mesin."),
    23:  ("Mayones (M)", "Mayones (M)\r\nHasil olahan telur di mesin."),
    24:  ("Mayones (L)", "Mayones (L)\r\nHasil olahan telur di mesin."),
    25:  ("Mayones (G)", "Mayones (G)\r\nMayones kualitas emas!"),
    26:  ("Mayones (P)", "Mayones (P)\r\nMayones langka kualitas P."),
    27:  ("Mayones (X)", "Mayones (X)\r\nMayones langka super mahal!"),
    28:  ("Susu (S)", "Susu (S)\r\nSusu sapi segar & gurih."),
    29:  ("Susu (M)", "Susu (M)\r\nSusu sapi segar & gurih."),
    30:  ("Susu (L)", "Susu (L)\r\nSusu sapi ukuran besar!"),
    31:  ("Susu (G)", "Susu (G)\r\nSusu sapi kualitas emas!"),
    32:  ("Susu (P)", "Susu (P)\r\nSusu langka kualitas P."),
    33:  ("Susu (X)", "Susu (X)\r\nSusu langka super mahal!"),
    34:  ("Keju (S)", "Keju (S)\r\nOlahan susu di mesin keju."),
    35:  ("Keju (M)", "Keju (M)\r\nOlahan susu di mesin keju."),
    36:  ("Keju (L)", "Keju (L)\r\nOlahan susu di mesin keju."),
    37:  ("Keju (G)", "Keju (G)\r\nKeju kualitas emas!"),
    38:  ("Keju (P)", "Keju (P)\r\nKeju langka kualitas P."),
    39:  ("Keju (X)", "Keju (X)\r\nKeju langka super mahal!"),
    40:  ("Apel", "Apel\r\nSegar dari pohon kebunmu."),
    41:  ("Madu", "Madu\r\nManis alami dari lebah."),
    42:  ("Rebung Bambu", "Rebung Bambu\r\nDari bukit, enak ditumis."),
    43:  ("Anggur Liar", "Anggur Liar\r\nBuah segar dari bukit."),
    44:  ("Jamur", "Jamur\r\nDari bukit, aman dimakan."),
    45:  ("Jamur Beracun", "Jamur Beracun\r\nAwas, jangan dimakan ya!"),
    46:  ("Truffle", "Truffle\r\nJamur langka super mahal!"),
    47:  ("Rumput Biru", "Rumput Biru\r\nYuk makan buat nambah\r\nstaminamu!"),
    48:  ("Rumput Hijau", "Rumput Hijau\r\nMakan buat ngurangin rasa\r\nlelahmu."),
    49:  ("Rumput Merah", "Rumput Merah\r\nJangan dimakan, bahaya!"),
    50:  ("Rumput Kuning", "Rumput Kuning\r\nPulihin lelah, tapi kurangi\r\nsedikit staminamu."),
    51:  ("Rumput Jingga", "Rumput Jingga\r\nAman, tapi nggak ada efek\r\nke stamina atau lelah."),
    52:  ("Rumput Ungu", "Rumput Ungu\r\nBantu pulihin stamina dan\r\nrasa lelahmu."),
    53:  ("Rumput Nila", "Rumput Nila\r\nDari pantai, nambah stamina!"),
    54:  ("Rumput Hitam", "Rumput Hitam\r\nDari gua, pulihin stamina!"),
    55:  ("Rumput Putih", "Rumput Putih\r\nLangka! Pulihin banyak\r\nstamina & lelah."),
    56:  ("Bunga Wijaya", "Bunga Wijaya Kusuma\r\nMekar di malam musim panas."),
    57:  ("Tolak Angin", "Tolak Angin\r\nJamu andalan! Bikin stamina\r\nkamu balik lagi."),
    58:  ("Tolak Angin XL", "Tolak Angin XL\r\nDosis ekstra! Pulihin penuh\r\nstaminamu."),
    59:  ("Gantengin", "Gantengin\r\nJamu segar penghilang lelah!"),
    60:  ("Gantengin JRG", "Gantengin JRG\r\nHilangin semua rasa lelahmu!"),
    61:  ("Anggur Botol", "Anggur Botol\r\nDari kebun anggur Bukit Ibu."),
    62:  ("Jus Anggur", "Jus Anggur\r\nSegar dari anggur pilihan."),
    63:  ("Nasi Kepal", "Nasi Kepal\r\nPas buat bekal atau masak."),
    64:  ("Roti", "Roti\r\nBisa langsung dimakan atau\r\ndibuat resep lain."),
    65:  ("Minyak Goreng", "Minyak Goreng\r\nBahan wajib buat menggoreng."),
    66:  ("Tepung Terigu", "Tepung Terigu\r\nBahan dasar kue & mi."),
    67:  ("Bumbu Kari", "Bumbu Kari\r\nBikin masakan makin harum!"),
    68:  ("Bumbu Kue", "Bumbu Kue\r\nPas buat bikin aneka kue."),
    69:  ("Cokelat", "Cokelat\r\nManis, bikin suasana ceria!"),
    70:  ("Teh Hijau Asli", "Teh Hijau Asli\r\nHadiah pesta teh Kurcaci."),
    71:  ("Apel SUGDW", "Apel SUGDW\r\nApel istimewa langka super\r\nlezat!"),
    72:  ("Apel HMSGB", "Apel HMSGB\r\nApel istimewa manis & cantik!"),
    73:  ("Apel AEPFE", "Apel AEPFE\r\nApel istimewa murni & segar!"),
    74:  ("Tepung Gandum", "Tepung Gandum\r\nBuat bikin mi & keripik."),
    75:  ("Jus Anggur Liar", "Jus Anggur Liar\r\nManis segar dari bukit."),
    76:  ("Lalap Segar", "Lalap Segar\r\nSayur renyah khas Nusantara!"),
    77:  ("Nasi Kari", "Nasi Kari\r\nHangat gurih, bikin kenyang!"),
    78:  ("Sayur Sop", "Sayur Sop\r\nKuah hangat menyegarkan."),
    79:  ("Sup Miso", "Sup Miso\r\nGurih hangat buat makan."),
    80:  ("Capcay Tumis", "Capcay Tumis\r\nTumisan sayur sehat & sedap!"),
    81:  ("Nasi Goreng", "Nasi Goreng\r\nAndalan malam, enak banget!"),
    82:  ("Martabak Sayur", "Martabak Sayur\r\nGurih renyah isi sayuran."),
    83:  ("Roti Isi", "Roti Isi\r\nPraktis buat bekal kerja."),
    84:  ("Jus Buah", "Jus Buah\r\nSegar diminum habis nyangkul!"),
    85:  ("Jus Sayuran", "Jus Sayuran\r\nSehat banget buat tubuhmu."),
    86:  ("Es Campur", "Es Campur\r\nManis segar khas Indonesia!"),
    87:  ("Es Cendol", "Es Cendol\r\nSegar legit gula aren!"),
    88:  ("Jus Sayur Susu", "Jus Sayur Susu\r\nCampuran sayur & susu segar."),
    89:  ("Jus Campur Susu", "Jus Campur Susu\r\nBuah, sayur, & susu segar!"),
    90:  ("Susu Stroberi", "Susu Stroberi\r\nManis creamy, favorit semua!"),
    91:  ("Selai Stroberi", "Selai Stroberi\r\nManis buat olesan roti."),
    92:  ("Jus Tomat", "Jus Tomat\r\nSegar diminum kapan aja."),
    93:  ("Acar Lobak", "Acar Lobak\r\nAsam segar bikin nagih!"),
    94:  ("Kentang Goreng", "Kentang Goreng\r\nGurih renyah, teman santai!"),
    95:  ("Acar Timun", "Acar Timun\r\nSegar buat teman makan."),
    96:  ("Saus Tomat", "Saus Tomat\r\nPelengkap pas buat gorengan."),
    97:  ("Popcorn", "Popcorn\r\nCemilan jagung yang renyah."),
    98:  ("Sereal Jagung", "Sereal Jagung\r\nPas banget buat sarapan."),
    99:  ("Jagung Bakar", "Jagung Bakar\r\nHarum manis ala pasar malam!"),
    100: ("Jus Nanas", "Jus Nanas\r\nSegar banget pas cuaca panas!"),
    101: ("Puding Labu", "Puding Labu\r\nLembut manis dari labu segar."),
    102: ("Labu Rebus", "Labu Rebus\r\nManis alami & mengenyangkan."),
    103: ("Terong Balado", "Terong Balado\r\nGurih pedas bikin lahap!"),
    104: ("Ubi Rebus", "Ubi Rebus\r\nPulen hangat buat sore hari."),
    105: ("Ubi Bakar", "Ubi Bakar\r\nManis legit aroma bakaran!"),
    106: ("Tumis Bayam", "Tumis Bayam\r\nSayur sehat & gampang dibuat."),
    107: ("Telur Orak-Arik", "Telur Orak-Arik\r\nMenu cepat kaya tenaga."),
    108: ("Telur Dadar", "Telur Dadar\r\nGurih lembut dari telur."),
    109: ("Nasi Telur Dadar", "Nasi Telur Dadar\r\nKenyang mantap sepanjang hari!"),
    110: ("Telur Matang", "Telur Matang\r\nTelur rebus hangat & bergizi."),
    111: ("Susu Hangat", "Susu Hangat\r\nNyaman diminum malam hari."),
    112: ("Mentega", "Mentega\r\nGurih buat olesan & masak."),
    113: ("Kue Keju", "Kue Keju\r\nLembut wangi dari keju segar."),
    114: ("Fondue Keju", "Fondue Keju\r\nKeju lumer gurih buat celup!"),
    115: ("Pai Apel", "Pai Apel\r\nHangat manis aroma kayu manis."),
    116: ("Selai Apel", "Selai Apel\r\nOlesan manis dari apel segar."),
    117: ("Dadar Apel", "Dadar Apel\r\nEmpuk manis isi potongan apel."),
    118: ("Nasi Jamur", "Nasi Jamur\r\nNasi pulen wangi jamur bukit."),
    119: ("Nasi Rebung", "Nasi Rebung\r\nNasi hangat campur rebung."),
    120: ("Nasi Truffle", "Nasi Truffle\r\nHidangan mewah aroma truffle!"),
    121: ("Sushi", "Sushi\r\nIkan segar dengan nasi cuka."),
    122: ("Roti Selai", "Roti Selai\r\nRoti lembut isi selai manis."),
    123: ("Roti Mentega", "Roti Mentega\r\nHangat gurih buat makan malam."),
    124: ("Roti Kismis", "Roti Kismis\r\nManis empuk tabur anggur."),
    125: ("Selai Anggur", "Selai Anggur\r\nManis segar dari anggur."),
    126: ("Roti Kari", "Roti Kari\r\nGurih hangat isi bumbu kari!"),
    127: ("Sashimi", "Sashimi\r\nIrisan ikan segar pilihan."),
    128: ("Ikan Bakar", "Ikan Bakar\r\nSedap wangi bakaran arang!"),
    129: ("Nasi Sushi", "Nasi Sushi\r\nNasi lengkap tabur ikan segar."),
    130: ("Pizza", "Pizza\r\nLumer keju, enak buat ramai!"),
    131: ("Mi Rebus", "Mi Rebus\r\nMi kuah hangat dari tepung."),
    132: ("Mi Kari", "Mi Kari\r\nMi gurih kuah bumbu kari!"),
    133: ("Mi Tempura", "Mi Tempura\r\nMi hangat tambah gorengan."),
    134: ("Mi Goreng", "Mi Goreng\r\nFavorit sejuta umat, enak!"),
    135: ("Mi Gandum", "Mi Gandum\r\nMi kenyal dari tepung gandum."),
    136: ("Mi Gandum Goreng", "Mi Gandum Goreng\r\nMi gandum tambah tempura."),
    137: ("Mi Gandum Spesial", "Mi Gandum Spesial\r\nHarum gurih bikin nagih!"),
    138: ("Keripik Gandum", "Keripik Gandum\r\nCemilan garing pas santai."),
    139: ("Kue Kering", "Kue Kering\r\nManis renyah buat teman teh."),
    140: ("Kue Cokelat Mini", "Kue Cokelat Mini\r\nKue kering manis rasa cokelat."),
    141: ("Tempura", "Tempura\r\nGorengan renyah super gurih!"),
    142: ("Es Krim", "Es Krim\r\nManis dingin bikin adem."),
    143: ("Kue Bolu", "Kue Bolu\r\nLembut manis pas buat pesta."),
    144: ("Kue Cokelat", "Kue Cokelat\r\nManis pekat, semua pasti suka!"),
    145: ("Teh Relaksasi", "Teh Relaksasi\r\nHarum menenangkan pikiran."),
    146: ("Roti Panggang", "Roti Panggang\r\nGaring luar, empuk di dalam."),
    147: ("Roti Telur", "Roti Telur\r\nSarapan manis gurih praktis."),
    148: ("Puding", "Puding\r\nLembut manis meleleh di mulut."),
    149: ("Sayur Asem", "Sayur Asem\r\nSegar gurih khas rumahan!"),
    150: ("Sate Bulan", "Sate Bulan\r\nCemilan khas festival bulan."),
    151: ("Kue Nasi", "Kue Nasi\r\nKue lembut buat tahun baru."),
    152: ("Kue Nasi Bakar", "Kue Nasi Bakar\r\nWangi manis aroma bakaran."),
    153: ("Jamu Dewi", "Jamu Dewi\r\nPulihin penuh stamina & lelah!"),
    154: ("Gosong", "Gosong\r\nYah, resepnya gagal. Coba lagi!"),
    155: ("Minuman Kacau", "Minuman Kacau\r\nYah, racikannya salah. Coba lagi!"),
    156: ("Minuman Kacau", "Minuman Kacau\r\nYah, racikannya salah. Coba lagi!"),
    157: ("Makanan Gosong", "Makanan Gosong\r\nYah, kebakar deh. Coba lagi!"),
    158: ("Roti Gosong", "Roti Gosong\r\nYah, rotinya gosong. Coba lagi!"),
    159: ("Mi Gosong", "Mi Gosong\r\nYah, minya gosong. Coba lagi!"),
    160: ("Ikan Kecil", "Ikan Kecil\r\nDari sungai/laut, bisa dijual."),
    161: ("Ikan Sedang", "Ikan Sedang\r\nDari sungai/laut, lumayan mahal!"),
    162: ("Ikan Besar", "Ikan Besar\r\nTangkapan mantap! Mahal dijual."),
    163: ("Nasi Kepal Bakar", "Nasi Kepal Bakar\r\nHarum gurih aroma bakaran!"),
    164: ("Nasi Tempura", "Nasi Tempura\r\nNasi hangat pakai gorengan."),
    165: ("Nasi Telur Ceplok", "Nasi Telur Ceplok\r\nSederhana tapi selalu nikmat!"),
    166: ("Bubur Nasi", "Bubur Nasi\r\nHangat lembut, ramah di perut."),
    167: ("Kue Dadar", "Kue Dadar\r\nEmpuk manis pas buat sarapan."),
    168: ("Stik Ikan", "Stik Ikan\r\nCemilan ikan renyah & gurih."),
    169: ("Kolak Ubi", "Kolak Ubi\r\nManis legit gula merah!"),
    170: ("Perkedel Kentang", "Perkedel Kentang\r\nGurih empuk khas Nusantara!"),
}

# ---------------------------------------------------------------------------
# String patches:
#   - Dynamic currency suffix G -> Rp (in-place 4-byte slot!)
#   - Place/shop descriptions (fix typos, fix opening hours, Indonesian names)
#   - Shipping price list (69 entries: G -> Rp + fix typos)
#   - Saibara/Gotz upgrade costs & friendly casual shop dialogue
# ---------------------------------------------------------------------------
INPLACE_PATCHES: dict[int, str] = {
    0x0FB834: "Rp",  # Sawi Ternak & Laporan penghasilan (2 ptrs)
    0x0FBF80: "Rp",  # Summary/Uang screen (1 ptr)
    0x0FDA78: "Rp",  # Harga Jualnya (2 ptrs)
    0x0FFCF4: "Rp",  # Harga jualnya (1 ptr)
}

REPOINT_PATCHES: dict[int, str] = {
    # --- Earnings screen label fix ---
    0x0FB91C: "Biaya",
    # --- Place / Shop descriptions (0x0FC804..0x0FD070) ---
    0x0FC804: "Perpustakaan Mary\r\nBanyak buku menarik di sini.",
    0x0FC82C: "Perpustakaan Mary\r\nBuka: 10AM-4PM\r\nTutup: Senin",
    0x0FC880: "Toko Kelontong\r\nJual bibit, ransel, & bahan\r\nmasak sehari-hari.",
    0x0FC8C4: "Toko Kelontong\r\nBuka: 9AM-5PM\r\nTutup: Selasa & Minggu",
    0x0FC8FC: "Klinik Desa\r\nCek kesehatan atau beli jamu\r\ndan obat di sini.",
    0x0FC928: "Klinik Desa\r\nBuka: 9AM-4PM\r\nTutup: Rabu",
    0x0FC95C: "Gereja\r\nTempat doa, pernikahan, &\r\nperayaan desa.",
    0x0FC99C: "Gereja\r\nBuka: 10AM-7PM",
    0x0FC9B4: "Bar Aja\r\nDuke & Manna jual jus dan\r\nanggur khas desa.",
    0x0FC9F0: "Bar Aja\r\nBuka: 10AM-12AM\r\nTutup: Sabtu",
    0x0FCA30: "Penginapan Doug\r\nAda makanan siang, minuman\r\nmalam, & telepon pesan.",
    0x0FCA88: "Penginapan Doug\r\nBuka tiap hari: 8AM-9PM",
    0x0FCAB4: "Rumah 7 Kurcaci\r\nPondok mungil di belakang\r\nGereja.",
    0x0FCAF0: "Rumah 7 Kurcaci\r\nBuka: 9AM-6PM",
    0x0FCB18: "Rumah Zack\r\nTempat Zack & Won (pedagang)\r\ntinggal.",
    0x0FCB5C: "Pondok Pantai Kai\r\nBuka khusus musim panas.",
    0x0FCB88: "Pondok Pantai Kai\r\nBuka: 11AM-1PM\r\n       5PM-7PM",
    0x0FCBC0: "Pandai Besi Saibara\r\nBisa upgrade alat & bikin\r\nperhiasan dari bijih tambang.",
    0x0FCC0C: "Pandai Besi Saibara\r\nBuka: 10AM-4PM\r\nTutup: Kamis",
    0x0FCC48: "Peternakan Yodel\r\nJual sapi, domba, & pakan.",
    0x0FCC6C: "Peternakan Yodel\r\nBuka: 10AM-3PM\r\nTutup: Senin",
    0x0FCC9C: "Peternakan Ayam\r\nJual ayam & pakan ternak.",
    0x0FCCBC: "Peternakan Ayam\r\nBuka: 11AM-4PM\r\nTutup: Minggu",
    0x0FCCEC: "Rumah Tukang Kayu\r\nGotz bisa bangun & renovasi\r\nrumah serta kandangmu.",
    0x0FCD2C: "Rumah Tukang Kayu\r\nBuka: 11AM-4PM\r\nTutup: Sabtu",
    0x0FCD64: "Gua Musim Dingin\r\nBanyak batu permata langka!",
    0x0FCD90: "Gua Musim Dingin",
    0x0FCD9C: "Gua Musim Semi\r\nTempat cari bijih tambang.",
    0x0FCDCC: "Gua Musim Semi",
    0x0FCDD8: "Pemandian Air Panas\r\nBerendam biar stamina balik!",
    0x0FCE08: "Pemandian Air Panas",
    0x0FCE18: "Desa Mineral Utara\r\nBanyak toko & rumah warga.",
    0x0FCE50: "Desa Mineral Utara",
    0x0FCE6C: "Belakang Gereja\r\nRumah 7 Kurcaci ada di sini.",
    0x0FCEB0: "Alun-Alun Mawar\r\nTempat festival desa digelar!",
    0x0FCED8: "Alun-Alun Mawar",
    0x0FCEE4: "Pantai Mineral\r\nPondok Kai buka musim panas.\r\nRumah Zack ada di sini.",
    0x0FCF38: "Desa Mineral Selatan\r\nPeternakan Yodel, Ayam, &\r\nPandai Besi ada di sini.",
    0x0FCF8C: "Desa Mineral Selatan",
    0x0FCFA8: "Hutan Desa\r\nRumah Tukang Kayu ada di sini.",
    0x0FCFD4: "Hutan Desa",
    0x0FCFDC: "Puncak Bukit Ibu\r\nPemandangan desa paling indah!",
    0x0FD014: "Puncak Bukit Ibu",
    0x0FD02C: "Bukit Ibu\r\nDewi Panen tinggal di sekitar\r\nair terjun ini.",
    0x0FD070: "Bukit Ibu",

    # --- Friendly casual shop/upgrade dialogues ---
    0x0FDA7C: "Maaf ya, uang kamu belum\r\ncukup buat ini.\x05",
    0x0FE988: "Uang kamu belum cukup nih!\x05",
    0x0FEB18: "Spaghetti\r\nMi ala Italia yang gurih.",
    0x0FEB3C: "Es Serut\r\nEs serut manis sirup segar!",
    0x0FEBEC: "Waduh, uang kamu belum cukup\r\nbuat pesan ini.\x05",
    0x0FEC14: "Kalau lapar, mampir lagi ya!\x05",
    0x0FECC0: "Biaya pembuatan:\r\nUang   Rp 20.000\r\nBatu   Adamantite",
    0x0FED2C: "Biaya pembuatan:\r\nUang   Rp 1.000\r\nBatu   Orichalc",
    0x0FEE68: "Untuk ini kamu butuh batu\r\nAdamantite dan uang Rp 20.000.\x05\x0cUang kamu belum cukup nih,\r\nkumpulin dulu yuk!\x05",
    0x0FEED8: "Untuk ini kamu butuh batu\r\nOrichalc dan uang Rp 1.000.\x05\x0cUang kamu belum cukup nih,\r\nkumpulin dulu yuk!\x05",
    0x0FEFAC: "Untuk ini kamu butuh batu\r\nAdamantite dan uang Rp 20.000.\x05\x0cBatunya belum ada ya? Bisa\r\nkamu cari di gua tambang!\x05",
    0x0FF040: "Untuk ini kamu butuh batu\r\nOrichalc dan uang Rp 1.000.\x05\x0cBatunya belum ada ya? Bisa\r\nkamu cari di gua tambang!\x05",
    0x0FF1A0: "Makasih banyak ya!\x05",
    0x0FF1B0: "Makasih ya! Ranselmu penuh,\r\njadi nanti Gray antar ke\r\nrumahmu.\x05",
    0x0FF240: "Siap dikerjain! Tunggu ya!\x05",
    0x0FF2EC: "Belum ada batu yang bisa\r\ndipakai. Coba cari dulu di\r\ngua tambang ya!\x05",
    0x0FF384: "Biaya renovasi rumah:\r\nUang    Rp 3.000\r\nKayu    200 potong",
    0x0FF3CC: "Biaya renovasi rumah:\r\nUang    Rp 10.000\r\nKayu    700 potong",
    0x0FF420: "Biaya pembangunan:\r\nUang    Rp 30.000\r\nKayu    580 potong",
    0x0FF474: "Biaya Kandang Ayam:\r\nUang    Rp 5.000\r\nKayu    420 potong",
    0x0FF4D0: "Biaya pembangunan:\r\nUang    Rp 6.800\r\nKayu    500 potong",
    0x0FF520: "Biaya pembangunan:\r\nUang    Rp 100.000.000\r\nKayu    999 potong",
    0x0FF5B8: "Uang    Rp 25.000\r\nKayu    300 potong",
    0x0FF610: "Uang    Rp 20.000\r\nKayu    500 potong",
    0x0FF664: "Uang    Rp 10.000\r\nKayu    200 potong",
    0x0FFD3C: "Uang kamu belum cukup nih!\x05",

    # --- Shipping Bin price list (0x10BCA0..0x10C10C) — exact prices, currency Rp ---
    0x10BCA0: "Lobak       Rp 60",
    0x10BCAC: "Kentang     Rp 80",
    0x10BCB8: "Mentimun    Rp 60",
    0x10BCC8: "Stroberi    Rp 30",
    0x10BCD8: "Kubis       Rp 250",
    0x10BCE8: "Tomat       Rp 60",
    0x10BCF4: "Jagung      Rp 100",
    0x10BD00: "Bawang      Rp 80",
    0x10BD0C: "Labu        Rp 250",
    0x10BD1C: "Nanas       Rp 500",
    0x10BD2C: "Terung      Rp 80",
    0x10BD3C: "Wortel      Rp 60",
    0x10BD48: "Ubi         Rp 120",
    0x10BD5C: "Bayam       Rp 80",
    0x10BD6C: "Cabai Hijau Rp 40",
    0x10BD78: "Telur       Rp 50",
    0x10BD84: "Telur Rebus Rp 80",
    0x10BD98: "Telur Emas  Rp 150",
    0x10BDAC: "Mayones (S) Rp 100",
    0x10BDC4: "Mayones (M) Rp 150",
    0x10BDDC: "Mayones (L) Rp 200",
    0x10BDF4: "Susu (S)    Rp 100",
    0x10BE04: "Susu (M)    Rp 150",
    0x10BE14: "Susu (L)    Rp 200",
    0x10BE24: "Keju (S)    Rp 300",
    0x10BE38: "Keju (M)    Rp 400",
    0x10BE4C: "Keju (L)    Rp 500",
    0x10BE60: "Wol (S)     Rp 100",
    0x10BE70: "Wol (M)     Rp 400",
    0x10BE80: "Wol (L)     Rp 500",
    0x10BE90: "Benang (S)  Rp 300",
    0x10BEA0: "Benang (M)  Rp 700",
    0x10BEB0: "Benang (L)  Rp 800",
    0x10BEC0: "Ikan Kecil  Rp 50",
    0x10BED0: "Ikan Sedang Rp 120",
    0x10BEE4: "Ikan Besar  Rp 200",
    0x10BEF8: "Apel        Rp 50",
    0x10BF04: "Madu        Rp 50",
    0x10BF10: "Rebung      Rp 50",
    0x10BF24: "Anggur Liar Rp 50",
    0x10BF38: "Jamur       Rp 70",
    0x10BF48: "Jamur Racun Rp 100",
    0x10BF64: "Truffle     Rp 500",
    0x10BF74: "R. Biru     Rp 100",
    0x10BF88: "R. Hijau    Rp 100",
    0x10BF9C: "R. Merah    Rp 110",
    0x10BFAC: "R. Kuning   Rp 120",
    0x10BFC0: "R. Jingga   Rp 100",
    0x10BFD4: "R. Ungu     Rp 120",
    0x10BFE8: "R. Nila     Rp 100",
    0x10BFFC: "R. Hitam    Rp 10",
    0x10C010: "R. Putih    Rp 150",
    0x10C024: "Sampah      Rp 1",
    0x10C034: "Tembaga     Rp 15",
    0x10C040: "Perak       Rp 20",
    0x10C04C: "Emas        Rp 25",
    0x10C058: "Mystrile    Rp 40",
    0x10C068: "Orichalc    Rp 50",
    0x10C078: "Adamantite  Rp 50",
    0x10C088: "Amethyst    Rp 60",
    0x10C098: "Agate       Rp 62",
    0x10C0A4: "Fluorite    Rp 65",
    0x10C0B4: "Peridot     Rp 68",
    0x10C0C4: "Topaz       Rp 75",
    0x10C0D0: "Ruby        Rp 78",
    0x10C0DC: "Emerald     Rp 80",
    0x10C0EC: "Diamond     Rp 100",
    0x10C0FC: "Moon Stone  Rp 55",
    0x10C10C: "Sand Rose   Rp 60",

    0x112B38: "\u30fbHarganya Rp 1.000, juga ",
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    orig = open(ROM_IN, "rb").read()
    modded = bytearray(orig)
    cursor = align4(TAIL_START)

    # Verify target tail region is clean 0xFF
    assert all(b == 0xFF for b in orig[cursor:cursor + 0x10000]), "Tail space at 0x762000 not empty!"

    # Build fast index of aligned u32 pointers in ROM
    ptr_index: dict[int, list[int]] = {}
    for j in range(0, len(orig) - 4, 4):
        v = struct.unpack_from("<I", orig, j)[0]
        if 0x080E8000 <= v < 0x08116000:
            ptr_index.setdefault(v, []).append(j)

    # 1. Item names & descriptions (repoint directly inside item table — 100% safe!)
    assert len(ITEM_OVERRIDES) == 171
    for item_id, (name, desc) in sorted(ITEM_OVERRIDES.items()):
        so = ITEMS_TABLE_OFF + item_id * ITEM_STRUCT_SIZE
        nb = enc_str(name)
        db = enc_str(wrap_desc(desc, 27))
        n_off = cursor
        modded[n_off:n_off + len(nb)] = nb
        cursor = align4(n_off + len(nb))
        d_off = cursor
        modded[d_off:d_off + len(db)] = db
        cursor = align4(d_off + len(db))
        struct.pack_into("<I", modded, so, 0x08000000 + n_off)
        struct.pack_into("<I", modded, so + 12, 0x08000000 + d_off)

    # 2. In-place patches (4-byte currency suffix 'G\0\0\0' -> 'Rp\0\0')
    for off, text in INPLACE_PATCHES.items():
        end = orig.find(b"\x00", off)
        nb = enc_str(text)
        assert end != -1 and len(nb) <= 4, f"In-place overflow @ {hex(off)}"
        modded[off:off + 4] = nb.ljust(4, b"\x00")

    # 3. Repointed string patches (verify pointer refs > 0 against original ROM!)
    updated_strings = 0
    total_refs = 0
    for off, text in sorted(REPOINT_PATCHES.items()):
        old_ptr = 0x08000000 + off
        refs = ptr_index.get(old_ptr, [])
        if not refs:
            raise RuntimeError(f"No aligned pointer ref found for 0x{off:06X} ({text[:20]!r})")
        nb = enc_str(text)
        new_off = cursor
        if new_off + len(nb) > len(modded):
            raise RuntimeError("Out of free ROM space!")
        modded[new_off:new_off + len(nb)] = nb
        cursor = align4(new_off + len(nb))
        new_ptr_b = struct.pack("<I", 0x08000000 + new_off)
        for r in refs:
            modded[r:r + 4] = new_ptr_b
            total_refs += 1
        updated_strings += 1

    chk = fix_gba_checksum(modded)
    with open(ROM_OUT, "wb") as f:
        f.write(modded)

    ips = make_ips(orig, bytes(modded))
    with open(IPS_OUT, "wb") as f:
        f.write(ips)

    used = cursor - TAIL_START
    print(f"[+] Items updated:   {len(ITEM_OVERRIDES)} (names + descriptions)")
    print(f"[+] Currency Rp:     {len(INPLACE_PATCHES)} dynamic slots + 69 shipping + 11 upgrade costs")
    print(f"[+] Strings repoint: {updated_strings} ({total_refs} pointer refs updated)")
    print(f"[+] Tail space used: {used:,} bytes (0x{TAIL_START:06X}..0x{cursor:06X})")
    print(f"[+] Checksum fixed:  0x{chk:02X}")
    print(f"[+] Output IPS:      {IPS_OUT} ({len(ips):,} bytes)")
    print(f"[+] Output ROM:      {ROM_OUT}")


if __name__ == "__main__":
    main()
