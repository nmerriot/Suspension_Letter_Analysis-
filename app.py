"""
app.py: a web page that analyzes library suspension letters and reports why
patrons are suspended and which libraries suspend the most.

How to run it (from this folder):
    pip install -r requirements.txt
    python app.py
then open http://127.0.0.1:5050 in a web browser.

On the page you can upload suspension letters (PDF or TXT files, or a ZIP of
hundreds of them) or analyze the sample letters in suspension_letters/. Each
letter goes through the keyword analysis in count_reasons.py and keywords.py.
The results are loaded into a pandas DataFrame, summarized into statistics
tables, drawn as Matplotlib charts, and shown as a report. The full results
can be downloaded as a CSV file with one row per letter.

Which library a letter belongs to is read from the letter itself: the first
library name in it (usually the letterhead), from LIBRARY_NAMES in
count_reasons.py. Only if the letter names no known library does the app fall
back to the file name (denver_notice_01.pdf) or the folder it is in. Library
names and reasons are matched without regard to capital letters, and each
reason appears once in the report even where keywords.py lists it under two
severity tiers.

The site has five tabs: Analyze letters, Why it matters, Get the records (how
to request suspension letters under public records laws), Community Findings,
and How it works. Uploaded letters are deleted as soon as they are analyzed;
only their counts (letters per library, reason, severity tier and month) are
added to the running totals on Community Findings (findings.py), along with
results people choose to share. Nothing kept can identify a person. The
administrator can take down shared findings at /admin, with the ADMIN_PASSWORD.
The pages themselves are in pages.py.
"""
import base64
import hmac
import io
import os
import re
import secrets
import tempfile
import time
import uuid
import zipfile
from collections import OrderedDict
from functools import wraps
from pathlib import Path, PurePosixPath

import matplotlib
matplotlib.use("Agg")  # draw charts to image files, not to a window on screen
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pandas as pd
from flask import Flask, Response, abort, redirect, render_template, request, session
from jinja2 import DictLoader
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer
from werkzeug.middleware.proxy_fix import ProxyFix

import colorado_libraries  # the progress goal, and more library names
import findings  # the running totals and shared findings on the Community Findings tab
import count_reasons as cr  # the keyword analysis: reads letters, finds reasons
import pages  # the HTML pages and the text of the information tabs
from keywords import SEVERITY

# ============================== SETTINGS ==============================

SAMPLE_FOLDER = Path(__file__).parent / "suspension_letters"  # the bundled mock letters
# Where the Community Findings totals and shared findings are kept (one small
# database file). On a server, only a disk that survives restarts keeps them.
DATA_DIR = Path(os.environ.get("DATA_DIR") or Path(__file__).parent / "data")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")  # no password set: admin pages are off
LETTER_TYPES = (".pdf", ".txt")       # file types that can hold a letter
MAX_UPLOAD_MB = 200                   # biggest upload accepted, all files together
TOP_WORDS = 25                        # how many frequent words to show
TOP_PHRASES = 15                      # how many frequent two-word phrases to show
KEEP_RUNS = 20                        # how many past reports stay available to download
UPLOADS_PER_HOUR = 30                 # uploads (and request updates) allowed per visitor per hour
BOARD_SIZE = 100                      # how many of the newest uploads the Community Board lists
MIN_POST_LETTERS = 5                  # fewest letters (with a reason found) that can be shared as a finding
LOGIN_TRIES = 5                       # wrong admin passwords allowed per visitor...
LOGIN_WINDOW = 15 * 60                # ...in this many seconds

# Common words that say nothing about why someone was suspended. They are left
# out of the word-frequency counts, along with the library names.
STOPWORDS = set("""
a about above after again against all also am an and any are around as at be because been
before being below between both but by can could did do does doing down during each few for
from further had has have having he her here hers him his how i if in into is it its itself
just me more most my no nor not now of off on once only or other our out over own same she
should so some such than that the their them then there these they this those through to too
under until up very was we were what when where which while who whom why will with would you
your yours yourself after before again told asked approximately p.m a.m pm am
january february march april may june july august september october november december
library libraries staff patron patrons customer customers guest guests branch day days
suspension suspended notice incident today time one two three four five six month months year
years week weeks per also later then several multiple another other
public location locations applies system wide issued received separate notices members part
martin luther king jr
""".split())  # the last two lines: suspension-scope wording and a branch name (MLK Jr. Library)

# Severity tiers from keywords.py, most serious first: ["Severe", "Serious", ...]
TIERS = list(dict.fromkeys(tier for _, tier, _ in SEVERITY))

# Which reason (category) each detailed keyword group belongs to, e.g.
# "violence/touching" -> "Physical Abuse". Used so every chart uses the same
# reason names instead of mixing in the 30 lowercase keyword-group names.
CATEGORY_OF = {group: category for category, _, groups in SEVERITY for group in groups}

# Each reason's most serious tier, which picks its color in the charts
# ("Inappropriate Activities" is listed under both Serious and Minor)
TOP_TIER = {category: min((t for c, t, _ in SEVERITY if c == category), key=TIERS.index)
            for category, _, _ in SEVERITY}

# How library names are shown in the report (anything not listed is Title Cased)
LIBRARY_LABELS = {"jcpl": "Jefferson County (JCPL)", "douglas": "Douglas County",
                  "anythink": "Anythink (Adams County)", "bemis": "Bemis (Littleton)",
                  "arapahoe": "Arapahoe Libraries"}  # only named in the note that its letters were skipped
