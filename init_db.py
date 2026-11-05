import sqlite3
import os
from datetime import date, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "hostel.db")
SCHEMA = os.path.join(BASE_DIR, "schema.sql")

print("Database location:", DATABASE)

conn = sqlite3.connect(DATABASE)

with open(SCHEMA, "r") as f:
    conn.executescript(f.read())

with open("schema.sql") as f:
    conn.executescript(f.read())
users = [
    ("Warden Rao", "warden@hostel.com", "warden123", "warden", None),
    ("Anita", "anita@hostel.com", "pass123", "hosteler", "101"),
    ("Divya", "divya@hostel.com", "pass123", "hosteler", "102"),
    ("Meera", "meera@hostel.com", "pass123", "hosteler", "103"),
    ("Sneha", "sneha@hostel.com", "pass123", "hosteler", "104"),
]

for name, email, password, role, room in users:
    conn.execute(
        """INSERT INTO users
           (name, email, password_hash, role, room_no)
           VALUES (?, ?, ?, ?, ?)""",
        (name, email, generate_password_hash(password), role, room),
    )

conn.execute(
    "INSERT INTO settings (id, per_meal_rate, fixed_charge) VALUES (?, ?, ?)",
    (1, 40, 500),
)

meals = [
    ("breakfast", "Idli, sambar, chutney"),
    ("lunch", "Rice, sambar, thoran, pickle"),
    ("snacks", "Tea and banana fry"),
    ("dinner", "Chapati and vegetable curry"),
]

areas = ["Corridors", "Bathrooms", "Rooms", "Common hall"]
today = date.today()

for i in range(7):
    d = (today + timedelta(days=i)).isoformat()

    for meal, items in meals:
        conn.execute(
            "INSERT INTO menu (menu_date, meal, items) VALUES (?, ?, ?)",
            (d, meal, items),
        )

    conn.execute(
        "INSERT INTO cleaning (clean_date, area) VALUES (?, ?)",
        (d, areas[i % 4]),
    )

conn.commit()
conn.close()

print("Database created")
