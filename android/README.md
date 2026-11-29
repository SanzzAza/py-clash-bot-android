# py-clash-bot di Android (Termux)

Bot ini mengendalikan Clash Royale di **HP Android itu sendiri** menggunakan ADB
lokal lewat Termux — tanpa emulator PC dan tanpa root. Termux adalah terminal
Linux untuk Android yang bisa menjalankan Python dan `adb`.

> ⚠️ **Perhatian Supercell ToS.** Otomatisasi apa pun melanggar ketentuan layanan
> Clash Royale dan berisiko banned. Gunakan dengan risiko sendiri, di akun
> sekunder, dan jangan berharap dukungan resmi.

---

## Cara kerja

py-clash-bot mendeteksi layar lewat OpenCV (template matching) dan mengklik
koordinat layar yang **di-hardcode ke resolusi emulator 419×633**. Daripada
memaksa layar HP Anda jadi 419×633 (yang akan merusak tampilan HP), controller
baru `pyclashbot/emulators/android.py` melakukan:

1. **Screenshot diskalakan turun** ke 419×633 sebelum masuk ke logika deteksi,
   sehingga template yang ada tetap cocok.
2. **Klik/swipe diskalakan naik** dari ruang 419×633 ke piksel asli HP Anda.

Jadi HP Anda tetap pakai resolusi aslinya; bot yang menyesuaikan diri.

---

## Prasyarat

- HP Android (Android 11+ disarankan untuk Wireless debugging).
- Aplikasi **Termux** (pasang dari F-Droid, bukan Play Store, agar paket
  `android-tools` tersedia).
- **Clash Royale** sudah terpasang, tutorial selesai, bahasa diatur ke **English**,
  dan sedang berada di **main menu** dengan deck penuh.

---

## 1. Pasang Termux & izin

Dari F-Droid pasang **Termux** dan **Termux:API** (opsional). Buka Termux, lalu
izin akses storage:

```bash
termux-setup-storage
```

## 2. Clone & jalankan setup

```bash
pkg install -y git
git clone https://github.com/pyclashbot/py-clash-bot.git
cd py-clash-bot
bash android/setup-termux.sh
```

Script di atas memasang Python, `adb` (android-tools), dan dependensi bot
(`pip install -e ".[android]"`). Ekstra `android` **sengaja mengabaikan**
`pymemuc` (khusus Windows/MEmu) dan `ttkbootstrap`/pypresence (GUI/Discord)
agar instalasi di Termux ringan dan berhasil.

## 3. Hubungkan ADB ke HP ini

Buka **Settings > Developer options**:
- Android 11+: nyalakan **Wireless debugging**.
- Atau nyalakan **USB debugging** dan (lewat PC) jalankan `adb tcpip 5555`.

Lalu di Termux:

```bash
bash android/connect-adb.sh
```

Script akan otomatis mencoba `127.0.0.1:5555`, dan jika gagal meminta IP:PORT
dari layar Wireless debugging. Serial yang dipakai disimpan ke
`android/adb_serial.txt`.

Verifikasi koneksi:

```bash
adb devices
# harus menampilkan serial hp dengan status "device"
```

## 4. Siapkan Clash Royale

- Buka Clash Royale, pastikan di **main menu** (bukan di tengah pertarungan).
- Pastikan **bahasa English** (bot mendeteksi teks Inggris).
- Tutup Clash Royale setelah memastikan, biarkan bot yang meluncurkannya.

## 5. Jalankan bot

```bash
bash android/run_bot.sh
```

Hentikan dengan `Ctrl+C` (dua kali untuk hard exit).

### Opsi

Semua argumen `pyclashbot.headless` diteruskan, misalnya:

```bash
bash android/run_bot.sh --no-classic-1v1        # matikan battle 1v1
bash android/run_bot.sh --record-fights         # rekam pertarungan
bash android/run_bot.sh --jobs jobs.json        # file job kustom (lihat bawah)
```

`jobs.json` adalah objek `{ "<UIField>": <bool/int/str> }`, misal:

```json
{
  "classic_1v1_user_toggle": true,
  "card_mastery_user_toggle": true,
  "clan_donate_user_toggle": true
}
```

---

## Catatan & batasan

- **Resolusi & DPI:** bot mengkalibrasi otomatis dari ukuran layar asli HP.
  Jika hasil deteksi meleset, coba turunkan animasi/transisi di pengaturan
  developer agar screenshot lebih stabil.
- **Performa:** Termux berjalan di atas Android, jadi lebih lambat dari PC.
  Setelan jeda tidak diubah; cukup beri waktu.
- **Baterai:** colokkan charger. Bot menyalakan layar lewat ADB terus-menerus.
- **Layar tidur:** nonaktifkan "Sleep" atau pasang pengaturan developer
  "Stay awake" agar layar tidak mati saat bot jalan.
- **Tidak ada GUI:** mode ini headless (teks saja). Statistik dicetak ke
  terminal dan ke file log di `~/.local/state/py-clash-bot/logs/`.

## Pemecahan masalah

| Gejala | Solusi |
|---|---|
| `adb: command not found` | `pkg install -y android-tools` |
| `device offline` / `unauthorized` | Buka kembali Wireless debugging, izinkan kunci pairing |
| Bot klik meleset | Pastikan Clash Royale **English** & di main menu; layar tidak tidur |
| `EmulatorNotReadyError` | Clash Royale belum terpasang / belum login / bukan di main menu |
| Import error `pymemuc` | Pastikan memakai `.[android]`, bukan install penuh |

Untuk melihat log terakhir:

```bash
ls -t ~/.local/state/py-clash-bot/logs/*.txt | head -1 | xargs less
```
