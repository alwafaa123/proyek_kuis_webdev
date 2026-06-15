import csv
import io
import os
import sqlite3
import random
import string
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'eduquiz_secret_super_key_2026'
DATABASE = os.path.join(os.path.dirname(__file__), 'eduquiz.db')


def get_db_connection():
    """Membuka koneksi database SQLite dengan proteksi Foreign Key aktif."""
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def init_db():
    """Inisialisasi tabel-tabel sistem jika belum terbentuk."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Tabel Admin
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # 2. Tabel Bank Soal
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            points INTEGER DEFAULT 10
        )
    ''')
    
    # 3. Tabel Sesi Room
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_code TEXT UNIQUE NOT NULL,
            room_name TEXT NOT NULL,
            timer_total INTEGER NOT NULL,
            timer_question INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 4. Tabel Peserta (Participants)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            participant_name TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms (id) ON DELETE CASCADE
        )
    ''')
    
    # 5. Tabel Hasil Ujian (Results)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            total_correct INTEGER NOT NULL,
            total_wrong INTEGER NOT NULL,
            final_score REAL NOT NULL,
            percentage REAL NOT NULL,
            completion_time INTEGER NOT NULL,
            FOREIGN KEY (participant_id) REFERENCES participants (id) ON DELETE CASCADE,
            FOREIGN KEY (room_id) REFERENCES rooms (id) ON DELETE CASCADE
        )
    ''')
    
    # Buat akun admin bawaan (Default) jika database kosong
    admin_exists = cursor.execute('SELECT id FROM admins WHERE username = ?', ('admin',)).fetchone()
    if not admin_exists:
        hashed_password = generate_password_hash('admin123')
        cursor.execute('INSERT INTO admins (username, password) VALUES (?, ?)', ('admin', hashed_password))
        
    # Isi Bank Soal Simulasi / Contoh jika masih kosong
    q_exists = cursor.execute('SELECT id FROM questions').fetchone()
    if not q_exists:
        sample_questions = [
            ("Manakah yang merupakan pilar utama Sistem Operasi?", "CPU", "Manajemen Memori", "Keyboard", "Mouse", "B", 10),
            ("Struktur data LIFO (Last In First Out) diimplementasikan pada?", "Queue", "Linked List", "Stack", "Binary Tree", "C", 10),
            ("Bahasa pemrograman utama yang digunakan dalam framework Flask adalah?", "Java", "PHP", "JavaScript", "Python", "D", 10)
        ]
        cursor.executemany('''
            INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_answer, points)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', sample_questions)
        
    conn.commit()
    conn.close()


# Inisialisasi otomatis saat aplikasi di-import oleh Render / Gunicorn.
init_db()


# Decorator untuk Membatasi Akses Khusus Admin
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Silakan login terlebih dahulu untuk mengakses panel admin.', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ==============================================================================
# ROUTING PORTAL PESERTA / MAHASISWA
# ==============================================================================

@app.route('/', methods=['GET', 'POST'])
def index():
    if session.get('participant_id'):
        return redirect(url_for('quiz_workspace'))

    if request.method == 'POST':
        participant_name = request.form.get('participant_name', '').strip()
        room_code = request.form.get('room_code', '').strip()
        
        if not participant_name or not room_code:
            flash('Nama dan Kode Room wajib diisi!', 'warning')
            return render_template('index.html')
            
        conn = get_db_connection()
        room = conn.execute('SELECT * FROM rooms WHERE room_code = ?', (room_code,)).fetchone()
        
        if not room:
            conn.close()
            flash('Kode Room tidak ditemukan atau sudah ditutup.', 'danger')
            return render_template('index.html')
            
        existing_player = conn.execute('''
            SELECT id FROM participants 
            WHERE room_id = ? AND LOWER(participant_name) = LOWER(?)
        ''', (room['id'], participant_name)).fetchone()
        
        if existing_player:
            conn.close()
            flash('Nama ini sudah digunakan di room ini. Gunakan nama lain!', 'warning')
            return render_template('index.html')
            
        try:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO participants (room_id, participant_name) VALUES (?, ?)', (room['id'], participant_name))
            participant_id = cursor.lastrowid
            conn.commit()
            
            session.clear()
            session['participant_id'] = participant_id
            session['participant_name'] = participant_name
            session['room_id'] = room['id']
            session['room_code'] = room['room_code']
            session['timer_total'] = room['timer_total']
            session['timer_question'] = room['timer_question']
            
        except Exception as e:
            conn.rollback()
            flash('Gagal bergabung, silakan coba kembali.', 'danger')
            return render_template('index.html')
        finally:
            conn.close()
            
        return redirect(url_for('quiz_workspace'))
        
    return render_template('index.html')


@app.route('/quiz/workspace')
def quiz_workspace():
    if not session.get('participant_id'):
        return redirect(url_for('index'))
    return render_template('quiz.html')


@app.route('/api/quiz-questions', methods=['GET'])
def get_quiz_questions():
    if not session.get('participant_id'):
        return jsonify({'error': 'Unauthorized'}), 401
        
    conn = get_db_connection()
    rows = conn.execute('SELECT id, question, option_a, option_b, option_c, option_d FROM questions').fetchall()
    conn.close()
    
    questions_list = []
    for row in rows:
        questions_list.append({
            'id': row['id'],
            'question': row['question'],
            'options': [
                {'key': 'A', 'text': row['option_a']},
                {'key': 'B', 'text': row['option_b']},
                {'key': 'C', 'text': row['option_c']},
                {'key': 'D', 'text': row['option_d']}
            ]
        })
    return jsonify({'questions': questions_list})


@app.route('/api/submit-quiz', methods=['POST'])
def submit_quiz():
    if not session.get('participant_id'):
        return jsonify({'error': 'Unauthorized'}), 401
        
    data = request.get_json() or {}
    user_answers = data.get('answers', {})
    completion_time = data.get('completion_time', 0)
    
    participant_id = session['participant_id']
    room_id = session['room_id']
    
    conn = get_db_connection()
    questions = conn.execute('SELECT id, correct_answer, points FROM questions').fetchall()
    
    total_questions = len(questions)
    correct_count = 0
    wrong_count = 0
    total_user_points = 0
    max_possible_points = 0
    
    if total_questions == 0:
        conn.close()
        return jsonify({'success': False, 'message': 'Bank soal kosong.'}), 400

    for q in questions:
        q_id = str(q['id'])
        max_possible_points += q['points']
        user_ans = user_answers.get(q_id, "").strip().upper()
        actual_ans = q['correct_answer'].strip().upper()
        
        if user_ans == actual_ans:
            correct_count += 1
            total_user_points += q['points']
        else:
            wrong_count += 1

    score_final = round((total_user_points / max_possible_points) * 100, 2) if max_possible_points > 0 else 0.0
    percentage = round((correct_count / total_questions) * 100, 1)

    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO results (participant_id, room_id, total_correct, total_wrong, final_score, percentage, completion_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (participant_id, room_id, correct_count, wrong_count, score_final, percentage, completion_time))
        conn.commit()
        
        session['last_score'] = score_final
        session['last_correct'] = correct_count
        session['last_wrong'] = wrong_count
        session['last_percentage'] = percentage
        
        return jsonify({'success': True, 'redirect': url_for('quiz_result')})
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        conn.close()


@app.route('/quiz/result')
def quiz_result():
    if not session.get('participant_id'):
        return redirect(url_for('index'))
    context_data = {
        'name': session.get('participant_name'),
        'room_code': session.get('room_code'),
        'score': session.get('last_score', 0),
        'correct': session.get('last_correct', 0),
        'wrong': session.get('last_wrong', 0),
        'percentage': session.get('last_percentage', 0)
    }
    return render_template('result.html', data=context_data)


@app.route('/room/<room_code>/leaderboard')
def leaderboard_view(room_code):
    conn = get_db_connection()
    room = conn.execute('SELECT * FROM rooms WHERE room_code = ?', (room_code,)).fetchone()
    conn.close()
    if not room:
        flash('Room tidak ditemukan!', 'danger')
        return redirect(url_for('index'))
    return render_template('leaderboard.html', room=room)


@app.route('/api/room/<room_code>/leaderboard-data')
def leaderboard_data(room_code):
    conn = get_db_connection()
    rankings = conn.execute('''
        SELECT p.participant_name, r.final_score, r.total_correct, r.completion_time
        FROM results r
        JOIN participants p ON r.participant_id = p.id
        JOIN rooms rm ON r.room_id = rm.id
        WHERE rm.room_code = ?
        ORDER BY r.final_score DESC, r.completion_time ASC
    ''', (room_code,)).fetchall()
    conn.close()
    
    data_list = []
    for index, row in enumerate(rankings):
        minutes = row['completion_time'] // 60
        seconds = row['completion_time'] % 60
        data_list.append({
            'rank': index + 1,
            'name': row['participant_name'],
            'score': row['final_score'],
            'correct': row['total_correct'],
            'time_elapsed': f"{minutes:02d}:{seconds:02d}"
        })
    return jsonify({'leaderboard': data_list})

# ==============================================================================
# ROUTING KONTROL ADMIN PANEL
# ==============================================================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        conn = get_db_connection()
        admin = conn.execute('SELECT * FROM admins WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if admin and check_password_hash(admin['password'], password):
            session.clear()
            session['admin_logged_in'] = True
            session['admin_user'] = username
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Kredensial Admin salah, akses ditolak.', 'danger')
            
    return render_template('admin/login.html')


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    return render_template('admin/dashboard.html')


@app.route('/admin/rooms', methods=['GET', 'POST'])
@login_required
def admin_rooms():
    conn = get_db_connection()
    if request.method == 'POST':
        room_name = request.form.get('room_name', '').strip()
        timer_total = request.form.get('timer_total', 30)
        timer_question = request.form.get('timer_question', 20)
        
        # FIXED KONEKSI: Proteksi validasi input kosong
        if room_name:
            room_code = ''.join(random.choices(string.digits, k=6))
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO rooms (room_code, room_name, timer_total, timer_question)
                VALUES (?, ?, ?, ?)
            ''', (room_code, room_name, int(timer_total) * 60, int(timer_question)))
            conn.commit()
            flash(f'Room "{room_name}" berhasil dibuat! PIN: {room_code}', 'success')
        else:
            flash('Nama Room tidak boleh kosong!', 'warning')
        
    rooms = conn.execute('SELECT * FROM rooms ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin/rooms.html', rooms=rooms)


@app.route('/admin/rooms/delete/<int:room_id>', methods=['POST'])
@login_required
def delete_room(room_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM rooms WHERE id=?', (room_id,))
        conn.commit()
        flash('Room berhasil ditutup.', 'success')
    except Exception as exc:
        conn.rollback()
        flash(f'Gagal menutup room: {exc}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_rooms'))


@app.route('/admin/questions', methods=['GET', 'POST'])
@login_required
def admin_questions():
    conn = get_db_connection()

    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        option_a = request.form.get('option_a', '').strip()
        option_b = request.form.get('option_b', '').strip()
        option_c = request.form.get('option_c', '').strip()
        option_d = request.form.get('option_d', '').strip()
        correct_answer = request.form.get('correct_answer', '').strip().upper()
        points = request.form.get('points', '10').strip()

        if not all([question, option_a, option_b, option_c, option_d, correct_answer]) or correct_answer not in ('A', 'B', 'C', 'D'):
            flash('Semua field soal wajib diisi dan jawaban benar harus A/B/C/D.', 'danger')
            conn.close()
            return redirect(url_for('admin_questions'))

        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_answer, points)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (question, option_a, option_b, option_c, option_d, correct_answer, int(points) if points else 10))
            conn.commit()
            flash('Soal berhasil ditambahkan ke bank soal.', 'success')
        except Exception as exc:
            conn.rollback()
            flash(f'Gagal menambahkan soal: {exc}', 'danger')
        finally:
            conn.close()

        return redirect(url_for('admin_questions'))

    q_list = conn.execute('SELECT * FROM questions ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin/question.html', questions=q_list)


@app.route('/admin/questions/edit/<int:question_id>', methods=['POST'])
@login_required
def edit_question(question_id):
    conn = get_db_connection()
    try:
        question = request.form.get('question', '').strip()
        option_a = request.form.get('option_a', '').strip()
        option_b = request.form.get('option_b', '').strip()
        option_c = request.form.get('option_c', '').strip()
        option_d = request.form.get('option_d', '').strip()
        correct_answer = request.form.get('correct_answer', '').strip().upper()
        points = int(request.form.get('points', 10) or 10)

        if not all([question, option_a, option_b, option_c, option_d]) or correct_answer not in ('A', 'B', 'C', 'D'):
            flash('Data soal tidak valid.', 'danger')
            return redirect(url_for('admin_questions'))

        cursor = conn.cursor()
        cursor.execute('''
            UPDATE questions
            SET question=?, option_a=?, option_b=?, option_c=?, option_d=?, correct_answer=?, points=?
            WHERE id=?
        ''', (question, option_a, option_b, option_c, option_d, correct_answer, points, question_id))
        conn.commit()
        flash('Soal berhasil diperbarui.', 'success')
    except Exception as exc:
        conn.rollback()
        flash(f'Gagal memperbarui soal: {exc}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_questions'))


@app.route('/admin/questions/delete/<int:question_id>', methods=['POST'])
@login_required
def delete_question(question_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM questions WHERE id=?', (question_id,))
        conn.commit()
        flash('Soal berhasil dihapus.', 'success')
    except Exception as exc:
        conn.rollback()
        flash(f'Gagal menghapus soal: {exc}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_questions'))


@app.route('/admin/questions/export')
@login_required
def export_questions():
    conn = get_db_connection()
    rows = conn.execute('SELECT id, question, option_a, option_b, option_c, option_d, correct_answer, points FROM questions ORDER BY id').fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['id', 'question', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer', 'points'])
    for row in rows:
        writer.writerow([row['id'], row['question'], row['option_a'], row['option_b'], row['option_c'], row['option_d'], row['correct_answer'], row['points']])

    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers['Content-Disposition'] = 'attachment; filename=bank_soal.csv'
    return response


@app.route('/admin/questions/import', methods=['POST'])
@login_required
def import_questions():
    file = request.files.get('file')
    if not file or not file.filename.endswith('.csv'):
        flash('File yang diunggah harus berupa CSV.', 'danger')
        return redirect(url_for('admin_questions'))

    try:
        stream = file.stream.read().decode('utf-8-sig').splitlines()
        reader = csv.DictReader(stream)
        conn = get_db_connection()
        cursor = conn.cursor()

        imported = 0
        for row in reader:
            if not row.get('question'):
                continue
            cursor.execute('''
                INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_answer, points)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                row.get('question', '').strip(),
                row.get('option_a', '').strip(),
                row.get('option_b', '').strip(),
                row.get('option_c', '').strip(),
                row.get('option_d', '').strip(),
                (row.get('correct_answer', '').strip().upper() or 'A'),
                int(row.get('points', 10) or 10),
            ))
            imported += 1
        conn.commit()
        flash(f'Berhasil mengimpor {imported} soal dari CSV.', 'success')
    except Exception as exc:
        conn.rollback()
        flash(f'Gagal mengimpor file: {exc}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_questions'))


@app.route('/api/admin/stats-data')
@login_required
def admin_stats_data():
    conn = get_db_connection()
    rooms_data = conn.execute('''
        SELECT r.room_name, COUNT(p.id) as total_participants
        FROM rooms r LEFT JOIN participants p ON r.id = p.room_id
        GROUP BY r.id ORDER BY r.created_at DESC LIMIT 7
    ''').fetchall()
    
    distribution_raw = conn.execute('''
        SELECT 
            SUM(CASE WHEN final_score BETWEEN 0 AND 20 THEN 1 ELSE 0 END) as r1,
            SUM(CASE WHEN final_score BETWEEN 21 AND 40 THEN 1 ELSE 0 END) as r2,
            SUM(CASE WHEN final_score BETWEEN 41 AND 60 THEN 1 ELSE 0 END) as r3,
            SUM(CASE WHEN final_score BETWEEN 61 AND 80 THEN 1 ELSE 0 END) as r4,
            SUM(CASE WHEN final_score BETWEEN 81 AND 100 THEN 1 ELSE 0 END) as r5
        FROM results
    ''').fetchone()
    
    top_performers = conn.execute('''
        SELECT p.participant_name, r.final_score FROM results r
        JOIN participants p ON r.participant_id = p.id
        ORDER BY r.final_score DESC LIMIT 5
    ''').fetchall()
    
    total_rooms = conn.execute('SELECT COUNT(id) FROM rooms').fetchone()[0]
    total_players = conn.execute('SELECT COUNT(id) FROM participants').fetchone()[0]
    avg_score = conn.execute('SELECT AVG(final_score) FROM results').fetchone()[0]
    conn.close()
    
    return jsonify({
        'summary': {
            'total_rooms': total_rooms,
            'total_players': total_players,
            'average_score': round(avg_score, 1) if avg_score else 0.0
        },
        'rooms_chart': {
            'labels': [r['room_name'] for r in rooms_data],
            'data': [r['total_participants'] for r in rooms_data]
        },
        'distribution_chart': {
            'labels': ['0-20', '21-40', '41-60', '61-80', '81-100'],
            'data': [distribution_raw['r1'] or 0, distribution_raw['r2'] or 0, distribution_raw['r3'] or 0, distribution_raw['r4'] or 0, distribution_raw['r5'] or 0]
        },
        'performers_chart': {
            'labels': [p['participant_name'] for p in top_performers],
            'data': [p['final_score'] for p in top_performers]
        }
    })


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('Anda berhasil keluar dari sistem admin.', 'success')
    return redirect(url_for('admin_login'))

# Untuk menjalankan lokal: python app.py
if __name__ == '__main__':
    app.run(debug=True, port=5000)