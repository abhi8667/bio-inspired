"""SQLite vault and operating system credential storage."""

from contextlib import closing
from pathlib import Path
import secrets
import sqlite3
import uuid

import keyring

from .engine import Entry
from .format import LIMIT, VERSION


class Vault:
    def __init__(self, path: Path):
        self.path = path.resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY, version INTEGER NOT NULL, name TEXT NOT NULL,
                size INTEGER NOT NULL, salt BLOB NOT NULL, nonce BLOB NOT NULL,
                tag BLOB NOT NULL, sequence BLOB NOT NULL)""")

    def connect(self):
        return sqlite3.connect(self.path)

    def key(self, *, setup: bool = False) -> bytes:
        service = "DNA Recovery Lab"
        account = str(self.path)
        value = keyring.get_password(service, account)
        if value is None and setup and not self.list():
            value = secrets.token_hex(32)
            keyring.set_password(service, account, value)
        if value is None:
            raise LookupError("Unlock the original credential store or initialize an empty vault")
        return bytes.fromhex(value)

    def save(self, entry: Entry) -> str:
        entry_id = uuid.uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                entry_id, VERSION, entry.name, entry.size, entry.salt,
                entry.nonce, entry.tag, entry.sequence,
            ))
        return entry_id

    def list(self):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id, name, size, length(sequence) FROM entries ORDER BY rowid DESC")
            return [dict(zip(("id", "name", "size", "length"), row)) for row in rows]

    def open(self, entry_id: str) -> Entry:
        with closing(self.connect()) as db:
            row = db.execute("""SELECT version, name, size, salt, nonce, tag, length(sequence)
                FROM entries WHERE id = ?""", (entry_id,)).fetchone()
            if row is None:
                raise KeyError(entry_id)
            version, name, size, salt, nonce, tag, length = row
            if version != VERSION or not 0 < size <= LIMIT or length != size * 12:
                raise ValueError("Unsupported or damaged vault entry")
            if (len(salt), len(nonce), len(tag)) != (16, 12, 16):
                raise ValueError("Invalid vault metadata")
            sequence = db.execute("SELECT sequence FROM entries WHERE id = ?", (entry_id,)).fetchone()[0]
        return Entry(name, size, salt, nonce, tag, sequence)
