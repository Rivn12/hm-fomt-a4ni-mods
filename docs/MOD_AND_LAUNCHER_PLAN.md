# Harvest Moon: Friends of Mineral Town (`A4NI`) — Rencana & Arsitektur Mod + Launcher

Dokumen ini merangkum status proyek saat ini, akar masalah teknis yang sudah diperbaiki, serta roadmap pengembangan selanjutnya.

---

## 1. Status Selesai ✅

### A. Dekompilasi & Ekstraksi (`hm-fomt-decomp/`)
- ROM target: **`HMBYNULI.GBA` (`A4NI`, 8 MB, Bahasa Indonesia)** — SHA-1 `93b9651e1718a6108b4438ec809931c7d12bca2d`.
- **441,488 baris** disassembly ARMv4T/THUMB (12 subsistem + boot vector) di `extracted/asm/`.
- Ekstraksi data ke JSON:
  - `extracted/strings_a4ni.json` — **3,836** string/dialog.
  - `extracted/items_a4ni.json` — **171** item lengkap dengan offset, pointer, atribut.
  - `extracted/npcs_a4ni.json` — **42** NPC.
  - `extracted/maps_table.json` — **66** entri peta.
  - `extracted/events_index_a4ni.json` — **664** container event `RIFF SCR `.
- Toolchain C/ASM GBA (`arm-none-eabi-gcc`) & IPS builder (`tools/build_mod_rom.py`).

### B. Mod In-Game Stamina & Fatigue HUD v5 (`fomt_stamina_hud.ips`)
- Hook di **`0x08009834`** (`OamReset`) tepat setelah flush hardware OAM.
- Memakai OBJ VRAM **`0x06017000`** (tile `896..927`) & Palette Bank **`9`** (`0x05000320`), `OAM[127]`.
- Gaya bingkai kayu + krem perkamen sesuai UI game.
- **Auto-hide** lewat pengecekan hardware `(REG_DISPCNT & 0x7F00U) == 0x3F00U`:
  - Tampil hanya saat free-roam (`0x3F40`).
  - Otomatis sembunyi di menu Alat/Benda/Diari (`0x7740`), dialog (`0x7F40`), title/peta/status (`0x1F40`), dan fade (`0x0080`).
- **Bebas kedip** saat stamina berkurang karena frame statis di-pre-render (`k_hud_base[192]`) dan hanya isi bar & angka yang ditambal (~200 siklus CPU).

### C. Perbaikan Penyimpanan Save (v1.3.0)
- **Root cause #1 (sudah diperbaiki di v1.1.0):** port acak membuat origin WebView berubah setiap buka aplikasi → dikunci ke `127.0.0.1:48271` + bridge native `window.AndroidSave` (`getFilesDir()/saves/`).
- **Root cause #2 (ditemukan & diperbaiki di v1.3.0):** di `@wasm-gaming/mgba-wasm`, memanggil `mod._mgbawasm_sram_load()` pada **frame 0** (sebelum core menjalankan frame pertama untuk menginisialisasi chip `SRAM_V113` 32 KB) mengembalikan `1` tetapi **seluruh SRAM langsung terhapus ke `0xFF` pada frame 1**!
  - **Solusi:** jalankan **1 frame dummy** (`_mgbawasm_run_frame()`), muat `sram.bin` (`_mgbawasm_sram_load()`), lalu lakukan **`_mgbawasm_reset()`** agar game boot dari awal membaca save slot yang sudah terisi.
- **Fitur baru v1.3.0:**
  - **Import `.sav` / `.srm`** (otomatis mendukung file 32 KB & 64 KB dari MyBoy / VBA / mGBA PC / RetroArch).
  - **Export `.sav`** untuk backup atau pindah save antar perangkat.
  - Indikator status save aktif langsung di layar Launcher.

---

## 2. Roadmap Tahap Selanjutnya

1. **Verifikasi Pengguna (v1.3.0)**
   - Import file `.sav` GBA milik pengguna → buka menu **Lanjut / Data 1** → main → simpan → tutup penuh aplikasi → buka ulang.
   - Uji `fomt_stamina_hud.ips` v5 saat nyangkul/kapak & keluar-masuk rumah/tambang/kota.
2. **Mod Pack Tambahan (`.ips`)**
   - Mod **Auto-Gem of Truth** (opsional angka resmi game).
   - Mod **Stamina Multiplier / Hemat Energi** (patch dari `src_mod_c/player_stamina.c`).
   - Mod **Harga Jual / Shipping Bin Multiplier** (`src_mod_c/economy_shipping.c`).
   - Mod **Kecepatan Lari & Waktu Melambat**.
3. **Aplikasi Pembuat Mod (`FoMT Mod Studio`)**
   - Web App / Android UI yang membaca `strings_a4ni.json`, `items_a4ni.json`, dan `npcs_a4ni.json`.
   - Editor visual: dialog/teks, nama/deskripsi/atribut item, preset gameplay (hemat stamina, harga jual, dll.).
   - 1-klik export file **`.ips`** siap di-import langsung ke **FoMT Launcher**.
4. **Dukungan Multi-Mod & Profile**
   - Manajemen urutan load mod `.ips` & deteksi bentrok offset byte otomatis.
   - Beberapa slot save state (Slot 1–3) + preview thumbnail.
