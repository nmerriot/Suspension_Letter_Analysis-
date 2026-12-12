"""
findings.py: the data behind the Community Findings tab.

Uploaded letters are analyzed and then deleted: none of them is kept. What is
kept is counts: how many letters came from each library, for each reason, at
each severity tier and in each month. Every upload adds its counts to these
running totals, and the Community Findings charts are drawn from them. People
can also share the counts from their own upload as a "finding" card, with a
title they write.

The Community Board lists every upload that added letters: the name the person
gave (or "Anonymous"), an optional title, when, how many letters and which
libraries. The board shows who contributed what; the letters themselves stay private.

Nothing kept here can be traced to a person: no letters, names, file names,
letter text or exact dates. The one other thing kept is a fingerprint of each
counted file (its SHA-256 hash), a fixed-length code that can't be turned back
into the file. It is used only so the same letter isn't counted twice.

Everything is in one SQLite database file, findings.sqlite3, in DATA_DIR.
"""
import hashlib
import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

FOLDER = None  # the data folder, set by setup()
LOCK = threading.Lock()  # one upload's counts are added at a time, so no file is counted twice

SCHEMA = """
CREATE TABLE IF NOT EXISTS counted_files (
    sha256 TEXT PRIMARY KEY          -- fingerprint of a file already counted
);
CREATE TABLE IF NOT EXISTS totals (
    measure TEXT NOT NULL,           -- letters, counted, libraries, reasons, tiers, mentioned or months
    name    TEXT NOT NULL,           -- e.g. "Denver", "Threats", "2025-10" ("" for letters and counted)
    count   INTEGER NOT NULL,
    PRIMARY KEY (measure, name)
);
CREATE TABLE IF NOT EXISTS uploads (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    added_at TEXT NOT NULL,
    letters  INTEGER NOT NULL        -- how many new letters the upload added to the totals
);
CREATE TABLE IF NOT EXISTS contributions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    name       TEXT NOT NULL,        -- the name the uploader typed, or "Anonymous"
    title      TEXT,                 -- an optional title for the upload
    letters    INTEGER NOT NULL,     -- how many new letters it added to the totals
    libraries  TEXT NOT NULL         -- JSON: {library: letters} for this upload
);
CREATE TABLE IF NOT EXISTS posts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL,
    fingerprint TEXT UNIQUE,         -- the set of files shared, so a collection is shared once
    title       TEXT NOT NULL,
    place       TEXT,
    author      TEXT,
    summary     TEXT NOT NULL,       -- JSON: the counts shown on the card
    example     INTEGER NOT NULL DEFAULT 0
);
"""

# The measures in the totals that are lists of names with counts
NAMED_MEASURES = ("libraries", "reasons", "tiers", "mentioned", "months")


def setup(folder):
    """Use `folder` for the data, creating it and the database if needed."""
    global FOLDER
    FOLDER = Path(folder)
    FOLDER.mkdir(parents=True, exist_ok=True)
    with database() as db:
        db.executescript(SCHEMA)
        # WAL mode lets many visitors read the totals while an upload is being saved
        db.execute("PRAGMA journal_mode=WAL")


@contextmanager
def database():
    """Open the database for one task; changes are saved when the task ends without an error."""
    db = sqlite3.connect(FOLDER / "findings.sqlite3", timeout=15)
    db.row_factory = sqlite3.Row  # rows can be read by column name
    try:
        with db:
            yield db
    finally:
        db.close()


def now():
    """The current time, as text like 2026-12-08T17:04:00+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(path):
    """The SHA-256 fingerprint of a file's bytes. Two copies of the same file have the same one."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def collection_fingerprint(prints):
    """One fingerprint for a set of files, whatever order they were uploaded in."""
    return hashlib.sha256("\n".join(sorted(prints)).encode()).hexdigest()


# ---------------------------------------------------------------- the running totals

def not_counted_yet(prints):
    """Which of these file fingerprints haven't been counted in the totals yet."""
    prints = list(set(prints))
    counted = set()
    with database() as db:
        for start in range(0, len(prints), 500):  # ask in batches: SQLite limits values per query
            batch = prints[start:start + 500]
            counted |= {row[0] for row in db.execute(
                f"SELECT sha256 FROM counted_files WHERE sha256 IN ({','.join('?' * len(batch))})", batch)}
    return set(prints) - counted