LIBRARY_LABELS.update({library: label for library, (label, _) in colorado_libraries.LIBRARIES.items()})

# ======================================================================

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
# The admin login is kept in a signed cookie. SECRET_KEY signs it; without one
# set, a random key is made at start-up (admins then log in again after a restart).
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
ON_RENDER = "RENDER" in os.environ  # Render sets this on its servers
app.config.update(SESSION_COOKIE_SAMESITE="Lax",  # other sites can't send forms with the admin cookie
                  SESSION_COOKIE_SECURE=ON_RENDER)  # HTTPS only, online
if ON_RENDER:  # behind Render's proxy: read the visitor's real address from its headers
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
app.jinja_env.loader = DictLoader(pages.TEMPLATES)  # the pages live in pages.py

findings.setup(DATA_DIR)

# Finished reports, kept in memory for the download link and the "Share" form:
# {run id: {"csv": csv text, "summary": public counts, "collection": fingerprint, "sample": bool}}
RUNS = OrderedDict()


# ---------------------------------------------------------------- reading letters

def library_from_name(name):
    """Guess a letter's library from its path inside the upload. This is only the
    fallback, used when the letter's text names no known library.

    "denver_notice_01.pdf"            -> "denver"   (start of the file name)
    "Denver/letter_001.pdf"           -> "denver"   (folder name; capitals don't matter)
    "Aurora - mock/notice.pdf"        -> "aurora"   (first word of the folder name)
    "Ban Letter for Pat.pdf"          -> "unknown"  (no library named)
    """
    path = PurePosixPath(name.lower())  # lowercase, so "Denver" and "denver" are one library
    words = re.split(r"[_\-\s]+", path.stem.strip()) + re.split(r"[_\-\s]+", path.parent.name.strip())
    for word in [path.parent.name.strip()] + words:
        if word in cr.LIBRARY_NAMES:  # only accept a library the app knows
            return word
    return "unknown"


def library_label(library):
    """How a library is shown in the report: "jcpl" -> "Jefferson County (JCPL)", "denver" -> "Denver"."""
    return LIBRARY_LABELS.get(library, library.title())


def save_uploads(files, folder):
    """Save uploaded letters into `folder`, unpacking any ZIP files.
    Returns a list of (path on disk, name inside the upload) for every letter."""
    letters = []
    for upload in files:
        name = upload.filename or ""
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(upload.stream) as archive:
                for member in archive.namelist():
                    inner = PurePosixPath(member)
                    # skip folders, Mac system files, and anything that isn't a letter
                    if (member.endswith("/") or "__MACOSX" in inner.parts
                            or inner.name.startswith("._") or inner.suffix.lower() not in LETTER_TYPES):
                        continue
                    # save under a new name so a path like ../../x.pdf can't escape the folder
                    target = Path(folder) / f"{len(letters)}{inner.suffix.lower()}"
                    target.write_bytes(archive.read(member))
                    letters.append((target, member))
        elif PurePosixPath(name).suffix.lower() in LETTER_TYPES:
            target = Path(folder) / f"{len(letters)}{PurePosixPath(name).suffix.lower()}"
            upload.save(target)
            letters.append((target, name))
    return letters


def analyze_uploads(files, name="", title=""):
    """Run the keyword analysis on uploaded letters, and add the counts of letters
    not counted before to the Community Findings totals. The uploaded files are
    deleted when this ends. Letters from a library in EXCLUDED_LIBRARIES are
    skipped: not analyzed, counted or fingerprinted. Returns (one row per letter,
    each file's fingerprint, how many letters were added to the totals, how many
    files were skipped). `name` and `title` go on the Community Board with the upload."""
    rows, prints, by_file, skipped = [], [], [], 0
    with tempfile.TemporaryDirectory() as folder:  # the uploaded files are deleted when done
        for path, file_name in save_uploads(files, folder):
            # library=None: read the library's name from the letter; the file name is the fallback
            letters = cr.analyze_file(path, None, PurePosixPath(file_name).name,
                                      fallback=library_from_name(file_name))
            if not letters:  # from an excluded library: leave no trace of it
                skipped += 1
                continue
            rows += letters
            prints.append(findings.fingerprint(path))
            by_file.append((prints[-1], letters))

    with findings.LOCK:  # one upload at a time, so the same file is never counted twice
        new = findings.not_counted_yet(prints) - SAMPLE_PRINTS  # the mock letters never count
        new_prints, new_rows = [], []
        for sha, letters in by_file:
            if sha in new and sha not in new_prints:  # the same file twice in one upload counts once
                new_prints.append(sha)
                new_rows += letters
        if new_rows:
            findings.add(new_prints, public_summary(to_dataframe(new_rows)), name, title)
    return rows, prints, len(new_rows), skipped


# ---------------------------------------------------------------- analysis with pandas

