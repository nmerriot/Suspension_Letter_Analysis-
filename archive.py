"""
archive.py: the site's private archive of uploaded letters, and the public board.

Every letter uploaded on the web page is saved here, so the project builds one
large collection over time. The data is split into two parts:

  private (administrator only)  the letter files, their original file names, and
                                each letter's incident description
  public (anyone)               counts only: letters per library, per reason, per
                                severity tier and per month

Nothing in the public part can be traced to a person: no names, no file names,
no letter text, no exact dates. A board post holds only those counts, plus a
title the poster writes, which is cleaned of email addresses, phone numbers,
links and long numbers before it is saved.

All of it lives in one folder (DATA_DIR in app.py): an SQLite database,
archive.sqlite3, and the letter files in letters/. On a server that folder must
be on a disk that is kept between restarts, or the archive starts empty again.
"""
import hashlib
import json
import re
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

FOLDER = None  # the data folder, set by setup()

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    sha256        TEXT PRIMARY KEY,  -- fingerprint of the file's bytes: a file is stored once
    stored_as     TEXT NOT NULL,     -- its name inside letters/
    original_name TEXT,              -- its name when uploaded; may name a patron (admin only)
    batch         TEXT NOT NULL,     -- which upload it came in
    uploaded_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS letters (
    sha256        TEXT NOT NULL,     -- the file the letter is in
    letter        INTEGER NOT NULL,  -- 1, 2, ... (one PDF can hold several letters)
    library       TEXT,
    status        TEXT,              -- counted / no keywords matched / set aside
    category      TEXT,              -- most serious reason, e.g. "Threats"
    tier          TEXT,              -- its severity tier, e.g. "Severe"
    letter_date   TEXT,              -- YYYY-MM-DD, if the file name carries a date
    mentioned     TEXT,              -- JSON list of every reason the letter mentions
    what_happened TEXT,              -- the incident description (admin only)
    PRIMARY KEY (sha256, letter)
);
CREATE TABLE IF NOT EXISTS posts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL,
    fingerprint TEXT UNIQUE,         -- the set of files posted, so a collection is posted once
    title       TEXT NOT NULL,
    place       TEXT,
    author      TEXT,
    summary     TEXT NOT NULL,       -- JSON: the public counts
    example     INTEGER NOT NULL DEFAULT 0
);
"""


def setup(folder):
    """Use `folder` for the archive, creating it and the database if needed."""
    global FOLDER
    FOLDER = Path(folder)
    (FOLDER / "letters").mkdir(parents=True, exist_ok=True)
    with database() as db:
        db.executescript(SCHEMA)


@contextmanager
def database():
    """Open the database for one task; changes are saved when the task ends without an error."""
    db = sqlite3.connect(FOLDER / "archive.sqlite3", timeout=15)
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


# ---------------------------------------------------------------- the private archive

def save_file(path, original_name, batch, letters):
    """Store one uploaded file and the analysis of each letter in it.

    letters -- a list of dicts with letter, library, status, category, tier,
               date, mentioned (list) and what_happened
    Returns True if the file is new, False if the archive already had it."""
    sha = fingerprint(path)
    stored_as = sha + PurePosixPath(str(path)).suffix.lower()
    with database() as db:
        added = db.execute("INSERT OR IGNORE INTO files VALUES (?, ?, ?, ?, ?)",
                           (sha, stored_as, original_name, batch, now())).rowcount
        if not added:
            return False
        db.executemany("INSERT OR REPLACE INTO letters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            (sha, x["letter"], x["library"], x["status"], x["category"], x["tier"], x["date"],
             json.dumps(x["mentioned"]), x["what_happened"]) for x in letters])
    shutil.copyfile(path, FOLDER / "letters" / stored_as)
    return True


def public_letters():
    """Every archived letter, with only the columns that are safe to count in public:
    library, status, reason, tier, date and the reasons mentioned."""
    with database() as db:
        rows = db.execute("SELECT library, status, category, tier, letter_date, mentioned FROM letters").fetchall()
    return [dict(row, mentioned=json.loads(row["mentioned"] or "[]")) for row in rows]


def totals():
    """How much is in the archive: files, letters and uploads."""
    with database() as db:
        files, uploads = db.execute("SELECT COUNT(*), COUNT(DISTINCT batch) FROM files").fetchone()
        letters = db.execute("SELECT COUNT(*) FROM letters").fetchone()[0]
        last = db.execute("SELECT MAX(uploaded_at) FROM files").fetchone()[0]
    return {"files": files, "letters": letters, "uploads": uploads, "last": last}


def admin_letters():
    """Every archived letter with everything known about it, newest upload first (admin only)."""
    with database() as db:
        rows = db.execute("""
            SELECT f.sha256, f.original_name, f.batch, f.uploaded_at, l.letter, l.library, l.status,
                   l.category, l.tier, l.letter_date, l.mentioned, l.what_happened
            FROM files f JOIN letters l ON l.sha256 = f.sha256
            ORDER BY f.uploaded_at DESC, f.original_name, l.letter""").fetchall()
    return [dict(row) for row in rows]


def letter_file(sha):
    """The stored file with this fingerprint and its original name, or (None, None)."""
    with database() as db:
        row = db.execute("SELECT stored_as, original_name FROM files WHERE sha256 = ?", (sha,)).fetchone()
    if row is None:
        return None, None
    return FOLDER / "letters" / row["stored_as"], row["original_name"]


def delete_file(sha):
    """Remove a file and its letters from the archive (for example, one uploaded by mistake)."""
    path, _ = letter_file(sha)
    with database() as db:
        db.execute("DELETE FROM letters WHERE sha256 = ?", (sha,))
        db.execute("DELETE FROM files WHERE sha256 = ?", (sha,))
    if path is not None and path.exists():
        path.unlink()


# ---------------------------------------------------------------- the public board

EMAIL = re.compile(r"\S+@\S+")
LINK = re.compile(r"(https?://|www\.)\S*", re.I)
PHONE = re.compile(r"(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")  # 303-555-0100, (303) 555 0100
LONG_NUMBER = re.compile(r"\d{5,}")  # library card numbers, case numbers, addresses' zip codes


def clean_text(text, limit):
    """Clean text a visitor types for the board: take out email addresses, links,
    phone numbers and long numbers, squeeze the spaces, and cut it to `limit` letters."""
    text = str(text or "")
    for pattern in (EMAIL, LINK, LONG_NUMBER, PHONE):
        text = pattern.sub("", text)
    return " ".join(text.split())[:limit].strip()


def add_post(title, place, author, summary, collection, example=False):
    """Publish a summary on the board. Returns the new post's number, or None if
    this collection of letters was already posted."""
    with database() as db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO posts (created_at, fingerprint, title, place, author, summary, example) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now(), collection, clean_text(title, 90) or "Untitled collection", clean_text(place, 90),
             clean_text(author, 40), json.dumps(summary), int(example)))
        return cursor.lastrowid if cursor.rowcount else None


def posts():
    """Every board post, newest first, with real posts before the example."""
    with database() as db:
        rows = db.execute("SELECT * FROM posts ORDER BY example, created_at DESC, id DESC").fetchall()
    return [dict(row, summary=json.loads(row["summary"])) for row in rows]


def has_example():
    """Whether the board already has its example post."""
    with database() as db:
        return db.execute("SELECT 1 FROM posts WHERE example = 1").fetchone() is not None


def delete_post(number):
    """Take a post off the board."""
    with database() as db:
        db.execute("DELETE FROM posts WHERE id = ?", (number,))
