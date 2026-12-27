# Harvest Moon: Friends of Mineral Town (`A4NI`) — Mods & Android Launcher

Kumpulan **source code mod (`.ips`)**, **tools ekstraksi/patching**, dan **Android Launcher offline** untuk *Harvest Moon: Friends of Mineral Town* versi Bahasa Indonesia (`A4NI`).

> **Catatan Hak Cipta (Disclaimer):**
> Repository ini **tidak menyertakan** file ROM `.gba`, file save `.sav`, hasil disassembly ROM, maupun file `.apk` yang berisi ROM. Pengguna wajib menggunakan file ROM `A4NI` milik sendiri yang diperoleh secara legal.

---

## Fitur Utama

### 1. Built-in Mod (`.ips`)
| Mod | File Patch | Deskripsi |
| :--- | :--- | :--- |
| **Stamina & Fatigue Bar (In-Game v6)** | [`patches/fomt_stamina_hud.ips`](patches/fomt_stamina_hud.ips) | Bar Stamina & Fatigue bergaya bingkai kayu/krem asli game. Membaca pointer `Farmer*` secara dinamis dari `Farmer_GetFatigue` (`0x0800E4FC`), mendukung semua save & Power Berry (`150..250`), bebas kedip, dan otomatis tersembunyi di menu/dialog/title screen. |
| **Nuansa Indonesia v1** | [`patches/fomt_nuansa_id.ips`](patches/fomt_nuansa_id.ips) | Merapikan 171 nama & deskripsi item/masakan Nusantara dengan bahasa santai (*word-wrap* ≤ 27 karakter/baris), mengganti mata uang **`G` → `Rp`** (4 slot dinamis, 69 daftar harga Shipping Bin, 11 biaya upgrade), memperbaiki nama tempat/jam buka toko, dan menghaluskan dialog toko. Nama NPC tetap asli. |
| **Example Mod** | [`patches/example_mod.ips`](patches/example_mod.ips) | Contoh patch teks ringan menggunakan `tools/build_mod_rom.py`. |

### 2. Android Launcher (`launcher-android/`)
- Berbasis **mGBA WebAssembly single-thread** (`@wasm-gaming/mgba-wasm`), tanpa butuh `SharedArrayBuffer`/COOP/COEP di Android WebView.
- **Mod Loader (`.ips`)** bawaan & import custom `.ips` langsung di aplikasi.
- **Penyimpanan Save Stabil:** fixed local port (`127.0.0.1:48271`), native bridge `AndroidSave` (`getFilesDir()/saves/`), serta perbaikan bug *frame-0 SRAM wipe* di `mgba.core.js` (`applySramSafe()`).
- **Import & Export `.sav` / `.srm`** (mendukung dump 32 KB / 64 KB / 128 KB dari MyBoy, VBA, mGBA, RetroArch).
- **Save State cepat**, tombol sentuh virtual GBA, mute toggle, dan opsi HUD HTML overlay.

---

## Struktur Repository

```text
hm-fomt-a4ni-mods/
├── patches/              # File patch .ips siap pakai (tanpa ROM)
├── mods/
│   ├── stamina_hud/      # Source C + THUMB ASM untuk Stamina & Fatigue HUD v6
│   ├── nuansa_id/        # Builder Python untuk paket Nuansa Indonesia v1
│   └── example_mod.json  # Contoh spesifikasi mod JSON
├── src_mod_c/            # Modul C freestanding GBA (stamina, crops, economy)
├── tools/                # Script ekstraksi & IPS builder
├── launcher-android/     # Source Android Launcher (Java, WebView, mGBA WASM)
└── docs/                 # Dokumen arsitektur & roadmap v2.0
```

---

## Cara Build

### A. Build Ulang Mod `.ips`
Siapkan `arm-none-eabi-gcc`, `arm-none-eabi-binutils`, dan Python 3, lalu letakkan ROM `A4NI` milikmu di `rom/baserom_a4ni.gba` (diabaikan oleh `.gitignore`):

```bash
# Build Stamina & Fatigue HUD v6
python3 mods/stamina_hud/build_ips.py

# Build Nuansa Indonesia v1
python3 mods/nuansa_id/build_nuansa_id.py

# Atau build mod berbasis JSON
python3 tools/build_mod_rom.py --mod mods/example_mod.json --out build/out.gba --ips build/out.ips
```

### B. Build Android Launcher APK (Offline SDK Pipeline)
Letakkan ROM `A4NI` milikmu di `launcher-android/app/src/main/assets/web/game.gba` (tidak ikut ke Git), pastikan `ANDROID_HOME` mengarah ke Android SDK (API 35 + Build-Tools 35.0.0), lalu jalankan:

```bash
bash launcher-android/build_apk.sh
```

Output: `launcher-android/FoMT-Launcher-A4NI-debug.apk`.

---

## Roadmap
Lihat [`docs/UPDATE_V2_PLAN.md`](docs/UPDATE_V2_PLAN.md) untuk rencana selanjutnya:
- **Fase 2:** Mod waktu lebih santai & Stamina HUD v7 (indikator air penyiram).
- **Fase 3:** Launcher Android `v2.0` (persistensi mod, 3 slot save state + thumbnail, auto-backup `.sav`, fast forward, deteksi bentrok `.ips`).
- **Fase 4:** `FoMT Mod Studio` (editor visual teks, item, dan preset untuk export `.ips` tanpa coding).

---

## Kredit & Referensi
- [`@wasm-gaming/mgba-wasm`](https://www.npmjs.com/package/@wasm-gaming/mgba-wasm) — single-threaded mGBA WebAssembly core.
- [`Denisovich728/FIO-DECOMP-HMFOMT`](https://github.com/Denisovich728/FIO-DECOMP-HMFOMT) — referensi simbol fungsi untuk analisis versi `A4NE`/`A4NI`.