def to_dataframe(rows):
    """Turn the analysis rows into a pandas DataFrame with a few extra columns:
    status, category, tier, and the letter's date (read from its file name)."""
    df = pd.DataFrame(rows, columns=cr.RESULT_COLUMNS)

    # What happened to each letter: counted, no keywords matched, or set aside
    df["status"] = "counted"
    df.loc[df["most serious reason"].isna(), "status"] = "no keywords matched"
    df.loc[df["what happened"].isna(), "status"] = "set aside"

    # Library names: ignore capital letters and stray spaces, so "Denver" and
    # "denver " are one library, then show them nicely ("jcpl" -> "Jefferson County (JCPL)")
    df["library"] = df["library"].fillna("unknown").str.strip().str.lower().map(library_label)

    # "Threats (Severe)" -> category "Threats", tier "Severe"
    parts = df["most serious reason"].astype("string").str.extract(r"^(?P<category>.*) \((?P<tier>[^)]*)\)$")
    df = pd.concat([df, parts], axis=1)
    # One spelling per reason, whatever its capitals: the first spelling seen is kept
    spelling = {}
    df["category"] = df["category"].astype("string").str.strip().map(
        lambda c: spelling.setdefault(c.lower(), c) if isinstance(c, str) else None)

    # A date like 2026-05-05 in the file name, if there is one
    df["date"] = pd.to_datetime(df["file"].astype("string").str.extract(r"(\d{4}-\d{2}-\d{2})")[0], errors="coerce")

    # Every reason each letter mentions, by reason name: ["Intoxication", "Threats"]
    groups = [g for g in CATEGORY_OF if g in df.columns]
    found = df[groups].notna()
    df["mentioned"] = [sorted({CATEGORY_OF[g] for g in groups if hit[g]}) for _, hit in found.iterrows()]
    return df


def words_in(descriptions):
    """Split incident descriptions into lowercase words, leaving out common words,
    library names, numbers and censored-word markers. Returns a list per letter."""
    skip = STOPWORDS | set(cr.TEMPLATES) | {"censored"}
    return [[w for w in re.findall(r"[a-z][a-z']+", text.lower()) if w not in skip and len(w) > 2]
            for text in descriptions]


def word_counts(df):
    """Return the most frequent words and two-word phrases in the incident descriptions,
    each as a pandas Series of counts."""
    tokens = words_in(df["what happened"].dropna())
    words = pd.Series([w for letter in tokens for w in letter], dtype="object")
    # two-word phrases: each word paired with the next word in the same letter
    pairs = pd.Series([f"{a} {b}" for letter in tokens for a, b in zip(letter, letter[1:])], dtype="object")
    return words.value_counts().head(TOP_WORDS), pairs.value_counts().head(TOP_PHRASES)


def statistics(df):
    """Summarize the DataFrame into the tables shown in the report."""
    counted = df[df["status"] == "counted"]
    stats = {}

    stats["overview"] = {
        "Letters uploaded": len(df),
        "Libraries": df["library"].nunique(),
        "Letters with a reason found": len(counted),
        "No keywords matched": int((df["status"] == "no keywords matched").sum()),
        "Set aside (unreadable or unexpected layout)": int((df["status"] == "set aside").sum()),
    }

    # Letters per library, most first, with each library's most common reason
    by_library = df.groupby("library").agg(letters=("file", "size"))
    by_library["share of all letters"] = (by_library["letters"] / len(df) * 100).round(1).astype(str) + "%"
    by_library["most common reason"] = counted.groupby("library")["category"].agg(
        lambda s: s.value_counts().index[0])
    by_library["severe"] = counted[counted["tier"] == "Severe"].groupby("library").size()
    stats["by_library"] = (by_library.fillna({"most common reason": "-", "severe": 0})
                           .astype({"severe": int})
                           .sort_values(["letters", "severe"], ascending=False))

    # Most serious reason for each letter, most common first
    # Grouped by reason name alone, so a reason that keywords.py lists under two
    # tiers ("Inappropriate Activities", Serious and Minor) appears once, with both tiers named
    by_reason = counted.groupby("category").agg(
        letters=("file", "size"),
        tier=("tier", lambda s: " / ".join(t for t in TIERS if t in set(s)))).reset_index()
    by_reason["share"] = (by_reason["letters"] / max(len(counted), 1) * 100).round(1).astype(str) + "%"
    stats["by_reason"] = by_reason.sort_values("letters", ascending=False).reset_index(drop=True)

    # Letters per severity tier, in severity order
    stats["by_tier"] = counted["tier"].value_counts().reindex(TIERS, fill_value=0)

    # Every reason mentioned (a letter can mention several), not just the most serious.
    # The 30 keyword groups are rolled up into the same reason names used above, so
    # "threats" and "Threats" never show up as two different things.
    mentioned = {}
    for group, category in CATEGORY_OF.items():
        if group in df.columns:
            hit = df[group].notna()
            mentioned[category] = mentioned.get(category, False) | hit  # any group of this reason
    stats["behaviors"] = (pd.Series({c: int(hit.sum()) for c, hit in mentioned.items()}, dtype=int)
                          .sort_values(ascending=False).loc[lambda s: s > 0]
                          .rename("letters mentioning it"))

    # Library x reason table: how many letters each library has for each reason
    stats["crosstab"] = pd.crosstab(counted["library"], counted["category"], margins=True,
                                    margins_name="Total") if len(counted) else pd.DataFrame()

    stats["words"], stats["phrases"] = word_counts(df)

    # Letters per month, if file names carry dates
    dated = df.dropna(subset=["date"])
    stats["by_month"] = (dated.groupby(dated["date"].dt.to_period("M")).size()
                         if dated["date"].dt.to_period("M").nunique() > 1 else None)

    # Letters a person should read: set aside, or no keywords matched
    stats["review"] = df.loc[df["status"] != "counted", ["library", "file", "status", "what happened"]]
    return stats


