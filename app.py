import sqlite3
import os
from flask import Flask

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "hostel.db")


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


@app.route("/")
def home():
    return "Hostel Management System is running"


@app.route("/test-db")
def test_db():
    users = query_db("SELECT name, role FROM users")
    return "<br>".join(f"{u['name']} - {u['role']}" for u in users)


if __name__ == "__main__":
    app.run(debug=True)