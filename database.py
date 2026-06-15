import sqlite3
import os
from werkzeug.security import generate_password_hash

# Definisikan jalur penyimpanan database yang terisolasi secara profesional
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, 'database')
DB_PATH = os.path.join(DB_DIR, 'eduquiz.db')

def get_db_connection():
    """
    Membuat koneksi ke database SQLite dan memastikan 
    fitur Foreign Key constraints diaktifkan secara eksplisit.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # WAJIB di SQLite: Aktifkan integritas kunci asing
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """
    Membuat direktori dan menginisialisasi skema tabel database secara otomatis.
    """
    # 1. Pastikan direktori database tersedia
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
        print(f"[INFO] Direktori baru dibuat di: {DB_DIR}")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 2. Eksekusi DDL Skema Tabel
    print("[PROCESS] Menginisialisasi tabel-tabel EduQuiz Pro...")
    
    # Tabel Admins
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
    ''')
    
    # Tabel Rooms
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_code TEXT UNIQUE NOT NULL,
            room_name TEXT NOT NULL,
            timer_total INTEGER NOT NULL,
            timer_question INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    
    # Tabel Questions (Bank Soal)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            points INTEGER NOT NULL DEFAULT 10
        );
    ''')
    
    # Tabel Participants
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            participant_name TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
        );
    ''')
    
    # Tabel Results
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_id INTEGER UNIQUE NOT NULL,
            score REAL NOT NULL,
            correct_count INTEGER NOT NULL,
            wrong_count INTEGER NOT NULL,
            completion_time INTEGER NOT NULL,
            FOREIGN KEY (participant_id) REFERENCES participants(id) ON DELETE CASCADE
        );
    ''')
    
    # 3. SEEDING DATA ADMIN DEFAULT
    cursor.execute("SELECT * FROM admins WHERE username = 'admin';")
    if not cursor.fetchone():
        hashed_pw = generate_password_hash('admin123')
        cursor.execute("INSERT INTO admins (username, password) VALUES (?, ?);", ('admin', hashed_pw))
        print("[SEED] Akun admin default berhasil ditambahkan (User: admin / Pass: admin123).")

    # 4. SEEDING BANK SOAL (Otomatis Mengisi Minimal 50 Soal Pilihan Ganda)
    cursor.execute("SELECT COUNT(*) FROM questions;")
    current_soal_count = cursor.fetchone()[0]
    
    if current_soal_count < 50:
        print(f"[SEED] Jumlah soal saat ini: {current_soal_count}. Memulai injeksi otomatis 50 bank soal kuis...")
        
        dummy_soal_list = []
        subjects = ["Algoritma", "Basis Data", "Sistem Operasi", "Jaringan Komputer", "Matematika Diskrit"]
        
        for i in range(1, 51):
            subject = subjects[i % len(subjects)]
            dummy_soal_list.append((
                f"Soal Nomor {i}: Manakah yang merupakan konsep fundamental dari arsitektur ekosistem {subject} tingkat lanjut?",
                f"Pilihan Jawaban Eksperimental A untuk rumpun ilmu {subject}",
                f"Pilihan Jawaban Eksperimental B untuk rumpun ilmu {subject}",
                f"Pilihan Jawaban Eksperimental C untuk rumpun ilmu {subject}",
                f"Pilihan Jawaban Eksperimental D untuk rumpun ilmu {subject}",
                "A",  # Mengunci kunci jawaban ke opsi A demi standarisasi seeding awal
                10    # Default Poin per soal
            ))
            
        cursor.executemany('''
            INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_answer, points)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        ''', dummy_soal_list)
        print("[SEED] Berhasil menambahkan 50 soal pilihan ganda ke dalam bank soal.")

    conn.commit()
    conn.close()
    print("[SUCCESS] Inisialisasi arsitektur database SQLite selesai dengan sempurna.")

if __name__ == '__main__':
    init_db()