def add(prints, summary, name="", title=""):
    """Add an upload's counts to the running totals, remember its files as counted,
    and put the upload on the Community Board.

    prints  -- fingerprints of the files whose letters are in `summary`
    summary -- the counts, as made by public_summary() in app.py
    name    -- the uploader's name for the board ("" means Anonymous)
    title   -- an optional title for the upload"""
    with database() as db:
        db.executemany("INSERT OR IGNORE INTO counted_files VALUES (?)", [(p,) for p in prints])
        rows = [("letters", "", summary["letters"]), ("counted", "", summary["counted"])]
        rows += [(measure, name, n) for measure in NAMED_MEASURES for name, n in summary[measure].items() if n]
        db.executemany("INSERT INTO totals VALUES (?, ?, ?) "
                       "ON CONFLICT (measure, name) DO UPDATE SET count = count + excluded.count", rows)
        db.execute("INSERT INTO uploads (added_at, letters) VALUES (?, ?)", (now(), summary["letters"]))
        db.execute("INSERT INTO contributions (created_at, name, title, letters, libraries) VALUES (?, ?, ?, ?, ?)",
                   (now(), clean_text(name, 40) or "Anonymous", clean_text(title, 90),
                    summary["letters"], json.dumps(summary["libraries"])))


def totals():
    """The running totals: {"letters": n, "counted": n, "libraries": {name: n}, ...,
    "uploads": n, "updated": time of the last upload}. Biggest counts first; months in order."""
    with database() as db:
        rows = db.execute("SELECT measure, name, count FROM totals ORDER BY count DESC, name").fetchall()
        uploads, updated = db.execute("SELECT COUNT(*), MAX(added_at) FROM uploads").fetchone()
    result = {"letters": 0, "counted": 0, "uploads": uploads, "updated": updated}
    result.update({measure: {} for measure in NAMED_MEASURES})
    for measure, name, count in rows:
        if measure in NAMED_MEASURES:
            result[measure][name] = count
        else:
            result[measure] = count
    result["months"] = dict(sorted(result["months"].items()))
    return result


def start_over():
    """Clear the running totals and the Community Board (for example, after test
    uploads). Shared findings are kept."""
    with database() as db:
        db.execute("DELETE FROM contributions")
        db.execute("DELETE FROM totals")
        db.execute("DELETE FROM counted_files")
        db.execute("DELETE FROM uploads")


# ---------------------------------------------------------------- the Community Board

def contributions(limit=100):
    """The newest `limit` uploads on the Community Board, newest first, as dicts with
    id, created_at, name, title, letters and libraries ({library: letters})."""
    with database() as db:
        rows = db.execute("SELECT * FROM contributions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row, libraries=json.loads(row["libraries"])) for row in rows]


def contributor_count():
    """How many different names have added letters (everyone posting as Anonymous counts once)."""
    with database() as db:
        return db.execute("SELECT COUNT(DISTINCT lower(name)) FROM contributions").fetchone()[0]


def delete_contribution(number):
    """Take an upload off the Community Board. Its letters stay in the totals."""
    with database() as db:
        db.execute("DELETE FROM contributions WHERE id = ?", (number,))


# ---------------------------------------------------------------- shared findings (posts)

EMAIL = re.compile(r"\S+@\S+")
LINK = re.compile(r"(https?://|www\.)\S*", re.I)
LONG_NUMBER = re.compile(r"\d{5,}")  # library card numbers, case numbers, zip codes
PHONE = re.compile(r"(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")  # 303-555-0100, (303) 555 0100


def clean_text(text, limit):
    """Clean text a visitor types for a post: take out email addresses, links,
    long numbers and phone numbers, squeeze the spaces, and cut it to `limit` letters."""
    text = str(text or "")
    for pattern in (EMAIL, LINK, LONG_NUMBER, PHONE):
        text = pattern.sub("", text)
    return " ".join(text.split())[:limit].strip()


def add_post(title, place, author, summary, collection, example=False):
    """Share a summary as a finding. Returns the new post's number, or None if
    this collection of letters was already shared."""
    with database() as db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO posts (created_at, fingerprint, title, place, author, summary, example) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now(), collection, clean_text(title, 90) or "Untitled collection", clean_text(place, 90),
             clean_text(author, 40), json.dumps(summary), int(example)))
        return cursor.lastrowid if cursor.rowcount else None


def posts():
    """Every shared finding, newest first, with real ones before the example."""
    with database() as db:
        rows = db.execute("SELECT * FROM posts ORDER BY example, created_at DESC, id DESC").fetchall()
    return [dict(row, summary=json.loads(row["summary"])) for row in rows]


def has_example():
    """Whether the example finding (from the sample letters) is there yet."""
    with database() as db:
        return db.execute("SELECT 1 FROM posts WHERE example = 1").fetchone() is not None


def delete_post(number):
    """Take a shared finding down."""
    with database() as db:
        db.execute("DELETE FROM posts WHERE id = ?", (number,))
