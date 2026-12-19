"""Atomic, parameterized SQLite persistence for local plan profiles."""
import json
import os
import sqlite3
from pathlib import Path


def connect():
    path = Path(os.getenv("WEALTH_DB", "data/wealth.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.execute("CREATE TABLE IF NOT EXISTS plans (name TEXT PRIMARY KEY, payload TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    return connection


def save(name, plan):
    if not name.strip():
        raise ValueError("Enter a profile name.")
    with connect() as db:
        db.execute("INSERT INTO plans(name,payload) VALUES (?,?) ON CONFLICT(name) DO UPDATE SET payload=excluded.payload, updated=CURRENT_TIMESTAMP",
                   (name.strip(), json.dumps(plan, allow_nan=False)))


def load(name):
    with connect() as db:
        row = db.execute("SELECT payload FROM plans WHERE name=?", (name,)).fetchone()
    return json.loads(row[0]) if row else None


def names():
    with connect() as db:
        return [row[0] for row in db.execute("SELECT name FROM plans ORDER BY name")]
