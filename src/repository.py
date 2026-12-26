"""کار با پایگاه داده SQLite."""
import sqlite3
from contextlib import contextmanager
from datetime import date

from models import Workshop

SCHEMA = """
CREATE TABLE IF NOT EXISTS workshops(
  id INTEGER PRIMARY KEY, title TEXT, instructor TEXT, held_on TEXT, capacity INTEGER);
CREATE TABLE IF NOT EXISTS students(
  student_no TEXT PRIMARY KEY, full_name TEXT, major TEXT, phone TEXT, email TEXT);
CREATE TABLE IF NOT EXISTS registrations(
  id INTEGER PRIMARY KEY, workshop_id INTEGER REFERENCES workshops(id),
  student_no TEXT REFERENCES students(student_no), registered_at TEXT, status TEXT);
"""


class Repository:
    def __init__(self, path="workshops.db"):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript(SCHEMA)

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except Exception:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def add_workshop(self, title, instructor, held_on, capacity):
        cur = self.db.execute(
            "INSERT INTO workshops(title, instructor, held_on, capacity) VALUES(?,?,?,?)",
            (title, instructor, held_on.isoformat(), capacity))
        return cur.lastrowid

    def workshops(self):
        rows = self.db.execute("SELECT * FROM workshops ORDER BY held_on")
        return [Workshop(i, t, n, date.fromisoformat(d), c) for i, t, n, d, c in rows]

    def get_workshop(self, workshop_id):
        return next((w for w in self.workshops() if w.id == workshop_id), None)

    def find_active(self, workshop_id, student_no):
        row = self.db.execute(
            "SELECT id FROM registrations WHERE workshop_id=? AND student_no=? AND status='ACTIVE'",
            (workshop_id, student_no)).fetchone()
        return row[0] if row else None

    def count_active(self, workshop_id):
        return self.db.execute(
            "SELECT COUNT(*) FROM registrations WHERE workshop_id=? AND status='ACTIVE'",
            (workshop_id,)).fetchone()[0]

    def save(self, workshop_id, s, registered_at):
        self.db.execute("INSERT OR REPLACE INTO students VALUES(?,?,?,?,?)",
                        (s.student_no, s.full_name, s.major, s.phone, s.email))
        self.db.execute(
            "INSERT INTO registrations(workshop_id, student_no, registered_at, status) "
            "VALUES(?,?,?,'ACTIVE')", (workshop_id, s.student_no, registered_at))

    def set_cancelled(self, registration_id):
        self.db.execute("UPDATE registrations SET status='CANCELLED' WHERE id=?",
                        (registration_id,))

    def list_students(self, workshop_id, status):
        return self.db.execute(
            "SELECT s.student_no, s.full_name, s.major FROM registrations r "
            "JOIN students s USING(student_no) WHERE r.workshop_id=? AND r.status=? "
            "ORDER BY r.id", (workshop_id, status)).fetchall()
