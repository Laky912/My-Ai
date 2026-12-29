import sqlite3
from datetime import datetime, timezone
from pathlib import Path

class MemoryStore:
    def __init__(self, path):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS facts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact TEXT NOT NULL,
                author TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS messages(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id INTEGER NOT NULL,
                speaker TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel_id, id)")

    def connect(self):
        return sqlite3.connect(self.path)

    def add_fact(self, fact, author):
        fact = fact.strip()
        if fact:
            with self.connect() as db:
                db.execute("INSERT INTO facts(fact,author,created_at) VALUES(?,?,?)",
                    (fact[:1200], author[:100], datetime.now(timezone.utc).isoformat()))

    def get_facts(self, limit=40):
        with self.connect() as db:
            rows = db.execute("SELECT id,fact FROM facts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [f"#{i} {fact}" for i,fact in reversed(rows)]

    def delete_fact(self, number):
        with self.connect() as db:
            cur = db.execute("DELETE FROM facts WHERE id=?", (number,))
            return cur.rowcount > 0

    def add_message(self, channel_id, speaker, content):
        with self.connect() as db:
            db.execute("INSERT INTO messages(channel_id,speaker,content,created_at) VALUES(?,?,?,?)",
                (channel_id, speaker[:100], content[:4000], datetime.now(timezone.utc).isoformat()))
            db.execute("""DELETE FROM messages WHERE channel_id=? AND id NOT IN
                (SELECT id FROM messages WHERE channel_id=? ORDER BY id DESC LIMIT 40)""",
                (channel_id, channel_id))

    def get_messages(self, channel_id, limit=14):
        with self.connect() as db:
            rows = db.execute("SELECT speaker,content FROM messages WHERE channel_id=? ORDER BY id DESC LIMIT ?",
                (channel_id, limit)).fetchall()
        return [{"speaker":s,"content":c} for s,c in reversed(rows)]
