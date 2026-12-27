# Harvest Moon: Friends of Mineral Town (`A4NI`) — Mods, Mod Studio & Android Launcher

Kumpulan **source code mod (`.ips`)**, **editor visual `FoMT Mod Studio`**, **tools ekstraksi/patching**, dan **Android Launcher `v2.1` offline** untuk *Harvest Moon: Friends of Mineral Town* versi Bahasa Indonesia (`A4NI`).

> **Catatan Hak Cipta (Disclaimer):**
> Repository ini **tidak menyertakan** file ROM `.gba`, file save `.sav`, hasil disassembly ROM, maupun file `.apk` yang berisi ROM. Pengguna wajib menggunakan file ROM `A4NI` milik sendiri yang diperoleh secara legal.

---

## Fitur Utama

### 1. Built-in Mod (`.ips`) — 0 Bentrok Antar Mod Utama
| Mod | File Patch | Deskripsi |
| :--- | :--- | :--- |
| **Stamina, Fatigue & Air HUD (In-Game v7)** | [`patches/fomt_stamina_hud.ips`](patches/fomt_stamina_hud.ips) | HUD bingkai kayu/krem penuh **`64×32`** (`OAM[127]`, tanpa tambahan tile VRAM/OAM) menampilkan **Stamina**, **Fatigue** (`bits 16..22`, fix bitshift `0x0800E4FC`), dan **Air Siram** (`bits 23..30`, ikon tetesan air). Membaca pointer `Farmer*` dinamis, bebas kedip, dan otomatis tersembunyi di menu/dialog/title screen. |
| **Nuansa Indonesia v1** | [`patches/fomt_nuansa_id.ips`](patches/fomt_nuansa_id.ips) | Merapikan 171 nama & deskripsi item/masakan Nusantara dengan bahasa santai (*word-wrap* ≤ 27 karakter/baris), mengganti mata uang **`G` → `Rp`** (4 slot dinamis, 69 harga Shipping Bin, 11 biaya upgrade), memperbaiki nama tempat/jam buka toko, dan menghaluskan dialog toko. Nama NPC tetap asli. |
| **Waktu Lebih Santai (`1.52×`)** | [`patches/fomt_waktu_santai.ips`](patches/fomt_waktu_santai.ips) | Memperlambat laju jam game dari `25` → `38` frame/menit (`0x017E3E` & `0x01EBE6`) tanpa mengubah harga jual maupun biaya stamina. |
| **Example Mod** | [`patches/example_mod.ips`](patches/example_mod.ips) | Contoh patch teks ringan menggunakan `tools/build_mod_rom.py` (default **OFF**; otomatis terdeteksi bentrok oleh Launcher jika diaktifkan bersama Nuansa ID/HUD v7). |

### 2. Android Launcher `v2.1.0` (`launcher-android/`)
- Berbasis **mGBA WebAssembly single-thread** (`@wasm-gaming/mgba-wasm`), tanpa butuh `SharedArrayBuffer`/COOP/COEP di Android WebView.
- **Mod Loader (`.ips`) Permanen:** toggle ON/OFF, pengaturan kontrol, dan file `.ips` hasil import tersimpan otomatis di `AndroidSave` (`launcher_config.json` + `mod_<id>.ips`).
- **Detektor Bentrok `.ips` Otomatis:** memeriksa overlap byte antar mod aktif sebelum game dimulai (mengabaikan checksum `0xBD` yang identik).
- **Save State 3 Slot + Thumbnail Preview** (tersedia di tab Save & State dan modal in-game).
- **Auto-Backup `.sav` Bergilir (3 Snapshot)** otomatis setiap kali `sram.bin` berubah, plus **Import & Export `.sav`/`.srm`** (32/64/128 KB).
- **Fast Forward (`1×` / `2×` / `3×`)** dengan pembuangan audio aman + pengaturan **ukuran (`80%–120%`)** dan **transparansi (`30%–100%`)** tombol virtual.
- **Penyimpanan Save Stabil:** fixed local port (`127.0.0.1:48271`), native bridge `AndroidSave`, serta fix *frame-0 SRAM wipe* (`applySramSafe()`).

