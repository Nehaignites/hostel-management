import os
import sqlite3
from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-change-me')


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'hostel.db')
MEALS = ['breakfast', 'lunch', 'snacks', 'dinner']


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query_db(sql, args=(), one=False):
    conn = get_db()
    rows = conn.execute(sql, args).fetchall()
    conn.close()

    if one:
        return rows[0] if rows else None
    return rows


def execute_db(sql, args=()):
    conn = get_db()
    conn.execute(sql, args)
    conn.commit()
    conn.close()
def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (ValueError, TypeError):
        return False


def valid_month(value):
    try:
        return datetime.strptime(value, '%Y-%m').strftime('%Y-%m') == value
    except (ValueError, TypeError):
        return False

def now_str():
    return datetime.now().strftime('%Y-%m-%d %H:%M')

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in first.', 'warning')
                return redirect(url_for('login'))

            if role and session.get('role') != role:
                flash('You do not have permission to open that page.', 'danger')
                return redirect(url_for('dashboard'))

            return f(*args, **kwargs)
        return wrapper
    return decorator
# ---------- routes ----------

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        user = query_db(
            'SELECT * FROM users WHERE email = ?',
            (email,),
            one=True
        )

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))

        flash('Wrong email or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required()
def dashboard():
    return render_template('dashboard.html')
@app.route('/announcements')
@login_required()
def announcements():

    rows = query_db('''
        SELECT a.id, a.title, a.body, a.created_at,
               u.name AS posted_by
        FROM announcements a
        JOIN users u ON a.posted_by = u.id
        ORDER BY a.created_at DESC, a.id DESC
    ''')

    return render_template('announcements.html', announcements=rows)
@app.route('/announcements/new', methods=['GET', 'POST'])
@login_required('warden')
def announcement_new():

    if request.method == 'POST':

        title = request.form['title'].strip()
        body = request.form['body'].strip()

        if not title or not body:
            flash('Title and message are both required.', 'danger')

        else:
            execute_db(
                '''INSERT INTO announcements
                   (title, body, created_at, posted_by)
                   VALUES (?, ?, ?, ?)''',
                (title, body, now_str(), session['user_id'])
            )

            flash('Announcement posted.', 'success')
            return redirect(url_for('announcements'))

    return render_template('announcement_new.html')
@app.route('/warden/hostelers', methods=['GET', 'POST'])
@login_required('warden')
def hostelers():

    if request.method == 'POST':

        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        room = request.form['room_no'].strip()
        password = request.form['password']

        if not name or not email or not password:
            flash('Name, email and password are required.', 'danger')

        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')

        elif query_db('SELECT id FROM users WHERE email = ?', (email,), one=True):
            flash('That email is already registered.', 'danger')

        else:
            execute_db(
                'INSERT INTO users (name, email, password_hash, role, room_no) VALUES (?, ?, ?, ?, ?)',
                (name, email, generate_password_hash(password), 'hosteler', room)
            )

            flash('Hosteler added.', 'success')
            return redirect(url_for('hostelers'))

    people = query_db(
        'SELECT id, name, email, room_no FROM users WHERE role = ? ORDER BY room_no',
        ('hosteler',)
    )

    return render_template('hostelers.html', people=people)
if __name__ == "__main__":
    app.run(debug=True)