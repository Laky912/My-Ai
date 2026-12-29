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
            db.execute("""CREATE TABLE IF NOT EXISTS channel_settings(
                channel_id INTEGER PRIMARY KEY,
                mode TEXT NOT NULL CHECK(mode IN ('always','mention','off'))
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS private_facts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                fact TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel_id, id)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_private_facts_user ON private_facts(user_id, id)")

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

    def add_private_fact(self, user_id, fact):
        fact = fact.strip()
        if fact:
            with self.connect() as db:
                db.execute("INSERT INTO private_facts(user_id,fact,created_at) VALUES(?,?,?)",
                    (user_id, fact[:1200], datetime.now(timezone.utc).isoformat()))

    def get_private_facts(self, user_id, limit=30):
        with self.connect() as db:
            rows = db.execute("SELECT id,fact FROM private_facts WHERE user_id=? ORDER BY id DESC LIMIT ?",
                              (user_id, limit)).fetchall()
        return [f"#{i} {fact}" for i, fact in reversed(rows)]

    def delete_private_fact(self, user_id, number):
        with self.connect() as db:
            cur = db.execute("DELETE FROM private_facts WHERE user_id=? AND id=?", (user_id, number))
            return cur.rowcount > 0

    def set_channel_mode(self, channel_id, mode):
        if mode not in ("always", "mention", "off"):
            raise ValueError("Modo de canal no válido")
        with self.connect() as db:
            db.execute("INSERT INTO channel_settings(channel_id,mode) VALUES(?,?) "
                       "ON CONFLICT(channel_id) DO UPDATE SET mode=excluded.mode",
                       (channel_id, mode))

    def get_channel_mode(self, channel_id):
        with self.connect() as db:
            row = db.execute("SELECT mode FROM channel_settings WHERE channel_id=?", (channel_id,)).fetchone()
        return row[0] if row else "mention"

    def get_channel_modes(self):
        with self.connect() as db:
            return db.execute("SELECT channel_id,mode FROM channel_settings ORDER BY channel_id").fetchall()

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
