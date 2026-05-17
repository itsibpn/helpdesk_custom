# Custom Helpdesk — Frappe App

Aplikasi helpdesk internal berbasis **Frappe Framework** dengan pendekatan low-code
menggunakan DocType, Workflow Engine, dan Email Alerts bawaan Frappe.

---

## 📋 Fitur Utama

| Modul | DocType | Keterangan |
|---|---|---|
| Peminjaman Alat & Kendaraan | `Asset Loan Request` | Dropdown jenis aset, tanggal pinjam/kembali, approval atasan |
| Booking Ruang & Zoom | `Room Booking Request` | Ruang fisik + akun Zoom, cek konflik jadwal otomatis |
| Cuti & Izin | `Leave Request` | 12 jenis cuti/izin, setengah hari, delegasi pekerjaan |

---

## 🔄 Alur Approval (Workflow)

```
Karyawan → Submit → Pending Approval → Atasan: Approve / Reject
                                              ↓
                                        Email Otomatis ke Karyawan
```

- **Asset Loan** & **Leave Request**: Approval oleh Department Manager (atasan langsung)
- **Room Booking**: Approval oleh HR Manager / Admin GA
- Semua workflow menggunakan **Frappe Workflow Engine** bawaan — tidak perlu kode tambahan
- Notifikasi email otomatis: saat submit, approved, dan rejected
- **Reminder harian** untuk dokumen yang belum diproses > 2 hari

---

## 🛠️ Instalasi

### Prasyarat
- ERPNext / Frappe Framework v14 atau v15
- Python 3.10+
- Node.js 18+

### Langkah Instalasi

```bash
# 1. Masuk ke direktori bench Anda
cd /home/frappe/frappe-bench

# 2. Get app dari repository
bench get-app https://github.com/yourcompany/custom_helpdesk

# 3. Install ke site
bench --site yoursite.com install-app custom_helpdesk

# 4. Migrate (buat tabel DocType baru)
bench --site yoursite.com migrate

# 5. Build assets JS/CSS
bench build --app custom_helpdesk

# 6. Restart
bench restart
```

---

## ⚙️ Konfigurasi Awal (setelah instalasi)

### 1. Setup Role Karyawan
Pastikan setiap user karyawan memiliki salah satu role:
- `Employee` — untuk submit request
- `Department Manager` — untuk approve Asset Loan & Leave Request
- `HR Manager` — untuk approve Room Booking + semua override

### 2. Aktifkan Workflow
Buka **Frappe Desk → Settings → Workflow**, pastikan ketiga workflow aktif:
- `Asset Loan Workflow`
- `Room Booking Workflow`
- `Leave Request Workflow`

### 3. Konfigurasi Email
Buka **Settings → Email Account**, pastikan outbound email sudah terkonfigurasi
agar notifikasi dapat terkirim.

### 4. Setup Employee & Reports-To
Pastikan setiap Employee record memiliki field **Reports To** terisi
(atasan langsung) agar sistem approval bisa mengenali hierarchy.

---

## 📁 Struktur File

```
custom_helpdesk/
├── hooks.py                          ← Konfigurasi utama app
├── workflows.json                    ← Definisi 3 Workflow
├── asset_loan/
│   └── doctype/
│       ├── asset_loan_request.json   ← DocType fields & permissions
│       └── asset_loan_request.py     ← Controller + API approve/reject
├── room_booking/
│   └── doctype/
│       ├── room_booking_request.json
│       └── room_booking_request.py   ← Cek konflik jadwal otomatis
├── leave_request/
│   └── doctype/
│       ├── leave_request.json
│       └── leave_request.py          ← Cek kuota cuti, setengah hari
├── public/
│   └── js/
│       └── helpdesk_custom_buttons.js ← Tombol Approve/Reject di form
├── templates/
│   └── helpdesk.html                 ← Portal web karyawan
└── utils/
    ├── notifications.py              ← Semua email notification
    └── reminders.py                  ← Scheduled reminders harian
```

---

## 🎨 Kustomisasi Dropdown

Untuk mengubah opsi dropdown (jenis aset, jenis cuti, nama ruang),
edit field `options` di file JSON DocType yang bersangkutan, lalu jalankan:

```bash
bench --site yoursite.com migrate
bench build
```

Atau melalui UI: **Frappe Desk → Customize Form → pilih DocType → edit field**.

---

## 📊 Report & Dashboard

Gunakan **Frappe Report Builder** (tanpa kode) untuk membuat laporan:
- Rekap peminjaman aset per departemen
- Jadwal booking ruang mingguan
- Rekap cuti karyawan per periode

---

## 🔧 Extend / Customisasi Lanjutan

Karena dibangun di atas Frappe, Anda bisa extend tanpa mengubah kode inti:

- **Custom Field**: tambah field baru lewat **Customize Form**
- **Custom Script**: tambah logika JS lewat **Client Script**
- **Print Format**: desain slip cuti / surat peminjaman lewat **Print Format**
- **Dashboard**: buat dashboard visual lewat **Dashboard** bawaan Frappe

---

## 📄 Lisensi

MIT License — bebas digunakan dan dimodifikasi untuk keperluan internal perusahaan.
"# helpdesk_custom" 