def public_summary(df):
    """The numbers about a set of letters that are safe to show anyone, on Community Findings.

    Counts only. Library and reason names come from fixed lists in count_reasons.py
    and keywords.py, never from a letter's own words, and dates are rounded to the
    month. File names, incident descriptions and the words flagged in each letter
    are left out, since they can name or describe a person. `df` needs the columns
    library, status, category, tier, date and mentioned."""
    counted = df[df["status"] == "counted"]
    reasons = counted["category"].value_counts()
    months = pd.to_datetime(df["date"], errors="coerce").dropna().dt.to_period("M")
    mentioned = pd.Series([c for cats in df["mentioned"] for c in cats], dtype="object").value_counts()
    return {
        "letters": int(len(df)),
        "counted": int(len(counted)),
        "libraries": {library: int(n) for library, n in df["library"].value_counts().items()},
        "reasons": {reason: int(n) for reason, n in reasons.items()},
        "tier_of": {reason: TOP_TIER.get(reason, TIERS[-1]) for reason in reasons.index},  # bar colors
        "tiers": {tier: int(n) for tier, n in counted["tier"].value_counts().reindex(TIERS, fill_value=0).items()},
        "mentioned": {reason: int(n) for reason, n in mentioned.items()},
        "months": {str(month): int(n) for month, n in months.value_counts().sort_index().items()},
        # Per library: letters for each reason and each tier, as "Library|Reason": n
        "library_reasons": {f"{lib}|{reason}": int(n)
                            for (lib, reason), n in counted.groupby(["library", "category"]).size().items()},
        "library_tiers": {f"{lib}|{tier}": int(n)
                          for (lib, tier), n in counted.groupby(["library", "tier"]).size().items()},
        "first_month": months.min().strftime("%b %Y") if len(months) else None,
        "last_month": months.max().strftime("%b %Y") if len(months) else None,
    }


# ---------------------------------------------------------------- charts with Matplotlib

# The report's color palette (light, Apple-like: white cards, one green and one blue accent). Charts and page share it.
COLORS = {
    "background": "#f5f5f7",   # page background: Apple-style light gray
    "card": "#ffffff",         # card and chart background
    "line": "#e3e3e8",         # borders and grid lines
    "text": "#1d1d1f",         # main text: near-black
    "muted": "#6e6e73",        # secondary text
    "green": "#18794e",        # main accent: a deep, professional green
    "deep_green": "#0f5c3a",   # darker green for gradients
    "teal": "#0071e3",         # second accent: Apple's system blue
    "amber": "#b25e09",
    "coral": "#d70015",
    "violet": "#6e44c9",
}
# One color per severity tier, most serious first: Severe, Serious, Minor, Below Minor
TIER_COLORS = dict(zip(TIERS, [COLORS["coral"], COLORS["amber"], COLORS["teal"], COLORS["violet"]]))

# Make every Matplotlib chart match the light page
plt.rcParams.update({
    "figure.facecolor": COLORS["card"], "axes.facecolor": COLORS["card"],
    "axes.edgecolor": COLORS["line"], "axes.labelcolor": COLORS["muted"],
    "text.color": COLORS["text"], "xtick.color": COLORS["muted"], "ytick.color": COLORS["text"],
    "grid.color": COLORS["line"], "font.size": 10,
    "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
})


def whole_numbers():
    """Axis ticks at whole numbers only: a count of letters is never 2.5."""
    return MaxNLocator(integer=True)


def chart(draw, height=4.0, width=8.0):
    """Draw one Matplotlib chart with the function `draw(ax)` and return it as
    a PNG image the web page can show directly (a base64 data URL). Charts shown
    half-width on the page use a smaller width, so their text stays readable."""
    fig, ax = plt.subplots(figsize=(width, height))
    draw(ax)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)  # grid lines behind the bars
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=130)
    plt.close(fig)  # free the memory; a server may draw many charts
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def barh(series, color, xlabel):
    """Return a function that draws `series` as horizontal bars, biggest at the top.
    `color` is one color, or a function that picks a color for each bar's label."""
    def draw(ax):
        data = series.sort_values()
        labels = data.index.astype(str)
        colors = [color(label) for label in labels] if callable(color) else color
        ax.barh(labels, data.values, color=colors, height=0.68)
        ax.set_xlabel(xlabel)
        ax.xaxis.set_major_locator(whole_numbers())
        ax.grid(axis="x", linewidth=0.6)
        ax.tick_params(axis="y", length=0)
        for y, value in enumerate(data.values):  # write each count at the end of its bar
            ax.text(value, y, f"  {value}", va="center", fontsize=9, color=COLORS["text"])
    return draw


def tier_columns(tiers):
    """Return a function that draws letters per severity tier as columns, one color each."""
    def draw(ax):
        ax.bar(tiers.index, tiers.values, color=[TIER_COLORS[t] for t in tiers.index], width=0.6)
        ax.set_ylabel("Letters")
        ax.yaxis.set_major_locator(whole_numbers())
        ax.grid(axis="y", linewidth=0.6)
        ax.tick_params(axis="x", colors=COLORS["text"], length=0)
        for x, value in enumerate(tiers.values):
            ax.text(x, value, str(value), ha="center", va="bottom", fontsize=10, color=COLORS["text"])
    return draw


