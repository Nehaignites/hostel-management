import os
import calendar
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
OPTOUT_NOTICE_DAYS = 1
STATUSES = ['Open', 'In Progress', 'Resolved']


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

def calculate_fee(user_id, month):
    year, mon = int(month[:4]), int(month[5:7])
    days = calendar.monthrange(year, mon)[1]

    start = month + '-01'
    end = month + '-' + str(days).zfill(2)

    settings = query_db(
        'SELECT * FROM settings WHERE id = 1',
        one=True
    )

    skipped = query_db(
        '''SELECT COUNT(*) AS n FROM mealoptouts
           WHERE user_id = ? AND optout_date BETWEEN ? AND ?''',
        (user_id, start, end),
        one=True
    )['n']

    total_meals = days * len(MEALS)
    eaten = total_meals - skipped

    amount = eaten * settings['per_meal_rate'] + settings['fixed_charge']

    return {
        'month': month,
        'total_meals': total_meals,
        'skipped': skipped,
        'eaten': eaten,
        'rate': settings['per_meal_rate'],
        'fixed': settings['fixed_charge'],
        'amount': amount
    }
@app.route('/optouts', methods=['GET', 'POST'])
@login_required('hosteler')
def optouts():
    user_id = session['user_id']
    earliest = (date.today() +
                timedelta(days=OPTOUT_NOTICE_DAYS)).isoformat()

    if request.method == 'POST':
        optout_date = request.form['optout_date']
        chosen = [m for m in MEALS if request.form.get(m)]

        if not valid_date(optout_date) or optout_date < earliest:
            flash('Pick a valid date on or after ' + earliest + '.', 'danger')
        elif not chosen:
            flash('Tick at least one meal.', 'danger')
        else:
            for meal in chosen:
                execute_db(
                    '''INSERT OR IGNORE INTO mealoptouts
                       (user_id, optout_date, meal)
                       VALUES (?, ?, ?)''',
                    (user_id, optout_date, meal)
                )
            flash('Opt-out saved.', 'success')

        return redirect(url_for('optouts'))

    month = date.today().strftime('%Y-%m')

    upcoming = query_db(
        '''SELECT * FROM mealoptouts
           WHERE user_id = ? AND optout_date >= ?
           ORDER BY optout_date, id''',
        (user_id, date.today().isoformat())
    )

    fee = calculate_fee(user_id, month)

    return render_template(
        'optouts.html',
        meals=MEALS,
        earliest=earliest,
        upcoming=upcoming,
        fee=fee,
        month=month
    )
@app.route('/optouts/<int:optout_id>/delete', methods=['POST'])
@login_required('hosteler')
def optout_delete(optout_id):
    earliest = (date.today() +
                timedelta(days=OPTOUT_NOTICE_DAYS)).isoformat()

    row = query_db(
        'SELECT * FROM mealoptouts WHERE id = ? AND user_id = ?',
        (optout_id, session['user_id']),
        one=True
    )

    if row is None:
        flash('Opt-out not found.', 'danger')
    elif row['optout_date'] < earliest:
        flash('It is too late to cancel that opt-out.', 'danger')
    else:
        execute_db(
            'DELETE FROM mealoptouts WHERE id = ?',
            (optout_id,)
        )
        flash('Opt-out cancelled.', 'success')

    return redirect(url_for('optouts'))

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

    today = date.today().isoformat()

    menu_rows = query_db(
        'SELECT meal, items FROM menu WHERE menu_date = ?',
        (today,)
    )

    by_meal = {r['meal']: r['items'] for r in menu_rows}

    next_clean = query_db(
        '''SELECT * FROM cleaning
           WHERE clean_date >= ?
           ORDER BY clean_date
           LIMIT 1''',
        (today,),
        one=True
    )

    latest = query_db(
        '''SELECT title, body, created_at
           FROM announcements
           ORDER BY created_at DESC, id DESC
           LIMIT 1''',
        one=True
    )

    return render_template(
        'dashboard.html',
        today=today,
        by_meal=by_meal,
        meals=MEALS,
        next_clean=next_clean,
        latest=latest
    )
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
@app.route('/complaints')
@login_required()
def complaints():

    if session['role'] == 'warden':

        rows = query_db('''
            SELECT c.*, u.name, u.room_no
            FROM complaints c
            JOIN users u ON c.user_id = u.id
            ORDER BY CASE c.status
                WHEN 'Resolved' THEN 1
                ELSE 0
            END,
            c.created_at DESC
        ''')

    else:

        rows = query_db(
            'SELECT * FROM complaints WHERE user_id = ? ORDER BY created_at DESC',
            (session['user_id'],)
        )

    return render_template(
        'complaints.html',
        complaints=rows,
        statuses=STATUSES
    )
