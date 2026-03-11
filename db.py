import sqlite3
from datetime import date, timedelta

conn = sqlite3.connect("sales_updates.db", check_same_thread=False)

def init_db():
    conn.execute("""
    CREATE TABLE IF NOT EXISTS updates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        salesperson TEXT,
        date TEXT,
        update_text TEXT
    )
    """)
    conn.commit()

def save_update(name, date, text):
    conn.execute(
        "INSERT INTO updates (salesperson, date, update_text) VALUES (?, ?, ?)",
        (name, date, text)
    )
    conn.commit()

def get_last_update(name):
    cur = conn.execute(
        "SELECT update_text FROM updates WHERE salesperson=? ORDER BY id DESC LIMIT 1",
        (name,)
    )
    row = cur.fetchone()
    return row[0] if row else None

def list_salespeople():
    cur = conn.execute(
        "SELECT DISTINCT salesperson FROM updates WHERE salesperson <> '' ORDER BY salesperson"
    )
    return [row[0] for row in cur.fetchall()]

def get_updates_for_salesperson_in_last_days(name, days_back):
    start_date = date.today() - timedelta(days=int(days_back))
    cur = conn.execute(
        """
        SELECT date, update_text
        FROM updates
        WHERE salesperson = ? AND date >= ?
        ORDER BY date DESC, id DESC
        """,
        (name, str(start_date))
    )
    return cur.fetchall()

def get_all_previous_updates(name, limit=10):
    cur = conn.execute(
        """
        SELECT date, update_text
        FROM updates
        WHERE salesperson = ?
        ORDER BY date DESC, id DESC
        LIMIT ?
        """,
        (name, limit)
    )
    return cur.fetchall()