def month_line(months):
    """Return a function that draws letters per month as a line."""
    def draw(ax):
        x = months.index.astype(str)
        ax.fill_between(x, months.values, color=COLORS["green"], alpha=0.15)
        ax.plot(x, months.values, marker="o", color=COLORS["green"], linewidth=2)
        ax.set_ylabel("Letters")
        ax.yaxis.set_major_locator(whole_numbers())
        ax.grid(axis="y", linewidth=0.6)
        ax.tick_params(axis="x", rotation=45)
    return draw


def reason_bars(letters, tier_of):
    """Return a function that draws reasons as bars, each in the color of its most serious tier."""
    return barh(letters, lambda reason: TIER_COLORS.get(tier_of.get(reason), COLORS["green"]),
                "Letters (most serious reason)")


def charts(stats):
    """Make every chart in the report. Returns {name: image}."""
    images = {}
    images["library"] = chart(barh(stats["by_library"]["letters"], COLORS["green"], "Letters"),
                              height=max(3, 0.38 * len(stats["by_library"]) + 1))
    if len(stats["by_reason"]):
        reasons = stats["by_reason"].set_index("category")
        tier_of = {c: t.split(" / ")[0] for c, t in reasons["tier"].items()}  # most serious tier first
        images["reason"] = chart(reason_bars(reasons["letters"], tier_of),
                                 height=max(3, 0.36 * len(reasons) + 1), width=5.5)
        images["tier"] = chart(tier_columns(stats["by_tier"]), height=3, width=5.5)
    if len(stats["behaviors"]):
        images["behaviors"] = chart(barh(stats["behaviors"], COLORS["teal"], "Letters mentioning it"),
                                    height=max(3, 0.34 * len(stats["behaviors"]) + 1))
    if len(stats["words"]):
        images["words"] = chart(barh(stats["words"], COLORS["violet"], "Times used"),
                                height=max(3, 0.27 * len(stats["words"]) + 1), width=5.5)
    if stats["by_month"] is not None:
        images["month"] = chart(month_line(stats["by_month"]), height=3.2)
    return images


def summary_charts(summary):
    """Charts for Community Findings, drawn from a public_summary() and nothing else. Returns {name: image}."""
    images = {}
    if summary["libraries"]:
        libraries = pd.Series(summary["libraries"])
        images["library"] = chart(barh(libraries, COLORS["green"], "Letters"),
                                  height=max(3, 0.38 * len(libraries) + 1), width=5.5)
    if summary["reasons"]:
        reasons = pd.Series(summary["reasons"])
        images["reason"] = chart(reason_bars(reasons, summary["tier_of"]),
                                 height=max(3, 0.36 * len(reasons) + 1), width=5.5)
        images["tier"] = chart(tier_columns(pd.Series(summary["tiers"])), height=3, width=5.5)
    if len(summary["months"]) > 1:
        images["month"] = chart(month_line(pd.Series(summary["months"])), height=3, width=5.5)
    return images


# ---------------------------------------------------------------- showing the code

# The project's Python files, shown on the "How it works" tab, in the order a
# letter passes through them. (file name, what it does)
SOURCE_FILES = [
    ("count_reasons.py", "Reads each letter, finds the incident description, matches keywords "
                         "and picks the most serious reason."),
    ("keywords.py", "The 31 behavior groups, their keywords, the context rules, and the severity tiers."),
    ("app.py", "The web site: uploads, the pandas statistics, the Matplotlib charts, Community Findings "
               "and the admin page."),
    ("findings.py", "The running totals, the Community Board and shared findings: counts only, "
                    "kept in an SQLite database."),
    ("pages.py", "The HTML pages, and the facts and sources on the Why it matters and Get the records tabs."),
    ("colorado_libraries.py", "The goal on the progress bar, and more Colorado library systems the analysis "
                              "recognizes."),
    ("test_app.py", "Automated tests run on the 62 sample letters."),
]
CODE_FORMATTER = HtmlFormatter(style="xcode", linenos="table", cssclass="code")


def code_listings():
    """Return each source file with its code colored for display:
    a list of dicts with name, description, line count and highlighted HTML."""
    folder = Path(__file__).parent
    listings = []
    for name, description in SOURCE_FILES:
        path = folder / name
        if not path.exists():  # e.g. tests not copied to a server
            continue
        code = path.read_text(encoding="utf-8")
        listings.append({"name": name, "description": description, "lines": code.count("\n") + 1,
                         "html": Markup(highlight(code, PythonLexer(), CODE_FORMATTER))})
    return listings


LISTINGS = code_listings()  # built once when the app starts, not on every page view


# ---------------------------------------------------------------- the sample letters

def sample_files():
    """The sample letter files bundled in suspension_letters/ (none from an excluded library)."""
    if not SAMPLE_FOLDER.is_dir():
        return []
    return [f for f in SAMPLE_FOLDER.rglob("*") if f.suffix.lower() in LETTER_TYPES
            and f.relative_to(SAMPLE_FOLDER).parts[0].lower() not in cr.EXCLUDED_LIBRARIES]


def sample_library_count():
    """How many libraries the sample letters come from (one folder each)."""
    return len({f.relative_to(SAMPLE_FOLDER).parts[0].lower() for f in sample_files()})


# Fingerprints of the sample letters: if someone uploads them, they aren't counted,
# so made-up letters never get mixed into the real totals.
SAMPLE_PRINTS = {findings.fingerprint(f) for f in sample_files()}
SAMPLE = {}  # the sample letters' analysis, made the first time it's needed