@app.route('/complaints/new', methods=['GET', 'POST'])
@login_required('hosteler')
def complaint_new():

    if request.method == 'POST':

        title = request.form['title'].strip()
        description = request.form['description'].strip()

        if not title or not description:
            flash('Please fill in both fields.', 'danger')

        else:
            execute_db(
                '''INSERT INTO complaints
                   (user_id, title, description, created_at)
                   VALUES (?, ?, ?, ?)''',
                (session['user_id'], title, description, now_str())
            )

            flash('Complaint logged. The warden will update its status.', 'success')
            return redirect(url_for('complaints'))

    return render_template('complaint_new.html')
@app.route('/complaints/<int:complaint_id>/status', methods=['POST'])
@login_required('warden')
def complaint_status(complaint_id):

    status = request.form['status']

    if status not in STATUSES:
        flash('Invalid status.', 'danger')

    else:
        execute_db(
            'UPDATE complaints SET status = ? WHERE id = ?',
            (status, complaint_id)
        )

        flash('Status updated.', 'success')

    return redirect(url_for('complaints'))
@app.route('/menu')
@login_required()
def menu():

    chosen = request.args.get('date', '')

    if not valid_date(chosen):
        chosen = date.today().isoformat()

    rows = query_db(
        'SELECT meal, items FROM menu WHERE menu_date = ?',
        (chosen,)
    )

    by_meal = {r['meal']: r['items'] for r in rows}

    return render_template(
        'menu.html',
        chosen=chosen,
        by_meal=by_meal,
        meals=MEALS
    )
@app.route('/menu/edit', methods=['GET', 'POST'])
@login_required('warden')
def menu_edit():

    if request.method == 'POST':

        menu_date = request.form['menu_date']
        meal = request.form['meal']
        items = request.form['items'].strip()

        if not valid_date(menu_date) or meal not in MEALS or not items:
            flash('Enter a valid date, meal and items.', 'danger')

        else:
            execute_db('''
                INSERT INTO menu (menu_date, meal, items)
                VALUES (?, ?, ?)
                ON CONFLICT (menu_date, meal)
                DO UPDATE SET items = excluded.items
            ''', (menu_date, meal, items))

            flash('Menu saved.', 'success')

        return redirect(url_for('menu', date=menu_date))

    return render_template(
        'menu_edit.html',
        meals=MEALS,
        today=date.today().isoformat()
    )
@app.route('/cleaning')
@login_required()
def cleaning():

    upcoming = query_db(
        '''SELECT * FROM cleaning
           WHERE clean_date >= ?
           ORDER BY clean_date
           LIMIT 14''',
        (date.today().isoformat(),)
    )

    return render_template('cleaning.html', upcoming=upcoming)
@app.route('/cleaning/edit', methods=['GET', 'POST'])
@login_required('warden')
def cleaning_edit():

    if request.method == 'POST':

        clean_date = request.form['clean_date']
        area = request.form['area'].strip()
        notes = request.form['notes'].strip()

        if not valid_date(clean_date) or not area:
            flash('Enter a valid date and area.', 'danger')

        else:
            execute_db(
                'INSERT INTO cleaning (clean_date, area, notes) VALUES (?, ?, ?)',
                (clean_date, area, notes)
            )

            flash('Cleaning slot added.', 'success')

        return redirect(url_for('cleaning'))

    return render_template(
        'cleaning_edit.html',
        today=date.today().isoformat()
    )
