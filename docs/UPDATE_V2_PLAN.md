# Rencana Update Besar `v2.0` — Harvest Moon: Desa Mineral (Nuansa Indonesia)

Rencana ini disusun ulang **fokus 100% pada nuansa asli Harvest Moon** yang santai & hangat, dengan sentuhan **budaya dan kuliner Indonesia**. *(Mod Amaterasu disimpan sebagai arsip eksperimen saja dan tidak dilanjutkan / tidak aktif di daftar utama v2.0.)*

---

## 1. Gambaran Ekosistem `v2.0`

```mermaid
flowchart TD
    A["FoMT Mod Studio (Editor Visual)"] -->|"Export .ips"| B["FoMT Launcher v2.0 (Android)"]
    C["Mod Pack Nuansa Indonesia"] --> B
    D["Mod QoL & Rebalance Bertani"] --> B
    B -->|"Cek konflik byte otomatis"| E["ROM A4NI (Harvest Moon FoMT)"]
    E --> F["Stamina HUD v6/v7 (Nuansa Kayu/Bambu)"]
    B --> G["Save Manager (3 Slot State + Auto-Backup .sav)"]
```

---

## 2. Pondasi Data Asli `A4NI` yang Sudah Siap Dipakai

Dari hasil ekstraksi `baserom_a4ni.gba`, ROM Indonesia ini sebenarnya sudah punya bibit nuansa lokal (seperti *Tolak Angin*, *Tolak Miskin XL*, *Es Cendol*, *Es Campur*, *Nasi Goreng*, *Mie Goreng*, *Lalap*, *Sate Bulan*), tapi masih banyak yang **belum tuntas / campur bahasa Inggris / typo**:

- **171 item** (`extracted/items_a4ni.json`) — beberapa contoh yang siap dipoles:
  - `Rumpt Hijau` → **Rumput Hijau**
  - `Savory Pancake` → **Martabak Sayur**
  - `Stir Fry` → **Capcay Tumis**
  - `Mountain Stew` → **Sayur Asem**
  - `Happy Eggplant` → **Terong Balado**
  - `Potato Pancakes` → **Perkedel Kentang**
  - `Candied Potato` → **Kolak Ubi**
  - `Rice Gruel` → **Bubur Nasi**
  - `Egg Over Rice` → **Nasi Telur Ceplok**
  - `Corn Flakes` → **Sereal Jagung**
  - `Jam Bun` → **Roti Selai**
  - `Elli Leaves` → **Jamu Dewi**
- **3.836 string dialog & UI** (`extracted/strings_a4ni.json`) — bisa dipoles agar bahasanya natural, hangat, dan seragam.
- **42 NPC** (`extracted/npcs_a4ni.json`) & **66 entri peta** (`extracted/maps_table.json`).
- **Sisa ruang kosong ROM:** **~660 KB** (`0x0875EA14..0x087FFFFF`), sangat lega untuk teks relokasi + mod QoL tanpa memotong kalimat.

---

## 3. Empat Pilar Update Besar

### Pilar A — Paket **Nuansa Indonesia** (`fomt_nuansa_id.ips`)
1. **Perapihan & Lokalisasi 171 Item + Masakan Nusantara:**
   - Memperbaiki typo & sisa bahasa Inggris menjadi kuliner/istilah Indonesia yang akrab (sambil mempertahankan item ikonik bawaan seperti *Tolak Angin*, *Es Cendol*, *Nasi Goreng*, *Mie Goreng*).
   - Memperjelas deskripsi efek item (stamina, fatigue, harga, kegunaan).
2. **Nama Tempat & Suasana Desa Indonesia:**
   - Merapikan nama lokasi agar terasa seperti pedesaan Indonesia (mis. *Desa Mineral*, *Alun-Alun Desa*, *Bukit/Gunung*, *Warung/Toko Kelontong*, *Pandai Besi*, *Puskesmas/Klinik*, *Penginapan*).
   - Menyempurnakan dialog sapaan, cuaca, dan event/festival agar lebih akrab (tetap sopan dan hangat khas Harvest Moon).
3. **Nama Warga & Mata Uang (Opsional Toggle):**
   - Pilihan apakah **nama karakter tetap asli** (`Popuri`, `Elli`, `Ann`, `Mary`, `Karen`, dll.) agar tetap mudah ikut *guide* Harvest Moon.
   - Opsi label mata uang (`G` atau `Rp`).

### Pilar B — Paket **QoL & Rebalance Bertani** (`fomt_qol_farm.ips`)
Tetap terasa seperti Harvest Moon asli (*bukan cheat instan*):
1. **Laju Waktu Lebih Santai (Time Scale Mod):**
   - Memperlambat jalannya jam game (~1,5× lebih lama) supaya sempat merawat kebun, ternak, memancing, dan ngobrol dengan warga tanpa terburu-buru.
2. **Rebalance Stamina & Kuliner Nusantara:**
   - Pilihan preset hemat energi alat (`-20%` atau `-30%`) dan penyesuaian bonus stamina/fatigue makanan Indonesia (*Tolak Angin*, *Es Cendol*, *Nasi Goreng*, *Teh Hijau*) agar memasak di rumah jadi makin bermanfaat.
