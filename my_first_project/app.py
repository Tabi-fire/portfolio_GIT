import os
import sqlite3
import time
import secrets
import datetime
import subprocess
import re
import threading
import shutil
import glob
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, send_from_directory, abort, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import flask_admin
from flask_admin import AdminIndexView, expose

# ==============================================================================
# 1. ИНИЦИАЛИЗАЦИЯ И КОНФИГУРАЦИЯ ПРИЛОЖЕНИЯ
# ==============================================================================

app = Flask(__name__)
SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secure-dev-key-change-this-in-production')
app.secret_key = SECRET_KEY
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

MODERATORS_FILE = 'moderators.txt'
BANNED_VIDEOS_FILE = 'banned_videos.txt'
BANNED_USERS_FILE = 'banned_users.txt'

FFMPEG_PATH = r"C:\Users\piruz\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe"
FFPROBE_PATH = r"C:\Users\piruz\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin\ffprobe.exe"

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content')
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

AVATAR_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'avatars')
ALLOWED_AVATAR_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

REPORTS_ROOT = 'reports'
CATEGORIES = {
    'spam': 'Спам',
    'copyright': 'Нарушение авторских прав',
    'offensive': 'Оскорбительный контент',
    'violence': 'Насилие',
    'porn': 'Порнография',
    'other': 'Другое'
}

# -------------------- НАСТРОЙКИ ВАЛИДАЦИИ --------------------
MAX_VIDEO_SIZE = 10 * 1024 * 1024 * 1024      # 10 ГБ
MIN_VIDEO_DURATION = 3                        # минимум 3 секунды
MAX_VIDEO_DURATION = 6 * 3600                 # 6 часов = 21600 секунд

BANNED_WORDS = [
    "спам", "spam", "5p4m", "5pam",
    "насилие", "nasilie", "n4silie", "violence", "v10l3nc3",
    "экстремизм", "ekstremizm", "3kstr3m1zm", "extremism", "3xtr3m1sm",
    "порно", "porno", "p0rn0", "porn", "p0rn",
    "взлом", "vzlom", "vz10m", "hack", "h4ck", "h@ck",
    "хакинг", "haking", "h4k1ng", "hacking",
    "наркотики", "narkotiki", "n4rk0t1k1", "drugs", "drUgs",
    "оружие", "oruzhie", "0ruzhie", "weapon", "w34p0n",
    "убийство", "ubiystvo", "ubijstvo", "murder", "murd3r",
    "терроризм", "terrorizm", "t3rr0r1zm", "terrorism",
    "педофилия", "pedofiliya", "p3d0f1l1ya", "pedophilia",
    "суицид", "suitsid", "su1c1d", "suicide",
    "самоубийство", "samoubiystvo", "s4m0ub1jstvo",
    "нацизм", "natsizm", "n4c1zm", "nazi", "n4z1",
    "фашизм", "fashizm", "f4sh1zm", "fascism",
    "расизм", "rasizm", "r4s1zm", "racism",
    "дискриминация", "diskriminatsiya", "d1skr1m1n4c1ya", "discrimination",
    "клевета", "kleveta", "kl3v3ta", "slander",
    "оскорбление", "oskorblenie", "0sk0rbl3n1e", "insult",
    "травля", "travlya", "tr4vlya", "bullying",
    "буллинг", "bulling", "bull1ng",
    "мошенничество", "moshennichestvo", "m0sh3nn1ch3stv0", "fraud",
    "фишинг", "fishing", "phishing", "ph1sh1ng",
    "вирус", "virus", "v1rus", "virus",
    "троян", "troyan", "tr0yan", "trojan",
    "вредонос", "vredonos", "vr3don0s", "malware",
    "нелегальный", "nelegalniy", "n3l3g4ln1y", "illegal",
    "запрещённый", "zapreshchenniy", "z4pr3shch3nn1y", "banned",
    "нецензурный", "netsenzurniy", "n3c3nzurn1y", "profanity",
    "мат", "mat", "m4t", "swear", "curse",
    "экстремист", "ekstremist", "3kstr3m1st", "extremist",
    "террорист", "terrorist", "t3rr0r1st",
    "геноцид", "genotsid", "g3n0c1d", "genocide",
    "педофил", "pedofil", "p3d0f1l", "pedophile",
    "нацист", "natsist", "n4c1st", "nazist",
    "фашист", "fashist", "f4sh1st", "fascist",
    "расист", "rasist", "r4s1st", "racist",
    "дискриминатор", "diskriminator", "d1skr1m1n4t0r",
    "оскорбительный", "oskorbitelniy", "0sk0rb1t3ln1y",
    "травля", "bullying", "bulling", "bulliing",
    "кибербуллинг", "kiberbulling", "cyberbullying",
    "сталкинг", "stalking", "st4lk1ng",
    "доксинг", "doxing", "d0x1ng",
    "фишинг", "phishing", "ph1sh1ng",
    "скам", "scam", "sc4m",
    "криптоскам", "kriptoskam", "cryptoscam",
    "пирамида", "piramida", "pyr4m1d4",
    "лохотрон", "lokhotron", "l0h0tr0n",
    "развод", "razvod", "r4zv0d",
    "обман", "obman", "0bm4n",
    "фейк", "fake", "f4k3",
    "дезинформация", "dezinformatsiya", "d3z1nf0rm4c1ya",
    "пропаганда", "propaganda", "pr0p4g4nd4",
    "ненависть", "nenavist", "n3n4v1st", "hatred",
    "ксенофобия", "ksenofobiya", "k5en0ph0b1a",
    "гомофобия", "gomofobiya", "homophobia",
    "трансфобия", "transfobiya", "transphobia"
]

for cat in CATEGORIES:
    os.makedirs(os.path.join(REPORTS_ROOT, cat), exist_ok=True)

compression_progress = {}

# ==============================================================================
# 2. МОДЕЛИ ДАННЫХ (SQLALCHEMY)
# ==============================================================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)

    videos = db.relationship('Video', backref='author', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)
    reactions = db.relationship('Reaction', backref='user', lazy=True)

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    filepath = db.Column(db.String(255), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)

class Reaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(10), nullable=False)  # 'like' или 'dislike'
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    video = db.relationship('Video')