@app.route('/warden/fees', methods=['GET', 'POST'])
@login_required('warden')
def fees_admin():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'settings':
            try:
                rate = float(request.form['per_meal_rate'])
                fixed = float(request.form['fixed_charge'])
            except ValueError:
                flash('Enter numbers only.', 'danger')
            else:
                if rate < 0 or fixed < 0:
                    flash('Amounts cannot be negative.', 'danger')
                else:
                    execute_db(
                        'UPDATE settings SET per_meal_rate = ?, fixed_charge = ? WHERE id = 1',
                        (rate, fixed)
                    )
                    flash('Rates updated. They apply to bills generated from now on.', 'success')

        elif action == 'generate':
            month = request.form.get('month', '')

            if not valid_month(month):
                flash('Choose a valid month.', 'danger')
            else:
                people = query_db(
                    'SELECT id FROM users WHERE role = ?',
                    ('hosteler',)
                )

                made = 0

                for p in people:
                    exists = query_db(
                        'SELECT id FROM fees WHERE user_id = ? AND month = ?',
                        (p['id'], month),
                        one=True
                    )

                    if exists is None:
                        fee = calculate_fee(p['id'], month)

                        execute_db(
                            'INSERT INTO fees (user_id, month, amount) VALUES (?, ?, ?)',
                            (p['id'], month, fee['amount'])
                        )

                        made += 1

                flash(
                    str(made) + ' new bill(s) generated for ' + month + '.',
                    'success'
                )

        return redirect(url_for('fees_admin'))
    month = request.args.get('month', '')

    if not valid_month(month):
        month = date.today().strftime('%Y-%m')

    settings = query_db(
        'SELECT * FROM settings WHERE id = 1',
        one=True
    )

    bills = query_db('''
        SELECT f.*, u.name, u.room_no
        FROM fees f JOIN users u ON f.user_id = u.id
        WHERE f.month = ?
        ORDER BY u.name
    ''', (month,))

    return render_template(
        'fees_admin.html',
        month=month,
        settings=settings,
        bills=bills
    )
@app.route('/warden/fees/<int:fee_id>/paid', methods=['POST'])
@login_required('warden')
def fee_paid(fee_id):
    row = query_db(
        'SELECT month FROM fees WHERE id = ?',
        (fee_id,),
        one=True
    )

    if row is None:
        flash('Bill not found.', 'danger')
        return redirect(url_for('fees_admin'))

    execute_db(
        'UPDATE fees SET paid = 1, paid_on = ? WHERE id = ?',
        (date.today().isoformat(), fee_id)
    )

    flash('Payment recorded.', 'success')

    return redirect(url_for('fees_admin', month=row['month']))
@app.route('/warden/defaulters')
@login_required('warden')
def defaulters():
    rows = query_db('''
        SELECT u.name, u.email, u.room_no, f.month, f.amount
        FROM fees f JOIN users u ON f.user_id = u.id
        WHERE f.paid = 0
        ORDER BY f.month, u.name
    ''')

    total = sum(r['amount'] for r in rows)

    return render_template(
        'defaulters.html',
        rows=rows,
        total=total
    )
@app.route('/my-fees')
@login_required('hosteler')
def my_fees():
    bills = query_db(
        'SELECT * FROM fees WHERE user_id = ? ORDER BY month DESC',
        (session['user_id'],)
    )

    fee = calculate_fee(
        session['user_id'],
        date.today().strftime('%Y-%m')
    )

    return render_template(
        'my_fees.html',
        bills=bills,
        fee=fee
    )
if __name__ == "__main__":
    app.run(debug=True)