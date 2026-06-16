# 🎯 EduQuiz Pro

> Platform Kuis Edukasi Interaktif Berbasis Web Menggunakan Python Flask dan SQLite

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-green)
![SQLite](https://img.shields.io/badge/SQLite-Database-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 📖 Tentang Proyek

EduQuiz Pro adalah aplikasi kuis edukasi berbasis web yang dikembangkan menggunakan **Python Flask**, **SQLite**, **HTML**, **CSS**, dan **JavaScript**. Sistem ini dirancang untuk memberikan pengalaman kuis online yang modern dan interaktif, terinspirasi dari platform seperti Wayground (Quizizz).

Aplikasi ini memungkinkan administrator membuat dan mengelola kuis, sedangkan peserta dapat bergabung menggunakan kode room dan mengerjakan kuis secara online dengan sistem penilaian otomatis serta leaderboard realtime.

---

## ✨ Fitur Utama

### 👨‍💼 Admin

* Login Admin
* Dashboard Statistik
* Kelola Bank Soal
* Tambah Soal
* Edit Soal
* Hapus Soal
* Import Soal
* Export Soal
* Membuat Room Kuis
* Mengatur Timer
* Monitoring Peserta
* Melihat Hasil Kuis
* Melihat Leaderboard
* Analisis Statistik Peserta

### 👨‍🎓 Peserta

* Login Peserta
* Masuk Menggunakan Kode Room
* Mengerjakan Kuis Online
* Timer Per Soal
* Timer Keseluruhan Kuis
* Progress Bar
* Acak Soal
* Acak Jawaban
* Review Jawaban
* Hasil Akhir Otomatis
* Ranking dan Leaderboard

---

## 🏗️ Teknologi yang Digunakan

### Backend

* Python 3.13
* Flask
* SQLite

### Frontend

* HTML5
* CSS3
* JavaScript

### Library Tambahan

* Jinja2
* Chart.js
* Werkzeug

---

## 📂 Struktur Proyek

```text
EduQuizPro/
│
├── app.py
├── config.py
├── database.py
├── eduquiz.db
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── join_room.html
│   ├── quiz.html
│   ├── result.html
│   ├── leaderboard.html
│   └── admin/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── README.md
```

---

## ⚙️ Cara Instalasi

### 1. Clone Repository

```bash
git clone https://github.com/username/eduquiz-pro.git
```

### 2. Masuk ke Folder Project

```bash
cd eduquiz-pro
```

### 3. Buat Virtual Environment

```bash
python -m venv venv
```

### 4. Aktifkan Virtual Environment

Windows:

```bash
.\venv\Scripts\Activate.ps1
```

Linux / MacOS:

```bash
source venv/bin/activate
```

### 5. Install Dependency

```bash
pip install flask
```

atau

```bash
pip install -r requirements.txt
```

### 6. Jalankan Program

```bash
python app.py
```

---

## 🌐 Menjalankan Aplikasi

Setelah server berjalan, buka browser:

```text
http://127.0.0.1:5000
```

---

## 🗄️ Database

Database menggunakan SQLite sehingga tidak memerlukan instalasi MySQL atau XAMPP.

File database:

```text
eduquiz.db
```

Tabel utama:

* admins
* rooms
* questions
* participants
* results

---

## 📊 Statistik yang Tersedia

* Jumlah Peserta
* Jumlah Soal
* Jumlah Room
* Nilai Tertinggi
* Nilai Terendah
* Nilai Rata-Rata
* Grafik Hasil Kuis
* Distribusi Nilai Peserta

---

## 🔐 Keamanan

Fitur keamanan yang diterapkan:

* Session Login
* Validasi Input
* Sanitasi Data
* Pencegahan SQL Injection
* Error Handling
* Flash Message

---

## 🎯 Tujuan Pengembangan

EduQuiz Pro dikembangkan untuk:

* Sekolah
* Kampus
* Bimbingan Belajar
* Lembaga Pelatihan
* Komunitas Edukasi

agar proses evaluasi pembelajaran menjadi lebih interaktif, modern, dan efisien.

---

## 🚀 Pengembangan Selanjutnya

Fitur yang direncanakan:

* Login Google
* Export PDF
* Sertifikat Otomatis
* Realtime WebSocket
* Peringkat Antar Kelas
* Aplikasi Mobile Android
* Integrasi API WhatsApp
* Dashboard Analitik Lanjutan

---

## 👨‍💻 Pengembang

**Fattahul Halim Alwafaa**

Program Studi Teknik Informatika

Universitas Darussalam Gontor

---

## ⭐ Dukungan

Jika proyek ini bermanfaat:

⭐ Berikan Star pada repository ini.

🍴 Fork repository untuk pengembangan lebih lanjut.

📢 Bagikan kepada teman dan komunitas belajar Anda.

---

*"Belajar lebih menyenangkan dengan kuis yang interaktif dan modern."*
