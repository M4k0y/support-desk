"""SQLite storage. Status only moves forward: pending -> approved -> sent, or rejected."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
  id INTEGER PRIMARY KEY, created_at TEXT, message TEXT, topic TEXT, status TEXT,
  reply TEXT, draft TEXT, citations TEXT, confidence REAL, refused INTEGER, flagged INTEGER,
  resume_url TEXT);
CREATE TABLE IF NOT EXISTS outbox (request_id INTEGER UNIQUE, sent_at TEXT, reply TEXT);
CREATE TABLE IF NOT EXISTS log (at TEXT, request_id INTEGER, event TEXT, detail TEXT);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def log(self, db, request_id, event, detail=""):
        db.execute("INSERT INTO log VALUES (?,?,?,?)", (now(), request_id, event, detail))

    def add(self, message, topic, result, flagged):
        with self.connect() as db:
            cur = db.execute(
                "INSERT INTO requests (created_at,message,topic,status,reply,draft,citations,"
                "confidence,refused,flagged) VALUES (?,?,?,'pending',?,?,?,?,?,?)",
                (now(), message, topic, result["reply"], result["reply"],
                 json.dumps(result["citations"]), result["confidence"], result["refused"], flagged))
            # The log holds ids and labels only, never the customer's words.
            self.log(db, cur.lastrowid, "created",
                     f"topic={topic} refused={int(result['refused'])} flagged={int(flagged)} "
                     f"chars={len(message)}")
            return cur.lastrowid

    def get(self, request_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
        return _public(row) if row else None

    def list(self, limit=100):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM requests ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [_public(r) for r in rows]

    def entries(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM log")]

    def move(self, request_id, old, new, event, reply=None):
        """Atomic status change. Returns False when the request is not in the `old` status."""
        with self.connect() as db:
            cur = db.execute("UPDATE requests SET status=?, reply=COALESCE(?, reply) "
                             "WHERE id=? AND status=?", (new, reply, request_id, old))
            if not cur.rowcount:
                return False
            if new == "sent":
                db.execute("INSERT INTO outbox SELECT id, ?, reply FROM requests WHERE id=?",
                           (now(), request_id))
            self.log(db, request_id, event, "edited=1" if reply is not None else "")
            return True

    def set_resume_url(self, request_id, url):
        with self.connect() as db:
            db.execute("UPDATE requests SET resume_url=? WHERE id=?", (url, request_id))

    def resume_url(self, request_id):
        with self.connect() as db:
            row = db.execute("SELECT resume_url FROM requests WHERE id=?", (request_id,)).fetchone()
        return row["resume_url"] if row else None


def _public(row):
    item = dict(row)
    item.pop("resume_url")
    item["citations"] = json.loads(item["citations"])
    item["refused"], item["flagged"] = bool(item["refused"]), bool(item["flagged"])
    return item