### 3. `FoMT Mod Studio` (`launcher-android/app/src/main/assets/web/studio.html`)
- Editor visual offline untuk membuat mod `.ips` tanpa coding:
  - **171 Item** (nama & deskripsi + *auto-wrap* 27 karakter + preview kotak item GBA)
  - **3.083 String Dialog & UI** terverifikasi pointer (otomatis repoint ke zona aman `0x770000+`)
  - **Preset QoL** (kecepatan jam `1.0×`–`2.0×` / custom & label mata uang dinamis `Rp`/`G`/`Rb`)
  - **Save/Load Project `.json`**, **1-Klik Pasang ke Launcher**, dan **Export `.ips`** bebas bentrok dengan HUD v7 & Nuansa Indonesia v1.

---

## Struktur Repository

```text
hm-fomt-a4ni-mods/
├── patches/              # File patch .ips siap pakai (tanpa ROM)
├── mods/
│   ├── stamina_hud/      # Source C + THUMB ASM untuk Stamina, Fatigue & Air HUD v7
│   ├── nuansa_id/        # Builder Python untuk paket Nuansa Indonesia v1
│   ├── waktu_santai/     # Builder Python untuk mod Waktu Lebih Santai (1.52×)
│   └── example_mod.json  # Contoh spesifikasi mod JSON
├── src_mod_c/            # Modul C freestanding GBA (stamina, crops, economy)
├── tools/                # Script ekstraksi, IPS builder & build_studio_data.py
├── launcher-android/     # Source Android Launcher v2.1 + FoMT Mod Studio
└── docs/                 # Dokumen arsitektur & roadmap v2.0 (Fase 1–4 selesai)
```

---

## Cara Build

### A. Build Ulang Mod `.ips` & Dataset Studio
Siapkan `arm-none-eabi-gcc`, `arm-none-eabi-binutils`, dan Python 3, lalu letakkan ROM `A4NI` milikmu di `rom/baserom_a4ni.gba` (diabaikan oleh `.gitignore`):

```bash
# Build Stamina, Fatigue & Air HUD v7
python3 mods/stamina_hud/build_ips.py

# Build Nuansa Indonesia v1
python3 mods/nuansa_id/build_nuansa_id.py

# Build Waktu Lebih Santai (1.52x)
python3 mods/waktu_santai/build_ips.py

# Generate dataset offline FoMT Mod Studio
python3 tools/build_studio_data.py
```

### B. Build Android Launcher APK (Offline SDK Pipeline)
Letakkan ROM `A4NI` milikmu di `launcher-android/app/src/main/assets/web/game.gba` (tidak ikut ke Git), pastikan `ANDROID_HOME` mengarah ke Android SDK (API 35 + Build-Tools 35.0.0), lalu jalankan:

```bash
bash launcher-android/build_apk.sh
```

Output: `launcher-android/FoMT-Launcher-A4NI-debug.apk` (`v2.1.0`, `versionCode=10`).

---

## Status Fase
Lihat [`docs/UPDATE_V2_PLAN.md`](docs/UPDATE_V2_PLAN.md):
- **Fase 1:** Paket Nuansa Indonesia v1 — ✅ **Selesai**
- **Fase 2:** Waktu Lebih Santai (`1.52×`) & Stamina/Fatigue/Air HUD v7 — ✅ **Selesai**
- **Fase 3:** Android Launcher `v2.0` (persistensi mod, 3 slot state + thumbnail, auto-backup `.sav`, fast forward, deteksi bentrok `.ips`) — ✅ **Selesai**
- **Fase 4:** `FoMT Mod Studio` (editor visual 171 item, 3.083 string, preset QoL, 1-klik export `.ips`) — ✅ **Selesai**

---

## Kredit & Referensi
- [`@wasm-gaming/mgba-wasm`](https://www.npmjs.com/package/@wasm-gaming/mgba-wasm) — single-threaded mGBA WebAssembly core.
- [`Denisovich728/FIO-DECOMP-HMFOMT`](https://github.com/Denisovich728/FIO-DECOMP-HMFOMT) — referensi simbol fungsi untuk analisis versi `A4NE`/`A4NI`.