def sample_frame():
    """The sample letters analyzed into a DataFrame (worked out once, then reused)."""
    if "df" not in SAMPLE:
        SAMPLE["df"] = to_dataframe(cr.analyze_folder(SAMPLE_FOLDER))
    return SAMPLE["df"]


def ensure_example():
    """Show the sample letters as a labeled example finding, so the page is never empty."""
    if sample_files() and not findings.has_example():
        df = sample_frame()
        findings.add_post(f"Example: the {len(df)} sample letters",
                          f"{df['library'].nunique()} Colorado library systems (made-up incidents)",
                          "Project demo", public_summary(df), "example", example=True)


# ---------------------------------------------------------------- pages

def library_comparison(totals):
    """One row per library in the running totals: its letters, its most common reason,
    and the share of its letters for Severe behavior. Biggest libraries first."""
    rows = {}
    for pair, n in totals.get("library_reasons", {}).items():
        library, reason = pair.split("|", 1)
        row = rows.setdefault(library, {"library": library, "letters": totals["libraries"].get(library, 0),
                                        "reasons": {}, "severe": 0, "counted": 0})
        row["reasons"][reason] = n
    for pair, n in totals.get("library_tiers", {}).items():
        library, tier = pair.split("|", 1)
        if library in rows:
            rows[library]["counted"] += n
            rows[library]["severe"] += n if tier == "Severe" else 0
    for row in rows.values():
        row["top_reason"], row["top_count"] = max(row["reasons"].items(), key=lambda item: (item[1], item[0]))
        row["severe_share"] = round(100 * row["severe"] / row["counted"]) if row["counted"] else 0
    return sorted(rows.values(), key=lambda row: (-row["letters"], row["library"]))


# Every library the analysis can recognize, by its shown name, for the request tracker's list
ALL_LIBRARIES = sorted(library_label(library) for library in cr.LIBRARY_NAMES
                       if library not in cr.EXCLUDED_LIBRARIES)

RECENT_ACTIONS = {}  # {visitor's address: times of recent uploads and request updates}


def too_many_actions():
    """True if this visitor has done more than UPLOADS_PER_HOUR uploads or request
    updates in the last hour (so one person can't flood the board). Otherwise counts this one."""
    visitor = request.remote_addr or "unknown"
    recent = [t for t in RECENT_ACTIONS.get(visitor, []) if time.time() - t < 3600]
    if len(recent) >= UPLOADS_PER_HOUR:
        RECENT_ACTIONS[visitor] = recent
        return True
    RECENT_ACTIONS[visitor] = recent + [time.time()]
    return False


def progress():
    """Progress toward the goal of letters from every Colorado public library system:
    how many different libraries have had letters uploaded, out of colorado_libraries.GOAL."""
    reached = sorted(name for name in findings.totals()["libraries"] if name != "Unknown")
    goal = colorado_libraries.GOAL
    return {"reached": len(reached), "goal": goal, "names": reached,
            "percent": min(100, round(100 * len(reached) / goal, 1))}


@app.context_processor
def shared_values():
    """Values every page template can use: colors, the tab bar and the logo."""
    return {"c": COLORS, "tier_colors": TIER_COLORS, "nav": pages.NAV, "logo": pages.LOGO}


def analyze_page(**values):
    """The Analyze tab, with a report if `values` has one."""
    values.setdefault("stats", None)
    values.setdefault("images", {})
    return render_template("analyze.html", active="analyze", max_mb=MAX_UPLOAD_MB,
                           sample_count=len(sample_files()), sample_libraries=sample_library_count(),
                           illustration=pages.ILLUSTRATION,
                           min_post=MIN_POST_LETTERS, progress=progress(),
                           contributor=session.get("contributor", ""), **values)


def skipped_note(skipped):
    """Explain letters left out because they are from an excluded library."""
    if not skipped:
        return None
    names = " and ".join(library_label(library) for library in sorted(cr.EXCLUDED_LIBRARIES))
    files = "1 file was" if skipped == 1 else f"{skipped} files were"
    return (f"{files} skipped: this site leaves out letters from {names}, "
            "so nothing from them is in this report or the totals.")


def report(rows, prints=(), added=0, skipped=0, sample=False):
    """Build the report for a list of analysis rows.

    prints  -- fingerprints of the uploaded files (none for the sample letters)
    added   -- how many of the letters were new to the Community Findings totals
    skipped -- how many files were left out because of EXCLUDED_LIBRARIES"""
    if not rows:
        return analyze_page(error=skipped_note(skipped) or "No PDF or TXT letters were found in the upload.")
    df = to_dataframe(rows)
    stats = statistics(df)

    # Keep what the download link and the Share form need; drop reports past KEEP_RUNS
    run_id = uuid.uuid4().hex[:12]
    RUNS[run_id] = {"csv": df[cr.RESULT_COLUMNS].to_csv(index=False),
                    "summary": public_summary(df),
                    "collection": findings.collection_fingerprint(prints) if prints else None,
                    # uploading the sample letters counts as the sample, too
                    "sample": sample or set(prints) <= SAMPLE_PRINTS}
    while len(RUNS) > KEEP_RUNS:
        RUNS.popitem(last=False)
    counted = None if sample else {"letters": len(df), "new": added}
    return analyze_page(stats=stats, images=charts(stats), run_id=run_id, share=RUNS[run_id],
                        summary=RUNS[run_id]["summary"], counted=counted, skipped=skipped_note(skipped))