3. **Rebalance Ekonomi Pertanian:**
   - Penyesuaian tipis harga jual hasil kebun/ternak (`1.2×`–`1.5×`) supaya progres upgrade rumah/kandang terasa pas buat main santai di HP.
4. **Upgrade Stamina HUD v7:**
   - Tetap pakai desain *kayu & krem* v6 yang sudah bebas kedip dan auto-hide di menu.
   - Opsi tambahan: **indikator air penyiram (`Water`)** mungil di sebelah bar stamina, atau pilihan **tema bingkai** (*Kayu Klasik* / *Bambu Hijau*).
5. **Pengurangan Badai Beruntun *(Opsional)*:**
   - Menurunkan peluang badai di musim panas/salju agar hasil kebun tidak terlalu sering rusak.

### Pilar C — Upgrade **Android Launcher `v2.0`**
1. **Simpan Pengaturan & Daftar Mod Permanen:** status toggle ON/OFF dan file `.ips` custom yang di-import pengguna tersimpan di `AndroidSave` (tidak hilang saat aplikasi ditutup).
2. **Save State 3 Slot + Thumbnail Preview** (upgrade dari 1 slot cepat saat ini).
3. **Auto-Backup `.sav` Bergilir (3 Snapshot):** otomatis mencadangkan `sram.bin` setiap ada perubahan besar agar progres bertani aman.
4. **Fast Forward (`2×` / `3×` Speed)** + pengaturan ukuran/transparansi tombol virtual.
5. **Detektor Bentrok `.ips` Otomatis:** memeriksa overlap offset byte antar mod sebelum game dimulai.
6. **Bersihkan Daftar Mod Utama:** `Amaterasu` dipindahkan ke arsip / non-default agar tampilan Launcher fokus ke tema Harvest Moon.

### Pilar D — **`FoMT Mod Studio`** *(Editor Visual Pembuat Mod)*
- Aplikasi/halaman editor yang membaca `strings_a4ni.json`, `items_a4ni.json`, dan `npcs_a4ni.json`.
- Pengguna bisa **cari & ubah teks dialog, nama/deskripsi item, harga jual, efek stamina makanan, dan preset QoL** lewat formulir visual (otomatis *repoint* ke ruang kosong ROM kalau teks lebih panjang!).
- **1-Klik Export `.ips`** siap langsung dipakai di **FoMT Launcher**.

> [!NOTE]
> **Sentuhan Visual Tambahan (Opsional Tahap Akhir):** Eksplorasi palet pakaian karakter (mis. nuansa petani lokal / aksen merah-putih saat festival musim panas) serta tema *bambu/batik halus* pada bingkai HUD — dikerjakan bertahap dengan pengecekan screenshot di mGBA WASM supaya tetap harmonis dengan pixel art asli FoMT.

---

## 4. Status & Urutan Fase

| Fase | Isi Pekerjaan | Deliverable | Status |
| :---: | :--- | :--- | :---: |
| **Fase 1** | **Paket Nuansa Indonesia v1** (171 item/masakan Nusantara bahasa santai, mata uang `Rp`, nama tempat & fix jam buka, Amaterasu dihapus total) | `fomt_nuansa_id.ips` + `FoMT-Launcher-A4NI-debug.apk` (`v1.5.0`) | ✅ **Selesai** |
| **Fase 2** | **Waktu Lebih Santai & Stamina HUD v7** (`25 → 38` frame/menit ≈ 1.52× lebih santai; HUD `64×32` + indikator air siram, fix bitshift `fat_disp`, fix deteksi savestate v6) | `fomt_waktu_santai.ips` + `fomt_stamina_hud.ips` (v7) + `FoMT-Launcher-A4NI-debug.apk` (`v1.6.0`) | ✅ **Selesai** |
| **Fase 3** | **Android Launcher `v2.0`** (persistensi mod/pengaturan & custom `.ips`, 3 slot save state + thumbnail, auto-backup `.sav` bergilir, fast forward `1×/2×/3×`, ukuran/transparansi tombol, deteksi konflik `.ips`) | `FoMT-Launcher-A4NI-debug.apk` (`v2.0.0`, `versionCode=9`) | ✅ **Selesai** |
| **Fase 4** | **`FoMT Mod Studio`** (editor visual 171 item, 3.083 string dialog/UI, preset jam & mata uang, save/load project `.json`, 1-klik pasang ke Launcher & export `.ips` aman di `0x770000+`) | `studio.html` + `studio_data.json` + `FoMT-Launcher-A4NI-debug.apk` (`v2.1.0`, `versionCode=10`) | ✅ **Selesai** |
| **Fase 5** | *(Opsional)* Sentuhan visual tambahan (tema HUD bambu/kayu & variasi palet pakaian/festival) | `fomt_tema_id.ips` | Opsional |

---

## 5. Keputusan Terkunci Pengguna
1. **Urutan:** Mulai dari **Fase 1** (selesai!).
2. **Gaya bahasa:** **Santai & akrab** (*"aku/kamu", "yuk"*).
3. **Nama NPC & mata uang:** **Nama NPC tetap asli**, **mata uang diganti `G` → `Rp`**.
4. **Cakupan Fase 2 (QoL):** Cukup **waktu lebih santai & Stamina HUD v7** (tanpa ubah harga jual/biaya stamina).
5. **Amaterasu:** **Dihapus total** dari Launcher, build, dan folder source.
