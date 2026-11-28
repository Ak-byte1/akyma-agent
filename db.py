import sqlite3
from datetime import datetime

DB = "zero_two.db"
conn = sqlite3.connect(DB, check_same_thread=False)
conn.executescript(open("schema.sql").read())

def get_user(uid: int) -> dict:
    row = conn.execute(
        "SELECT name, relationship, notes FROM users WHERE id=?", (uid,)
    ).fetchone()
    if not row:
        conn.execute(
            "INSERT INTO users (id, first_seen, last_seen) VALUES (?,?,?)",
            (uid, datetime.now(), datetime.now()),
        )
        conn.commit()
        return {"name": None, "relationship": 0, "notes": ""}
    return {"name": row[0], "relationship": row[1], "notes": row[2] or ""}

def save_message(uid: int, role: str, content: str):
    conn.execute(
        "INSERT INTO messages (user_id, role, content, ts) VALUES (?,?,?,?)",
        (uid, role, content, datetime.now()),
    )
    conn.execute(
        "UPDATE users SET relationship = relationship + 1, last_seen=? WHERE id=?",
        (datetime.now(), uid),
    )
    conn.commit()

def get_history(uid: int, limit: int = 20) -> list[dict]:
    rows = conn.execute(
        "SELECT role, content FROM messages WHERE user_id=? ORDER BY id DESC LIMIT ?",
        (uid, limit),
    ).fetchall()[::-1]
    return [{"role": r, "content": c} for r, c in rows]

def reset_user(uid: int):
    conn.execute("DELETE FROM messages WHERE user_id=?", (uid,))
    conn.execute("UPDATE users SET relationship=0 WHERE id=?", (uid,))
    conn.commit()

def set_name(uid: int, name: str):
    conn.execute("UPDATE users SET name=? WHERE id=?", (name, uid))
    conn.commit()

def set_notes(uid: int, notes: str):
    conn.execute("UPDATE users SET notes=? WHERE id=?", (notes, uid))
    conn.commit()

def inactive_users(hours: int = 12) -> list[dict]:
    rows = conn.execute(
        "SELECT id, name FROM users WHERE last_seen < datetime('now', ?) "
        "AND relationship > 5",
        (f"-{hours} hours",),
    ).fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]