@app.route("/")
def home():
    """The start page: upload form, no report yet."""
    return analyze_page()


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyze the letters the user uploaded, and add their counts to Community Findings."""
    files = [f for f in request.files.getlist("letters") if f.filename]
    if not files:
        return analyze_page(error="Choose one or more PDF, TXT or ZIP files first.")
    if too_many_actions():
        return analyze_page(error=f"That's more than {UPLOADS_PER_HOUR} uploads in an hour. Please try again later."), 429
    # The uploader's name and title for the Community Board, cleaned of emails, phone
    # numbers, links and blocked words
    name = findings.clean_name(request.form.get("name"), 40)
    title = findings.clean_name(request.form.get("title"), 90)
    session["contributor"] = name  # remembered, so the name is filled in next time
    try:
        rows, prints, added, skipped = analyze_uploads(files, name, title)
    except zipfile.BadZipFile:
        return analyze_page(error="One of the ZIP files is damaged or isn't really a ZIP file.")
    return report(rows, prints, added, skipped)


@app.route("/sample", methods=["POST"])
def sample():
    """Analyze the bundled sample letters in suspension_letters/ (not counted in the totals)."""
    if not SAMPLE_FOLDER.is_dir():
        return analyze_page(error=f"The sample folder {SAMPLE_FOLDER} is missing.")
    return report(cr.analyze_folder(SAMPLE_FOLDER), sample=True)


@app.route("/download/<run_id>.csv")
def download(run_id):
    """Send a finished report's results as a CSV file."""
    if run_id not in RUNS:
        abort(404)
    return Response(RUNS[run_id]["csv"], mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=suspension_results.csv"})


@app.route("/why")
def why():
    """The Why it matters tab."""
    return render_template("why.html", active="why", incidents=pages.INCIDENTS, sources=pages.BRIEF_SOURCES)


@app.route("/records")
def records():
    """The Get the records tab: public records laws, a request template, and who to send it to."""
    return records_page()


def records_page(message=None, status=200):
    """The Get the records tab, with the request tracker and an optional message."""
    return render_template("records.html", active="records", contacts=pages.COLORADO_CONTACTS,
                           states=pages.STATES, letters=pages.REQUEST_LETTERS, message=message,
                           requests=findings.requests(), all_libraries=ALL_LIBRARIES,
                           statuses=findings.STATUSES, contributor=session.get("contributor", "")), status


@app.route("/records/track", methods=["POST"])
def track_request():
    """Add or update a line on the request tracker: who is requesting which library's letters."""
    library = request.form.get("library", "")
    status = request.form.get("status", "")
    if library not in ALL_LIBRARIES or status not in findings.STATUSES:
        return records_page("Choose a library from the list and a status.", status=400)
    if too_many_actions():
        return records_page(f"That's more than {UPLOADS_PER_HOUR} updates in an hour. Please try again later.", status=429)
    name = findings.clean_name(request.form.get("name"), 40)
    session["contributor"] = name
    findings.set_request(name, library, status)
    return redirect("/records#tracker", code=303)


# ---------------------------------------------------------------- Community Findings

FINDINGS_CHARTS = {}  # the charts of the running totals, kept until the totals change


def totals_summary(totals):
    """Put the running totals in the same shape as a public_summary(), for the charts."""
    months = list(totals["months"])
    return {"letters": totals["letters"], "counted": totals["counted"], "libraries": totals["libraries"],
            "reasons": totals["reasons"], "mentioned": totals["mentioned"], "months": totals["months"],
            "tier_of": {reason: TOP_TIER.get(reason, TIERS[-1]) for reason in totals["reasons"]},
            "tiers": {tier: totals["tiers"].get(tier, 0) for tier in TIERS},
            "first_month": pd.Period(months[0]).strftime("%b %Y") if months else None,
            "last_month": pd.Period(months[-1]).strftime("%b %Y") if months else None}


def combined_view():
    """Totals and charts for every letter uploaded so far. Until the first upload,
    a preview made from the sample letters, clearly labeled."""
    totals = findings.totals()
    preview = totals["letters"] == 0
    key = (preview, totals["letters"], totals["updated"])
    if FINDINGS_CHARTS.get("key") != key:  # redraw only when the totals changed
        summary = public_summary(sample_frame()) if preview else totals_summary(totals)
        FINDINGS_CHARTS.update(key=key, summary=summary, images=summary_charts(summary))
    return {"preview": preview, "summary": FINDINGS_CHARTS["summary"], "images": FINDINGS_CHARTS["images"],
            "uploads": 1 if preview else totals["uploads"], "updated": totals["updated"]}


def findings_page(message=None, status=200):
    """The Community Findings tab, with an optional message at the top."""
    ensure_example()
    return render_template("findings.html", active="findings", posts=findings.posts(),
                           combined=combined_view(), message=message, progress=progress(),
                           board=findings.contributions(BOARD_SIZE),
                           contributors=findings.contributor_count(),
                           comparison=library_comparison(findings.totals()),
                           requests=findings.requests()), status


@app.route("/findings")
def community_findings():
    return findings_page()


@app.route("/board")
def old_board_address():
    """The tab used to be called the Board: send old links to its new address."""
    return redirect("/findings", code=301)


@app.route("/findings/share", methods=["POST"])
def share():
    """Share a report's counts as a finding. The numbers come from the report kept
    on the server, not from the form, so a finding can't contain anything else."""
    run = RUNS.get(request.form.get("run_id", ""))
    if run is None:
        return findings_page("That report has expired. Upload the letters again to share them.", status=404)
    if run["sample"] or run["summary"]["counted"] < MIN_POST_LETTERS:
        return findings_page("Those results can't be shared.", status=400)
    if not findings.clean_text(request.form.get("title"), 90):
        return findings_page("Give your finding a title.", status=400)
    # A shared finding doesn't keep the per-month counts, only the first and last month
    summary = {key: value for key, value in run["summary"].items() if key != "months"}
    number = findings.add_post(request.form.get("title"), request.form.get("place"),
                               request.form.get("author"), summary, run["collection"])
    if number is None:
        return findings_page("These letters were already shared.", status=409)
    return redirect(f"/findings#post-{number}", code=303)


# ---------------------------------------------------------------- the tab icon

# The logo from the top left of every page, as the icon on the browser tab
FAVICON_SVG = pages.LOGO.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
FAVICON_PNG = Path(__file__).parent / "favicon.png"  # the same logo as a picture, for Safari


@app.route("/favicon.svg")
def favicon_svg():
    return Response(FAVICON_SVG, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@app.route("/favicon.png")
@app.route("/favicon.ico")  # browsers ask for this address by default
def favicon_png():
    if not FAVICON_PNG.is_file():
        return redirect("/favicon.svg")
    return Response(FAVICON_PNG.read_bytes(), mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})


# ---------------------------------------------------------------- How it works

@app.route("/how")
def how():
    """The How it works tab: the steps, and every Python file's code."""
    return render_template("how.html", active="how", listings=LISTINGS,
                           code_css=Markup(CODE_FORMATTER.get_style_defs(".code")))


@app.route("/source/<name>")
def source(name):
    """Show one of the project's Python files as plain text (only the files in SOURCE_FILES)."""
    if name not in dict(SOURCE_FILES):
        abort(404)
    path = Path(__file__).parent / name
    return Response(path.read_text(encoding="utf-8"), mimetype="text/plain; charset=utf-8")


# ---------------------------------------------------------------- admin

FAILED_LOGINS = {}  # {visitor's address: times of recent wrong passwords}


def is_admin():
    return bool(ADMIN_PASSWORD) and session.get("admin") is True


def admin_only(view):
    """Send anyone who isn't logged in as the administrator to the login form."""
    @wraps(view)
    def guarded(*args, **kwargs):
        if not is_admin():
            return redirect("/admin")
        return view(*args, **kwargs)
    return guarded


@app.route("/admin")
def admin():
    """The administrator's page: the totals, and shared findings to take down (or the login form)."""
    if not is_admin():
        return render_template("admin_login.html", active=None, enabled=bool(ADMIN_PASSWORD), error=None)
    totals = findings.totals()
    return render_template("admin.html", active=None, totals=totals, posts=findings.posts(),
                           board=findings.contributions(BOARD_SIZE), requests=findings.requests(),
                           unknown=totals["libraries"].get("Unknown", 0),
                           temporary=ON_RENDER and not os.environ.get("DATA_DIR"))


@app.route("/admin/login", methods=["POST"])
def admin_login():
    """Check the admin password. After LOGIN_TRIES wrong ones, wait LOGIN_WINDOW seconds."""
    visitor = request.remote_addr or "unknown"
    recent = [t for t in FAILED_LOGINS.get(visitor, []) if time.time() - t < LOGIN_WINDOW]
    password = request.form.get("password", "")
    if len(recent) >= LOGIN_TRIES:
        error, status = "Too many wrong passwords. Try again in 15 minutes.", 429
    elif ADMIN_PASSWORD and hmac.compare_digest(password.encode(), ADMIN_PASSWORD.encode()):
        FAILED_LOGINS.pop(visitor, None)
        session.clear()
        session["admin"] = True
        return redirect("/admin", code=303)
    else:
        recent.append(time.time())
        error, status = "That password is wrong.", 401
    FAILED_LOGINS[visitor] = recent
    return render_template("admin_login.html", active=None, enabled=bool(ADMIN_PASSWORD), error=error), status


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect("/", code=303)


@app.route("/admin/post/<int:number>/delete", methods=["POST"])
@admin_only
def admin_delete_post(number):
    findings.delete_post(number)
    return redirect("/admin", code=303)


@app.route("/admin/board/<int:number>/delete", methods=["POST"])
@admin_only
def admin_delete_contribution(number):
    """Take an upload off the Community Board (its letters stay in the totals)."""
    findings.delete_contribution(number)
    return redirect("/admin", code=303)


@app.route("/admin/request/<int:number>/delete", methods=["POST"])
@admin_only
def admin_delete_request(number):
    """Take a line off the request tracker."""
    findings.delete_request(number)
    return redirect("/admin", code=303)


@app.route("/admin/start-over", methods=["POST"])
@admin_only
def admin_start_over():
    """Clear the running totals, for example after test uploads. Shared findings stay."""
    findings.start_over()
    return redirect("/admin", code=303)


@app.errorhandler(413)
def too_big(_error):
    """Shown when an upload is bigger than MAX_UPLOAD_MB."""
    return analyze_page(error=f"That upload is over {MAX_UPLOAD_MB} MB. Try fewer files at a time."), 413


if __name__ == "__main__":
    # On your own computer: http://127.0.0.1:5050 (not 5000, which macOS uses for AirPlay).
    # A hosting service sets PORT itself; online, the app is started with gunicorn instead
    # (see render.yaml), which serves many visitors at once.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