# ==============================================================================
# 3. СЛУЖЕБНЫЕ И ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================================================================

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with sqlite3.connect('database.db') as conn:
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin_user = User(username='admin', password='adminpassword', is_admin=True)
            user1 = User(username='test_user', password='userpassword')
            db.session.add_all([admin_user, user1])
            db.session.commit()
    
            v1 = Video(title='Моё первое видео', filepath='/static/videos/v1.mp4', user_id=user1.id)
            db.session.add(v1)
            db.session.commit()
    
            c1 = Comment(text='Отличное видео!', user_id=user1.id, video_id=v1.id)
            r1 = Reaction(status='like', user_id=user1.id, video_id=v1.id)
            db.session.add_all([c1, r1])
            db.session.commit()
            
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT NULL,
                is_banned INTEGER DEFAULT 0
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                tags TEXT,
                filename TEXT,
                likes INTEGER DEFAULT 0,
                dislikes INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                author TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT,
                author TEXT DEFAULT 'Аноним',
                text TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(video_id) REFERENCES videos(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subscriber TEXT,
                author TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(subscriber, author)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS view_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT,
                duration_seconds INTEGER DEFAULT 0,
                viewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(video_id) REFERENCES videos(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                video_id TEXT,
                viewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(video_id) REFERENCES videos(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS likes_tracker (
                user_id TEXT,
                video_id TEXT,
                type TEXT,
                PRIMARY KEY (user_id, video_id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS community_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT NOT NULL,
                text TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                likes INTEGER DEFAULT 0
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS post_likes (
                user_id TEXT,
                post_id INTEGER,
                PRIMARY KEY (user_id, post_id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        conn.commit()
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN email TEXT DEFAULT NULL')
        except sqlite3.OperationalError:
            pass

def ensure_file_exists(filename):
    if not os.path.exists(filename):
        with open(filename, 'w', encoding='utf-8') as f:
            pass

def is_moderator(username):
    if not username:
        return False
    ensure_file_exists(MODERATORS_FILE)
    with open(MODERATORS_FILE, 'r', encoding='utf-8') as f:
        mods = [line.strip() for line in f if line.strip()]
    return username in mods

def is_video_banned(video_id):
    ensure_file_exists(BANNED_VIDEOS_FILE)
    with open(BANNED_VIDEOS_FILE, 'r', encoding='utf-8') as f:
        banned = [line.strip() for line in f if line.strip()]
    for item in banned:
        if video_id in item:
            return True
    return False

def is_user_banned(username):
    if not username:
        return False
    ensure_file_exists(BANNED_USERS_FILE)
    with open(BANNED_USERS_FILE, 'r', encoding='utf-8') as f:
        banned = [line.strip() for line in f if line.strip()]
    return username in banned

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def allowed_avatar_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_AVATAR_EXTENSIONS

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def get_next_report_number(category):
    today_str = datetime.datetime.now().strftime('%Y-%m-%d')
    category_dir = os.path.join(REPORTS_ROOT, category)
    os.makedirs(category_dir, exist_ok=True)
    
    pattern = f"{today_str}_*.txt"
    files = glob.glob(os.path.join(category_dir, pattern))
    max_num = 0
    for f in files:
        basename = os.path.basename(f)
        num_part = basename.split('_')[1].split('.')[0]
        if num_part.isdigit():
            num = int(num_part)
            if num > max_num:
                max_num = num
    next_num = max_num + 1
    return f"{next_num:05d}"

def get_video_duration(file_path):
    try:
        cmd = [FFPROBE_PATH, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file_path]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"Ошибка получения длительности: {e}")
        return 0.0

def get_video_metadata(file_path):
    try:
        cmd = [
            FFPROBE_PATH, '-v', 'error',
            '-show_entries', 'stream=codec_type',
            '-show_entries', 'format=duration',
            '-of', 'json',
            file_path
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        data = json.loads(result.stdout)
        streams = data.get('streams', [])
        has_video = any(s.get('codec_type') == 'video' for s in streams)
        has_audio = any(s.get('codec_type') == 'audio' for s in streams)
        duration = float(data.get('format', {}).get('duration', 0))
        return {'has_video': has_video, 'has_audio': has_audio, 'duration': duration}
    except Exception as e:
        print(f"Ошибка получения метаданных: {e}")
        return {'has_video': False, 'has_audio': False, 'duration': 0}

def validate_video(file_path, title, description, tags):
    size = os.path.getsize(file_path)
    if size > MAX_VIDEO_SIZE:
        return False, f"Файл слишком большой (максимум {MAX_VIDEO_SIZE // (1024**3)} ГБ)."

    meta = get_video_metadata(file_path)
    duration = meta['duration']
    if duration == 0:
        return False, "Не удалось определить длительность видео. Возможно, файл повреждён."
    if duration < MIN_VIDEO_DURATION:
        return False, f"Видео слишком короткое (минимум {MIN_VIDEO_DURATION} секунд)."
    if duration > MAX_VIDEO_DURATION:
        return False, f"Видео слишком длинное (максимум {MAX_VIDEO_DURATION // 60} минут)."

    if not meta['has_video']:
        return False, "Файл не содержит видеопоток."
    if not meta['has_audio']:
        return False, "Файл не содержит аудиопоток."

    text_to_check = f"{title} {description} {tags}".lower()
    for banned in BANNED_WORDS:
        if banned.lower() in text_to_check:
            return False, f"Обнаружено запрещённое слово: '{banned}'. Пожалуйста, отредактируйте описание."

    return True, None

def compress_video_background(video_id, original_path, compressed_path):
    global compression_progress
    compression_progress[video_id] = 0
    
    duration = get_video_duration(original_path)
    if duration == 0:
        duration = 1.0
        
    cmd = [
        FFMPEG_PATH, '-y',
        '-hwaccel', 'cuda',
        '-i', original_path,
        '-c:v', 'hevc_nvenc',
        '-preset', 'p6',
        '-rc', 'vbr',
        '-cq', '25',
        '-b:v', '0',
        '-c:a', 'aac',
        '-b:a', '128k',
        compressed_path
    ]
    
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='ignore')
        
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
                
            time_match = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
            if time_match:
                hours = int(time_match.group(1))
                minutes = int(time_match.group(2))
                seconds = float(time_match.group(3))
                current_time = hours * 3600 + minutes * 60 + seconds
                
                percent = int((current_time / duration) * 100)
                compression_progress[video_id] = min(99, percent)
                
        if process.returncode == 0:
            compression_progress[video_id] = 100
            print(f"Видео {video_id} успешно сжато!")
        else:
            compression_progress[video_id] = -1
            print(f"Ошибка ffmpeg при сжатии {video_id}")
            
    except Exception as e:
        compression_progress[video_id] = -1
        print(f"Исключение при сжатии: {e}")

# ==============================================================================
# 4. MIDDLEWARE, КОНТЕКСТНЫЕ ПРОЦЕССОРЫ И АВТОРИЗАЦИЯ
# ==============================================================================

login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.before_request
def check_user_session_and_ban():
    allowed_endpoints = ['logout', 'static']
    if request.endpoint in allowed_endpoints:
        return

    if 'user_id' in session:
        conn = get_db_connection()
        user_exists = conn.execute('SELECT 1 FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        
        if not user_exists:
            session.clear()
            return redirect(url_for('index'))

    if 'username' in session and is_user_banned(session['username']):
        if request.endpoint == 'index':
            return render_template('index.html', videos=[], account_banned=True)
        return redirect(url_for('index'))

@app.context_processor
def utility_processor():
    def check_mod(username=None):
        if username is None:
            username = session.get('username')
        return is_moderator(username)
    return dict(is_moderator=check_mod)

@app.context_processor
def inject_user_avatar():
    user_avatar = None
    username = session.get('username')
    if username:
        conn = get_db_connection()
        user = conn.execute('SELECT avatar FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and user['avatar']:
            user_avatar = url_for('static', filename=f'avatars/{user["avatar"]}')
    return dict(current_user_avatar=user_avatar, current_username=username)

# ==============================================================================
# 5. СТРАНИЦЫ АВТОРИЗАЦИИ МНОГОПОЛЬЗОВАТЕЛЬСКОЙ СИСТЕМЫ
# ==============================================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        email = request.form.get('email', '').strip()

        if not username or not password:
            return jsonify({'error': 'Заполни все поля!'}), 400
        if len(username) < 3:
            return jsonify({'error': 'Имя пользователя должно быть не короче 3 символов!'}), 400
        if email and not validate_email(email):
            return jsonify({'error': 'Введите корректный email!'}), 400

        hashed_password = generate_password_hash(password)
        user_id = secrets.token_hex(8)

        conn = get_db_connection()
        try:
            conn.execute(
                'INSERT INTO users (id, username, password_hash, email) VALUES (?, ?, ?, ?)',
                (user_id, username, hashed_password, email if email else None)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            return jsonify({'error': 'Пользователь с таким логином уже существует!'}), 400
        finally:
            conn.close()

        return jsonify({'status': 'success', 'redirect_url': url_for('login')})

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        email = request.form.get('email', '').strip()

        if len(username) < 3:
            return jsonify({'error': 'Имя пользователя должно быть не короче 3 символов!'}), 400

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            if user['email']:
                if not email:
                    return jsonify({'error': 'Для этого аккаунта требуется ввод email!'}), 401
                if email != user['email']:
                    return jsonify({'error': 'Неверный email для данного аккаунта!'}), 401

            session['user_id'] = user['id']
            session['username'] = user['username']
            return jsonify({'status': 'success', 'redirect_url': url_for('index')})
        else:
            return jsonify({'error': 'Неверный логин или пароль!'}), 401

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ==============================================================================
# 6. ОСНОВНЫЕ СТРАНИЦЫ ПРИЛОЖЕНИЯ И ПРОСМОТР
# ==============================================================================

@app.route('/')
def index():
    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    limit = 16
    offset = (page - 1) * limit

    conn = get_db_connection()
    if query:
        videos_raw = conn.execute(
            '''
            SELECT v.*, u.avatar as author_avatar 
            FROM videos v 
            LEFT JOIN users u ON v.author = u.username 
            WHERE (v.title LIKE ? OR v.tags LIKE ?) 
            ORDER BY v.timestamp DESC LIMIT ? OFFSET ?
            ''',
            (f'%{query}%', f'%{query}%', limit, offset)
        ).fetchall()
    else:
        videos_raw = conn.execute(
            '''
            SELECT v.*, u.avatar as author_avatar 
            FROM videos v 
            LEFT JOIN users u ON v.author = u.username 
            ORDER BY RANDOM() LIMIT ? OFFSET ?
            ''',
            (limit, offset)
        ).fetchall()
    conn.close()

    videos_list = []
    for v in videos_raw:
        if not is_video_banned(v['id']):
            author_avatar_url = None
            if v['author_avatar']:
                author_avatar_url = url_for('static', filename=f"avatars/{v['author_avatar']}")

            videos_list.append({
                'id': v['id'],
                'title': v['title'],
                'author': v['author'] if v['author'] else 'Аноним',
                'author_avatar': author_avatar_url,
                'views': v['views'],
                'filename': v['filename'],
                'video_url': url_for('serve_video', video_id=v['id'], filename=v['filename']),
                'page_url': url_for('video_page', video_id=v['id']),
                'channel_url': url_for('channel_page', username=v['author'] if v['author'] else 'Аноним')
            })

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify(videos_list)

    return render_template('index.html', videos=videos_list)

@app.route('/video/<video_id>')
def video_page(video_id):
    if is_video_banned(video_id):
        return render_template('video.html', video_banned=True, video={'id': video_id})

    conn = get_db_connection()
    conn.execute('UPDATE videos SET views = views + 1 WHERE id = ?', (video_id,))
    
    if 'user_id' in session:
        user_id = session['user_id']
        conn.execute('DELETE FROM history WHERE user_id = ? AND video_id = ?', (user_id, video_id))
        conn.execute('INSERT INTO history (user_id, video_id) VALUES (?, ?)', (user_id, video_id))
        
    conn.commit()
    
    video = conn.execute('''
        SELECT v.*, u.avatar as author_avatar 
        FROM videos v 
        LEFT JOIN users u ON v.author = u.username 
        WHERE v.id = ?
    ''', (video_id,)).fetchone()
    if video is None:
        conn.close()
        return render_template('messages/404.html'), 404
        
    sub_count_query = conn.execute('SELECT COUNT(*) FROM subscriptions WHERE author = ?', (video['author'],)).fetchone()
    sub_count = sub_count_query[0] if sub_count_query else 0
        
    is_subscribed = False
    if 'username' in session:
        sub_check = conn.execute(
            'SELECT 1 FROM subscriptions WHERE subscriber = ? AND author = ?',
            (session['username'], video['author'])
        ).fetchone()
        if sub_check:
            is_subscribed = True
            
    recommendations = conn.execute('''
        SELECT * FROM videos WHERE id != ? ORDER BY RANDOM() LIMIT 8 OFFSET 0
    ''', (video_id,)).fetchall()
    conn.close()

    return render_template('video.html', video=video, is_subscribed=is_subscribed, sub_count=sub_count, recommendations=recommendations)

@app.route('/history')
def history_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    videos_raw = conn.execute('''
        SELECT v.*, u.avatar as author_avatar FROM videos v
        JOIN history h ON v.id = h.video_id
        LEFT JOIN users u ON v.author = u.username
        WHERE h.user_id = ?
        ORDER BY h.viewed_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    
    videos_list = []
    for v in videos_raw:
        if not is_video_banned(v['id']):
            author_avatar_url = None
            if v['author_avatar']:
                author_avatar_url = url_for('static', filename=f"avatars/{v['author_avatar']}")

            videos_list.append({
                'id': v['id'],
                'title': v['title'],
                'author': v['author'] if v['author'] else 'Аноним',
                'author_avatar': author_avatar_url,
                'views': v['views'],
                'filename': v['filename'],
                'video_url': url_for('serve_video', video_id=v['id'], filename=v['filename']),
                'page_url': url_for('video_page', video_id=v['id']),
                'channel_url': url_for('channel_page', username=v['author'] if v['author'] else 'Аноним')
            })
    
    return render_template('index.html', videos=videos_list, page_title="История просмотров")

@app.route('/liked')
def liked_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    videos_raw = conn.execute('''
        SELECT v.*, u.avatar as author_avatar FROM videos v
        JOIN likes_tracker l ON v.id = l.video_id
        LEFT JOIN users u ON v.author = u.username
        WHERE l.user_id = ? AND l.type = 'like'
        ORDER BY v.timestamp DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    
    videos_list = []
    for v in videos_raw:
        if not is_video_banned(v['id']):
            author_avatar_url = None
            if v['author_avatar']:
                author_avatar_url = url_for('static', filename=f"avatars/{v['author_avatar']}")

            videos_list.append({
                'id': v['id'],
                'title': v['title'],
                'author': v['author'] if v['author'] else 'Аноним',
                'author_avatar': author_avatar_url,
                'views': v['views'],
                'filename': v['filename'],
                'video_url': url_for('serve_video', video_id=v['id'], filename=v['filename']),
                'page_url': url_for('video_page', video_id=v['id']),
                'channel_url': url_for('channel_page', username=v['author'] if v['author'] else 'Аноним')
            })
    
    return render_template('index.html', videos=videos_list, page_title="Понравившиеся видео")

@app.route('/channel/<username>')
def channel_page(username):
    sort_type = request.args.get('sort', 'newest')
    conn = get_db_connection()
    
    channel_user = conn.execute('SELECT avatar FROM users WHERE username = ?', (username,)).fetchone()
    
    channel_user_avatar = None
    if channel_user and channel_user['avatar']:
        channel_user_avatar = url_for('static', filename=f'avatars/{channel_user["avatar"]}')
    
    query = 'SELECT * FROM videos WHERE author = ?'
    if sort_type == 'oldest':
        query += ' ORDER BY timestamp ASC'
    elif sort_type == 'popular':
        query += ' ORDER BY views DESC'
    else:
        query += ' ORDER BY timestamp DESC'
        
    user_videos = conn.execute(query, (username,)).fetchall()
    
    analytics = conn.execute('''
        SELECT COUNT(id) as total_videos, SUM(views) as total_views, SUM(likes) as total_likes
        FROM videos WHERE author = ?
    ''', (username,)).fetchone()
    
    sub_count = conn.execute('SELECT COUNT(*) FROM subscriptions WHERE author = ?', (username,)).fetchone()[0]
    
    is_subscribed = False
    if 'username' in session:
        sub_check = conn.execute(
            'SELECT 1 FROM subscriptions WHERE subscriber = ? AND author = ?',
            (session['username'], username)
        ).fetchone()
        if sub_check:
            is_subscribed = True

    conn.close()
    
    stats = {
        'total_videos': analytics['total_videos'] or 0,
        'total_views': analytics['total_views'] or 0,
        'total_likes': analytics['total_likes'] or 0,
        'sub_count': sub_count
    }
    
    return render_template(
        'channel.html', 
        username=username, 
        channel_user_avatar=channel_user_avatar, 
        videos=user_videos, 
        stats=stats, 
        current_sort=sort_type, 
        is_subscribed=is_subscribed
    )

@app.route('/updates')
def updates_page():
    conn = get_db_connection()
    updates = conn.execute('SELECT * FROM updates ORDER BY timestamp DESC').fetchall()
    conn.close()
    return render_template('updates.html', updates=updates)

@app.route('/pay_subscriptions')
def subscriptions_page():
    return render_template('subscriptions_pay.html')

# ==============================================================================
# 7. ЛИЧНЫЙ КАБИНЕТ, ТВОРЧЕСКАЯ СТУДИЯ И ЗАГРУЗКА
# ==============================================================================

@app.route('/account', methods=['GET', 'POST'])
def account_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()

    if request.method == 'POST':
        new_username = request.form.get('username', '').strip()
        new_email = request.form.get('email', '').strip()

        if not new_username or len(new_username) < 3:
            conn.close()
            return "Имя пользователя должно быть не короче 3 символов!", 400

        if new_email and not validate_email(new_email):
            conn.close()
            return "Введите корректный email адрес!", 400

        old_username = session['username']
        try:
            conn.execute('UPDATE users SET username = ?, email = ? WHERE id = ?',
                         (new_username, new_email if new_email else None, session['user_id']))
            conn.execute('UPDATE videos SET author = ? WHERE author = ?', (new_username, old_username))
            conn.execute('UPDATE subscriptions SET subscriber = ? WHERE subscriber = ?', (new_username, old_username))
            conn.execute('UPDATE subscriptions SET author = ? WHERE author = ?', (new_username, old_username))
            conn.execute('UPDATE comments SET author = ? WHERE author = ?', (new_username, old_username))
            conn.commit()
            session['username'] = new_username
            return redirect(url_for('account_page'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Пользователь с таким логином уже существует!", 400
        finally:
            conn.close()
            
    return render_template('account.html', user=user)

@app.route('/account/upload-avatar', methods=['POST'])
def upload_avatar():
    if 'user_id' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    if 'avatar' not in request.files:
        return jsonify({'status': 'error', 'message': 'Файл не выбран'}), 400

    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Файл не выбран'}), 400

    if file and allowed_avatar_file(file.filename):
        os.makedirs(AVATAR_FOLDER, exist_ok=True)
        ext = file.filename.rsplit('.', 1)[1].lower()
        avatar_filename = f"avatar_{session['user_id']}_{int(time.time())}.{ext}"
        filepath = os.path.join(AVATAR_FOLDER, avatar_filename)
        
        file.save(filepath)

        conn = get_db_connection()
        old_avatar = conn.execute('SELECT avatar FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        if old_avatar and old_avatar['avatar']:
            old_path = os.path.join(AVATAR_FOLDER, old_avatar['avatar'])
            if os.path.exists(old_path):
                try:
                    os.remove(old_path)
                except Exception as e:
                    print(f"Ошибка удаления старого аватара: {e}")

        conn.execute('UPDATE users SET avatar = ? WHERE id = ?', (avatar_filename, session['user_id']))
        conn.commit()
        conn.close()

        avatar_url = url_for('static', filename=f'avatars/{avatar_filename}')
        return jsonify({'status': 'success', 'avatar_url': avatar_url})

    return jsonify({'status': 'error', 'message': 'Неподдерживаемый формат файла (разрешены PNG, JPG, JPEG, GIF, WEBP)'}), 400

@app.route('/account/change-password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    current_password = request.form.get('current_password', '').strip()
    new_password = request.form.get('new_password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()
    
    if not current_password or not new_password or not confirm_password:
        return "Все поля должны быть заполнены!", 400
        
    if new_password != confirm_password:
        return "Новые пароли не совпадают!", 400
        
    if len(new_password) < 6:
        return "Новый пароль должен быть не короче 6 символов!", 400

    conn = get_db_connection()
    user = conn.execute('SELECT password_hash FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if not user:
        conn.close()
        return "Пользователь не найден!", 404

    if not check_password_hash(user['password_hash'], current_password):
        conn.close()
        return "Неверный текущий пароль!", 400
        
    hashed_password = generate_password_hash(new_password)
    conn.execute('UPDATE users SET password_hash = ? WHERE id = ?', (hashed_password, session['user_id']))
    conn.commit()
    conn.close()
    
    return redirect(url_for('account_page'))

@app.route('/account/delete', methods=['POST'])
def delete_account():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    username = session['username']
    
    conn = get_db_connection()
    user_videos = conn.execute('SELECT id FROM videos WHERE author = ?', (username,)).fetchall()
    
    for video in user_videos:
        try:
            video_dir = os.path.join(app.config['UPLOAD_FOLDER'], video['id'])
            if os.path.exists(video_dir):
                shutil.rmtree(video_dir)
        except Exception as e:
            print(f"Ошибка удаления файлов видео при удалении аккаунта: {e}")

    for video in user_videos:
        conn.execute('DELETE FROM comments WHERE video_id = ?', (video['id'],))
        conn.execute('DELETE FROM history WHERE video_id = ?', (video['id'],))
        conn.execute('DELETE FROM likes_tracker WHERE video_id = ?', (video['id'],))
        conn.execute('DELETE FROM view_logs WHERE video_id = ?', (video['id'],))
        
    conn.execute('DELETE FROM videos WHERE author = ?', (username,))
    conn.execute('DELETE FROM comments WHERE author = ?', (username,))
    conn.execute('DELETE FROM subscriptions WHERE subscriber = ? OR author = ?', (username, username))
    conn.execute('DELETE FROM history WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM likes_tracker WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    
    conn.commit()
    conn.close()
    
    session.clear()
    return redirect(url_for('index'))

@app.route('/upload', methods=['GET', 'POST'])
def upload_video():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        tags = request.form.get('tags')
        file = request.files.get('video_file')

        if file and allowed_file(file.filename):
            random_url_id = secrets.token_urlsafe(8)
            video_dir = os.path.join(app.config['UPLOAD_FOLDER'], random_url_id)
            os.makedirs(video_dir, exist_ok=True)
            
            orig_ext = file.filename.rsplit('.', 1)[1].lower()
            original_filename = f"original.{orig_ext}"
            original_path = os.path.join(video_dir, original_filename)
            file.save(original_path)

            ok, error_msg = validate_video(original_path, title, description, tags)
            if not ok:
                try:
                    shutil.rmtree(video_dir)
                except Exception as e:
                    print(f"Ошибка удаления папки после неудачной валидации: {e}")
                return jsonify({'status': 'error', 'message': error_msg}), 400

            compressed_filename = "compressed.mp4"
            compressed_path = os.path.join(video_dir, compressed_filename)

            conn = get_db_connection()
            conn.execute(
                'INSERT INTO videos (id, title, description, tags, filename, author) VALUES (?, ?, ?, ?, ?, ?)',
                (random_url_id, title, description, tags, compressed_filename, session.get('username'))
            )
            conn.commit()
            conn.close()
            
            threading.Thread(target=compress_video_background, args=(random_url_id, original_path, compressed_path)).start()
            return jsonify({'status': 'processing', 'video_id': random_url_id, 'redirect_url': url_for('index')})
        else:
            return jsonify({'status': 'error', 'message': 'Недопустимый формат файла. Разрешены: MP4, AVI, MOV, MKV.'}), 400

    return render_template('upload.html')

@app.route('/studio')
def studio_dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    username = session['username']
    
    videos = conn.execute('''
        SELECT v.*, COUNT(c.id) as comment_count 
        FROM videos v 
        LEFT JOIN comments c ON v.id = c.video_id 
        WHERE v.author = ? 
        GROUP BY v.id
        ORDER BY v.timestamp DESC
    ''', (username,)).fetchall()

    months_ru = {
        1: 'янв', 2: 'фев', 3: 'мар', 4: 'апр', 5: 'май', 6: 'июн',
        7: 'июл', 8: 'авг', 9: 'сен', 10: 'окт', 11: 'ноя', 12: 'дек'
    }

    subs_count = conn.execute('SELECT COUNT(*) FROM subscriptions WHERE author = ?', (username,)).fetchone()[0]
    
    labels, views_data, watch_time_data, subs_data = [], [], [], []
    today = datetime.datetime.now()
    
    for i in range(29, -1, -1):
        day = today - datetime.timedelta(days=i)
        day_label = f"{day.day} {months_ru[day.month]}. {day.year} г."
        labels.append(day_label)
        
        day_start = day.strftime('%Y-%m-%d 00:00:00')
        day_end = day.strftime('%Y-%m-%d 23:59:59')
        
        views_day = conn.execute('''
            SELECT COUNT(wl.id) FROM view_logs wl
            JOIN videos v ON wl.video_id = v.id
            WHERE v.author = ? AND wl.viewed_at BETWEEN ? AND ?
        ''', (username, day_start, day_end)).fetchone()[0] or 0
        
        total_seconds_day = conn.execute('''
            SELECT SUM(wl.duration_seconds) FROM view_logs wl
            JOIN videos v ON wl.video_id = v.id
            WHERE v.author = ? AND wl.viewed_at BETWEEN ? AND ?
        ''', (username, day_start, day_end)).fetchone()[0] or 0
        
        watch_time_day = round(total_seconds_day / 3600.0, 2)
        
        subs_day = conn.execute('''
            SELECT COUNT(*) FROM subscriptions 
            WHERE author = ? AND timestamp BETWEEN ? AND ?
        ''', (username, day_start, day_end)).fetchone()[0] or 0
            
        views_data.append(views_day)
        watch_time_data.append(watch_time_day)
        subs_data.append(subs_day)
        
    total_views_30 = sum(views_data)
    total_watch_30 = round(sum(watch_time_data), 1)
    total_subs_30 = sum(subs_data)
    
    conn.close()
    
    return render_template(
        'studio.html', 
        videos=videos, 
        subs_count=subs_count,
        views_30_days=total_views_30,
        analytics_data={
            'labels': labels,
            'views': views_data,
            'watch_time': watch_time_data,
            'subs': subs_data,
            'totals': {
                'views': total_views_30,
                'watch_time': total_watch_30,
                'subs': total_subs_30
            }
        }
    )

# ==============================================================================
# 8. СТАТИКА И СТРИМИНГ МЕДИАФАЙЛОВ
# ==============================================================================

@app.route('/content/<video_id>/<filename>')
def serve_video(video_id, filename):
    video_dir = os.path.join(app.config['UPLOAD_FOLDER'], video_id)
    
    if filename == 'compressed.mp4':
        try:
            timestamp = os.path.getctime(video_dir)
            date_obj = datetime.datetime.fromtimestamp(timestamp)
            download_name = date_obj.strftime("%Y-%m-%d_%H-%M-%S.mp4")
        except Exception:
            download_name = "video.mp4"
            
        return send_from_directory(
            video_dir, 
            filename, 
            as_attachment=True,
            download_name=download_name
        )
        
    return send_from_directory(video_dir, filename)

# ==============================================================================
# 9. ПОЛЬЗОВАТЕЛЬСКОЕ И ОБЩЕЕ API ПРИЛОЖЕНИЯ
# ==============================================================================

@app.route('/api/video/<video_id>/recommendations')
def api_recommendations(video_id):
    page = request.args.get('page', 1, type=int)
    limit = 8
    offset = (page - 1) * limit
    
    conn = get_db_connection()
    recommendations_raw = conn.execute('''
        SELECT * FROM videos WHERE id != ? ORDER BY RANDOM() LIMIT ? OFFSET ?
    ''', (video_id, limit, offset)).fetchall()
    conn.close()

    videos_list = []
    for v in recommendations_raw:
        if not is_video_banned(v['id']):
            videos_list.append({
                'id': v['id'],
                'title': v['title'],
                'author': v['author'] if v['author'] else 'Аноним',
                'views': v['views'],
                'video_url': url_for('serve_video', video_id=v['id'], filename=v['filename']),
                'page_url': url_for('video_page', video_id=v['id']),
                'channel_url': url_for('channel_page', username=v['author'] if v['author'] else 'Аноним')
            })
            
    return jsonify(videos_list)

@app.route('/api/report_video', methods=['POST'])
def report_video():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    data = request.get_json() or {}
    video_id = data.get('video_id')
    category = data.get('category')
    additional_info = data.get('additional_info', '').strip()

    if not video_id or not category:
        return jsonify({'status': 'error', 'message': 'Не указан ID видео или категория'}), 400

    if category not in CATEGORIES:
        return jsonify({'status': 'error', 'message': 'Недопустимая категория'}), 400

    conn = get_db_connection()
    video = conn.execute('SELECT author, title FROM videos WHERE id = ?', (video_id,)).fetchone()
    conn.close()
    if not video:
        return jsonify({'status': 'error', 'message': 'Видео не найдено'}), 404

    reporter = session['username']
    offender = video['author']
    category_name = CATEGORIES[category]

    number = get_next_report_number(category)
    date_str = datetime.datetime.now().strftime('%Y-%m-%d')
    filename = f"{date_str}_{number}.txt"
    filepath = os.path.join(REPORTS_ROOT, category, filename)

    extra = additional_info if additional_info else category_name

    content = f"""Отправитель: {reporter}
Нарушитель: {offender}
Дополнительная информация: {extra}
Дата: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Ссылка на видео: {request.url_root}video/{video_id}
"""

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Ошибка записи файла: {str(e)}'}), 500

    return jsonify({'status': 'success', 'message': 'Жалоба успешно отправлена'})

@app.route('/api/compression_status/<video_id>')
def compression_status(video_id):
    progress = compression_progress.get(video_id, 0)
    return jsonify({'progress': progress})

@app.route('/api/subscribe/<author_username>', methods=['POST'])
def toggle_subscribe(author_username):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Log in required'}), 401
    
    subscriber = session['username']
    if subscriber == author_username:
        return jsonify({'status': 'error', 'message': 'Нельзя подписаться на самого себя'}), 400
        
    conn = get_db_connection()
    check = conn.execute('SELECT 1 FROM subscriptions WHERE subscriber = ? AND author = ?', (subscriber, author_username)).fetchone()
    
    if check:
        conn.execute('DELETE FROM subscriptions WHERE subscriber = ? AND author = ?', (subscriber, author_username))
        action = 'unsubscribed'
    else:
        conn.execute('INSERT INTO subscriptions (subscriber, author) VALUES (?, ?)', (subscriber, author_username))
        action = 'subscribed'
        
    conn.commit()
    sub_count = conn.execute('SELECT COUNT(*) FROM subscriptions WHERE author = ?', (author_username,)).fetchone()[0]
    conn.close()
    
    return jsonify({'status': 'success', 'action': action, 'sub_count': sub_count})

@app.route('/subscribe', methods=['POST'])
def subscribe():
    if 'username' not in session:
        return jsonify({'success': False, 'redirect': url_for('login')}), 401
    
    data = request.get_json()
    author = data.get('author')
    subscriber = session['username']
    
    if not author or author == subscriber:
        return jsonify({'success': False, 'error': 'Нельзя подписаться на самого себя'}), 400
        
    conn = get_db_connection()
    sub_check = conn.execute(
        'SELECT 1 FROM subscriptions WHERE subscriber = ? AND author = ?',
        (subscriber, author)
    ).fetchone()
    
    if sub_check:
        conn.execute('DELETE FROM subscriptions WHERE subscriber = ? AND author = ?', (subscriber, author))
        is_subscribed = False
    else:
        conn.execute('INSERT INTO subscriptions (subscriber, author) VALUES (?, ?)', (subscriber, author))
        is_subscribed = True
        
    conn.commit()
    sub_count = conn.execute('SELECT COUNT(*) FROM subscriptions WHERE author = ?', (author,)).fetchone()[0]
    conn.close()
    
    return jsonify({
        'success': True, 
        'is_subscribed': is_subscribed,
        'sub_count': sub_count
    })

@app.route('/api/vote/<video_id>', methods=['POST'])
def api_vote(video_id):
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Требуется авторизация'}), 401
        
    user_id = session['user_id']
    data = request.get_json() or {}
    like_delta = int(data.get('like_delta', 0))
    dislike_delta = int(data.get('dislike_delta', 0))
    
    conn = get_db_connection()
    action_type = None
    if like_delta > 0: action_type = 'like'
    elif dislike_delta > 0: action_type = 'dislike'
    
    if action_type:
        conn.execute('''
            INSERT INTO likes_tracker (user_id, video_id, type) 
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, video_id) DO UPDATE SET type = excluded.type
        ''', (user_id, video_id, action_type))
    else:
        conn.execute('DELETE FROM likes_tracker WHERE user_id = ? AND video_id = ?', (user_id, video_id))

    conn.execute(
        'UPDATE videos SET likes = likes + ?, dislikes = dislikes + ? WHERE id = ?',
        (like_delta, dislike_delta, video_id)
    )
    conn.commit()
    
    video = conn.execute('SELECT likes, dislikes FROM videos WHERE id = ?', (video_id,)).fetchone()
    conn.close()
    
    return jsonify({
        'likes': video['likes'] if video['likes'] is not None else 0,
        'dislikes': video['dislikes'] if video['dislikes'] is not None else 0
    })

@app.route('/api/comment/<video_id>', methods=['POST'])
def api_add_comment(video_id):
    data = request.get_json() or {}
    text = data.get('text', '').strip()
    author = session.get('username', 'Аноним')
    
    if text:
        conn = get_db_connection()
        conn.execute('INSERT INTO comments (video_id, author, text) VALUES (?, ?, ?)', (video_id, author, text))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error', 'message': 'Пустой комментарий'}), 400

@app.route('/api/comments/<video_id>', methods=['GET'])
def get_comments(video_id):
    sort_by = request.args.get('sort', 'newest')
    order = 'DESC' if sort_by == 'newest' else 'ASC'
    
    conn = get_db_connection()
    comments = conn.execute(
        f'SELECT text, author, timestamp FROM comments WHERE video_id = ? ORDER BY timestamp {order}', 
        (video_id,)
    ).fetchall()
    conn.close()
    
    return jsonify([{'text': c['text'], 'author': c['author'], 'timestamp': c['timestamp']} for c in comments])

@app.route('/api/delete_video/<video_id>', methods=['POST'])
def api_delete_video(video_id):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
        
    username = session['username']
    conn = get_db_connection()
    video = conn.execute('SELECT filename, author FROM videos WHERE id = ?', (video_id,)).fetchone()
    
    if not video:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Видео не найдено'}), 404
        
    if video['author'] != username:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Нет прав на удаление этого видео'}), 403
        
    try:
        video_dir = os.path.join(app.config['UPLOAD_FOLDER'], video_id)
        if os.path.exists(video_dir):
            shutil.rmtree(video_dir)
    except Exception as e:
        print(f"Ошибка при удалении файла: {e}")

    conn.execute('DELETE FROM comments WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM history WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM likes_tracker WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM videos WHERE id = ?', (video_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'message': 'Видео успешно удалено'})

@app.route('/api/edit_video/<video_id>', methods=['POST'])
def api_edit_video(video_id):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    data = request.get_json()
    if not data or 'title' not in data:
        return jsonify({'status': 'error', 'message': 'Неверные данные'}), 400

    title = data['title'].strip()
    description = data.get('description', '')
    tags = data.get('tags', '')

    if not title:
        return jsonify({'status': 'error', 'message': 'Название не может быть пустым'}), 400

    conn = get_db_connection()
    video = conn.execute('SELECT author FROM videos WHERE id = ?', (video_id,)).fetchone()

    if not video:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Видео не найдено'}), 404

    if video['author'] != session['username']:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Нет прав на редактирование этого видео'}), 403

    conn.execute('''
        UPDATE videos
        SET title = ?, description = ?, tags = ?
        WHERE id = ?
    ''', (title, description, tags, video_id))

    conn.commit()
    conn.close()

    return jsonify({'status': 'success', 'message': 'Видео успешно обновлено'})

@app.route('/api/log_watch_time', methods=['POST'])
def log_watch_time():
    data = request.get_json()
    if not data or 'video_id' not in data:
        return jsonify({'status': 'error'}), 400
        
    video_id = data['video_id']
    log_id = data.get('log_id')
    seconds = int(data.get('seconds', 0))

    conn = get_db_connection()

    if log_id:
        if 0 < seconds <= 86400:
            conn.execute('''
                UPDATE view_logs 
                SET duration_seconds = duration_seconds + ? 
                WHERE id = ?
            ''', (seconds, log_id))
            conn.commit()
        conn.close()
        return jsonify({'status': 'updated'}), 200
    else:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO view_logs (video_id, duration_seconds) 
            VALUES (?, 0)
        ''', (video_id,))
        inserted_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return jsonify({'status': 'created', 'log_id': inserted_id}), 200

@app.route('/api/updates/add', methods=['POST'])
def add_update():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
    if not is_moderator(session['username']):
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    data = request.get_json()
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    if not title or not content:
        return jsonify({'status': 'error', 'message': 'Заполните все поля'}), 400

    conn = get_db_connection()
    conn.execute('INSERT INTO updates (title, content, author) VALUES (?, ?, ?)',
                 (title, content, session['username']))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

@app.route('/api/updates/delete/<int:update_id>', methods=['POST'])
def delete_update(update_id):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
    if not is_moderator(session['username']):
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    conn = get_db_connection()
    update = conn.execute('SELECT * FROM updates WHERE id = ?', (update_id,)).fetchone()
    if not update:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Запись не найдена'}), 404

    conn.execute('DELETE FROM updates WHERE id = ?', (update_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

# -------------------- ПОСТЫ СООБЩЕСТВА --------------------

@app.route('/api/community/posts/<username>')
def get_community_posts(username):
    conn = get_db_connection()
    posts = conn.execute(
        'SELECT * FROM community_posts WHERE author = ? ORDER BY timestamp DESC',
        (username,)
    ).fetchall()
    conn.close()
    return jsonify([dict(p) for p in posts])

@app.route('/api/community/post', methods=['POST'])
def create_community_post():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    data = request.get_json()
    text = data.get('text', '').strip()
    if not text:
        return jsonify({'status': 'error', 'message': 'Текст поста не может быть пустым'}), 400

    author = session['username']
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO community_posts (author, text) VALUES (?, ?)',
        (author, text)
    )
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': 'Пост опубликован'})

@app.route('/api/community/like/<int:post_id>', methods=['POST'])
def like_community_post(post_id):
    if 'user_id' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    user_id = session['user_id']
    conn = get_db_connection()

    existing = conn.execute(
        'SELECT 1 FROM post_likes WHERE user_id = ? AND post_id = ?',
        (user_id, post_id)
    ).fetchone()

    if existing:
        conn.execute('DELETE FROM post_likes WHERE user_id = ? AND post_id = ?', (user_id, post_id))
        conn.execute('UPDATE community_posts SET likes = likes - 1 WHERE id = ?', (post_id,))
        action = 'unliked'
    else:
        conn.execute('INSERT INTO post_likes (user_id, post_id) VALUES (?, ?)', (user_id, post_id))
        conn.execute('UPDATE community_posts SET likes = likes + 1 WHERE id = ?', (post_id,))
        action = 'liked'

    conn.commit()
    new_likes = conn.execute('SELECT likes FROM community_posts WHERE id = ?', (post_id,)).fetchone()[0]
    conn.close()
    return jsonify({'status': 'success', 'action': action, 'likes': new_likes})

@app.route('/api/community/delete/<int:post_id>', methods=['POST'])
def delete_community_post(post_id):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401

    conn = get_db_connection()
    post = conn.execute('SELECT author FROM community_posts WHERE id = ?', (post_id,)).fetchone()
    if not post:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Пост не найден'}), 404

    if post['author'] != session['username']:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Нет прав на удаление'}), 403

    conn.execute('DELETE FROM community_posts WHERE id = ?', (post_id,))
    conn.execute('DELETE FROM post_likes WHERE post_id = ?', (post_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': 'Пост удалён'})

# ==============================================================================
# 10. АДМИНИСТРАТИВНАЯ ПАНЕЛЬ И МОДЕРАЦИЯ (API & ROUTES)
# ==============================================================================

class AdminDashboardView(AdminIndexView):
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for('admin_login'))
        
        conn = get_db_connection()
        users_raw = conn.execute('''
            SELECT 
                u.id, 
                u.username,
                (SELECT COUNT(*) FROM videos WHERE author = u.username) as video_count,
                (SELECT COUNT(*) FROM comments WHERE author = u.username) as comment_count,
                (SELECT COUNT(*) FROM likes_tracker WHERE user_id = u.id AND type = 'like') as likes_given,
                (SELECT COUNT(*) FROM likes_tracker WHERE user_id = u.id AND type = 'dislike') as dislikes_given
            FROM users u
        ''').fetchall()
        
        active_users = []
        banned_users = []
        
        for u in users_raw:
            user_data = {
                'id': u['id'],
                'username': u['username'],
                'video_count': u['video_count'] or 0,
                'comment_count': u['comment_count'] or 0,
                'likes_given': u['likes_given'] or 0,
                'dislikes_given': u['dislikes_given'] or 0
            }
            if is_user_banned(u['username']):
                banned_users.append(user_data)
            else:
                active_users.append(user_data)

        reports_by_category = {}
        reports_dir = os.path.join(app.root_path, 'reports')
        category_titles = CATEGORIES

        if os.path.exists(reports_dir):
            for cat_key, cat_name_ru in category_titles.items():
                cat_path = os.path.join(reports_dir, cat_key)
                reports_by_category[cat_key] = {
                    'title': cat_name_ru,
                    'files': []
                }
                
                if os.path.exists(cat_path) and os.path.isdir(cat_path):
                    file_list = sorted(os.listdir(cat_path), reverse=True)
                    for filename in file_list:
                        if filename.endswith('.txt'):
                            file_path = os.path.join(cat_path, filename)
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()
                                is_checked = content.startswith("[STATUS: CHECKED]")
                            
                            reports_by_category[cat_key]['files'].append({
                                'filename': filename,
                                'content': content,
                                'is_checked': is_checked
                            })

        conn.close()

        return self.render(
            'admin/index.html',
            active_users=active_users,
            banned_users=banned_users,
            reports_by_category=reports_by_category
        )

admin = flask_admin.Admin(app, name='Панель управления', index_view=AdminDashboardView(), url='/admin')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and user.password == password and user.is_admin:
            login_user(user)
            return redirect('/admin')
        else:
            flash('Неверный логин, пароль или недостаточные права доступа', 'danger')

    return render_template('admin/login.html')

@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('admin_login'))

# -------------------- МОДЕРАЦИЯ И БАНЫ --------------------

@app.route('/api/moderation/ban_video', methods=['POST'])
def ban_video():
    if not is_moderator(session.get('username')):
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    data = request.get_json() or {}
    video_id = data.get('video_id')
    if not video_id:
        return jsonify({'status': 'error', 'message': 'ID видео не указан'}), 400

    video_url = request.url_root + 'video/' + video_id
    ensure_file_exists(BANNED_VIDEOS_FILE)

    with open(BANNED_VIDEOS_FILE, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f]
    
    if video_url not in lines:
        with open(BANNED_VIDEOS_FILE, 'a', encoding='utf-8') as f:
            f.write(video_url + '\n')

    return jsonify({'status': 'success', 'message': 'Видео успешно заблокировано'})

@app.route('/api/moderation/ban_user', methods=['POST'])
def ban_user():
    if not session.get('username') or not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    data = request.get_json() or {}
    identifier = data.get('username') or data.get('user_id')

    if not identifier:
        return jsonify({'status': 'error', 'message': 'Идентификатор не указан'}), 400

    conn = get_db_connection()
    user = conn.execute('SELECT id, username, is_banned FROM users WHERE id = ? OR username = ?', (identifier, identifier)).fetchone()

    if not user:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404

    current_banned = user['is_banned'] if user['is_banned'] is not None else 0
    new_status = 0 if current_banned else 1

    conn.execute('UPDATE users SET is_banned = ? WHERE id = ?', (new_status, user['id']))
    conn.commit()

    ensure_file_exists(BANNED_USERS_FILE)
    with open(BANNED_USERS_FILE, 'r', encoding='utf-8') as f:
        banned_list = [line.strip() for line in f if line.strip()]

    username = user['username']
    if new_status == 1 and username not in banned_list:
        banned_list.append(username)
    elif new_status == 0 and username in banned_list:
        banned_list.remove(username)

    with open(BANNED_USERS_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(banned_list) + ('\n' if banned_list else ''))

    conn.close()

    action = "заблокирован" if new_status == 1 else "разблокирован"
    return jsonify({'status': 'success', 'message': f'Пользователь {username} {action}', 'is_banned': new_status})

# -------------------- АДМИНИСТРАТИВНОЕ API ДЛЯ БАЗЫ ДАННЫХ --------------------

@app.route('/api/admin/tables')
@login_required
def admin_tables():
    if not current_user.is_admin:
        abort(403)
    conn = get_db_connection()
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    conn.close()
    return jsonify([t['name'] for t in tables])

@app.route('/api/admin/table_data')
@login_required
def admin_table_data():
    if not current_user.is_admin:
        abort(403)
    table = request.args.get('table')
    if not table:
        return jsonify({'error': 'Не указано имя таблицы'}), 400
    limit = request.args.get('limit', 50, type=int)
    conn = get_db_connection()
    try:
        cursor = conn.execute(f"SELECT * FROM {table} LIMIT 0")
        columns = [description[0] for description in cursor.description]
        rows = conn.execute(f"SELECT * FROM {table} LIMIT ?", (limit,)).fetchall()
        data = [dict(row) for row in rows]
        conn.close()
        return jsonify({'columns': columns, 'rows': data})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@app.route('/api/admin/table_schema')
@login_required
def admin_table_schema():
    if not current_user.is_admin:
        abort(403)
    table = request.args.get('table')
    if not table:
        return jsonify({'error': 'Не указано имя таблицы'}), 400
    conn = get_db_connection()
    try:
        pragma = conn.execute(f"PRAGMA table_info({table})").fetchall()
        conn.close()
        return jsonify([dict(p) for p in pragma])
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@app.route('/api/admin/sql', methods=['POST'])
@login_required
def admin_sql():
    if not current_user.is_admin:
        abort(403)
    data = request.get_json()
    query = data.get('query', '').strip()
    if not query:
        return jsonify({'error': 'Запрос не может быть пустым'}), 400

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(query)
        if query.lower().startswith('select'):
            rows = cur.fetchall()
            columns = [description[0] for description in cur.description] if cur.description else []
            data_rows = [dict(row) for row in rows] if rows else []
            conn.commit()
            conn.close()
            return jsonify({'columns': columns, 'rows': data_rows, 'affected': len(rows)})
        else:
            affected = cur.rowcount
            conn.commit()
            conn.close()
            return jsonify({'affected': affected, 'message': f'Запрос выполнен успешно. Затронуто строк: {affected}'})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@app.route('/api/admin/user_details/<username>')
def admin_user_details(username):
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({'error': 'Forbidden'}), 403

    conn = get_db_connection()
    user_db = conn.execute('SELECT id, email, is_banned FROM users WHERE username = ?', (username,)).fetchone()
    
    if not user_db:
        conn.close()
        return jsonify({'error': 'Пользователь не найден'}), 404

    videos_raw = conn.execute('''
        SELECT 
            v.id, v.title, v.views, v.timestamp,
            (SELECT COUNT(*) FROM likes_tracker WHERE video_id = v.id AND type = 'like') as likes_count,
            (SELECT COUNT(*) FROM likes_tracker WHERE video_id = v.id AND type = 'dislike') as dislikes_count,
            (SELECT COUNT(*) FROM comments WHERE video_id = v.id) as comments_count
        FROM videos v
        WHERE v.author = ?
        ORDER BY v.timestamp DESC
    ''', (username,)).fetchall()

    videos = []
    for v in videos_raw:
        comments_raw = conn.execute(
            'SELECT id, author, text, timestamp FROM comments WHERE video_id = ? ORDER BY timestamp DESC', 
            (v['id'],)
        ).fetchall()

        videos.append({
            'id': v['id'],
            'title': v['title'],
            'views': v['views'] or 0,
            'timestamp': str(v['timestamp']),
            'likes': v['likes_count'] or 0,
            'dislikes': v['dislikes_count'] or 0,
            'comments_count': v['comments_count'] or 0,
            'comments': [{'id': c['id'], 'author': c['author'], 'text': c['text'], 'timestamp': str(c['timestamp'])} for c in comments_raw]
        })

    conn.close()
    return jsonify({
        'user_id': user_db['id'],
        'username': username, 
        'email': user_db['email'] or 'Не указан',
        'is_banned': bool(user_db['is_banned']),
        'videos': videos
    })

@app.route('/api/admin/toggle_report_check', methods=['POST'])
def toggle_report_check():
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    data = request.get_json() or {}
    category = data.get('category')
    filename = data.get('filename')
    is_checked = data.get('is_checked', False)

    if not category or not filename:
        return jsonify({'status': 'error', 'message': 'Неверные параметры'}), 400

    file_path = os.path.join(app.root_path, 'reports', category, secure_filename(filename))
    
    if not os.path.exists(file_path):
        return jsonify({'status': 'error', 'message': 'Файл жалобы не найден'}), 404

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        status_tag = "[STATUS: CHECKED]\n"
        
        if is_checked:
            if not content.startswith(status_tag):
                content = status_tag + content
        else:
            if content.startswith(status_tag):
                content = content.replace(status_tag, "", 1)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return jsonify({'status': 'success', 'is_checked': is_checked})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/user/details/<int:user_id>')
@login_required
def get_user_details(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Forbidden'}), 403

    user = User.query.get_or_404(user_id)
    
    videos = [{'id': v.id, 'title': v.title, 'filepath': v.filepath} for v in user.videos]
    likes = [{'id': r.video.id, 'title': r.video.title} for r in user.reactions if r.status == 'like']
    dislikes = [{'id': r.video.id, 'title': r.video.title} for r in user.reactions if r.status == 'dislike']
    comments = [{'id': c.id, 'text': c.text} for c in user.comments]

    return jsonify({
        'videos': videos,
        'likes': likes,
        'dislikes': dislikes,
        'comments': comments
    })

@app.route('/api/video/delete/<video_id>', methods=['POST'])
def delete_video_admin(video_id):
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    conn = get_db_connection()
    video = conn.execute('SELECT id FROM videos WHERE id = ?', (video_id,)).fetchone()

    if not video:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Видео не найдено'}), 404

    try:
        video_dir = os.path.join(app.config['UPLOAD_FOLDER'], video_id)
        if os.path.exists(video_dir):
            shutil.rmtree(video_dir)
    except Exception as e:
        print(f"Ошибка при удалении файлов видео: {e}")

    conn.execute('DELETE FROM comments WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM history WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM likes_tracker WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM view_logs WHERE video_id = ?', (video_id,))
    conn.execute('DELETE FROM videos WHERE id = ?', (video_id,))

    conn.commit()
    conn.close()

    return jsonify({'status': 'success', 'message': 'Видео и связанные данные удалены'})

@app.route('/api/comment/delete/<int:comment_id>', methods=['POST'])
def delete_comment(comment_id):
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Доступ запрещен'}), 403

    conn = get_db_connection()
    comment = conn.execute('SELECT id FROM comments WHERE id = ?', (comment_id,)).fetchone()
    
    if not comment:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Комментарий не найден'}), 404

    conn.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
    conn.commit()
    conn.close()

    return jsonify({'status': 'success', 'message': 'Комментарий успешно удален'})

@app.route('/api/user/toggle-ban/<int:user_id>', methods=['POST'])
@login_required
def toggle_user_ban(user_id):
    if not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Forbidden'}), 403
    user = User.query.get_or_404(user_id)
    user.is_banned = not user.is_banned
    db.session.commit()
    return jsonify({'status': 'success', 'is_banned': user.is_banned})

# ==============================================================================
# 11. ОБРАБОТЧИКИ ОШИБОК
# ==============================================================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('messages/404.html'), 404

@app.errorhandler(403)
def forbidden_error(e):
    return render_template('messages/403.html'), 403

@app.errorhandler(500)
def internal_error(e):
    return render_template('messages/500.html'), 500

# ==============================================================================
# 12. ТОЧКА ВХОДА ПРИЛОЖЕНИЯ
# ==============================================================================

if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with app.app_context():
        init_db()
    app.run(host='0.0.0.0', port=YOUR_PORT, debug=True)