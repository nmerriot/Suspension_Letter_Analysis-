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
to request suspension letters under public records laws), the Board, and How it
works. Every uploaded letter is also saved to a private archive (archive.py)
that only the administrator can open, at /admin, with the ADMIN_PASSWORD. The
Board shows charts of everything in the archive and results people choose to
post, as counts only: nothing that could identify a person. The pages
themselves are in pages.py.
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
from flask import Flask, Response, abort, redirect, render_template, request, send_file, session
from jinja2 import DictLoader
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer
from werkzeug.middleware.proxy_fix import ProxyFix

import archive  # the private archive of uploaded letters, and the board posts
import count_reasons as cr  # the keyword analysis: reads letters, finds reasons
import pages  # the HTML pages and the text of the information tabs
from keywords import SEVERITY

# ============================== SETTINGS ==============================

SAMPLE_FOLDER = Path(__file__).parent / "suspension_letters"  # the bundled mock letters
# Where the archive is kept. On a server this must be a disk that survives restarts.
DATA_DIR = Path(os.environ.get("DATA_DIR") or Path(__file__).parent / "data")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")  # no password set: admin pages are off
LETTER_TYPES = (".pdf", ".txt")       # file types that can hold a letter
MAX_UPLOAD_MB = 200                   # biggest upload accepted, all files together
TOP_WORDS = 25                        # how many frequent words to show
TOP_PHRASES = 15                      # how many frequent two-word phrases to show
KEEP_RUNS = 20                        # how many past reports stay available to download
MIN_POST_LETTERS = 5                  # fewest letters (with a reason found) that can be posted to the board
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

# How library names are shown in the report (anything not listed is Title Cased)
LIBRARY_LABELS = {"jcpl": "Jefferson County (JCPL)", "douglas": "Douglas County",
                  "anythink": "Anythink (Adams County)", "bemis": "Bemis (Littleton)"}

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

archive.setup(DATA_DIR)

# Finished reports, kept in memory for the download link and the "Share" form:
# {run id: {"csv": csv text, "summary": public counts, "collection": fingerprint, "sample": bool}}
RUNS = OrderedDict()


# ---------------------------------------------------------------- reading letters

def library_from_name(name):
    """Guess a letter's library from its path inside the upload. This is only the
    fallback, used when the letter's text names no known library.

    "denver_notice_01.pdf"            -> "denver"   (start of the file name)
    "Arapahoe/letter_001.pdf"         -> "arapahoe" (folder name; capitals don't matter)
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


def analyze_uploads(files, batch):
    """Run the keyword analysis on uploaded letters, and save each new file to the
    private archive. Returns (one row per letter, each file's fingerprint, how many
    files were new to the archive)."""
    rows, prints, added = [], [], 0
    with tempfile.TemporaryDirectory() as folder:  # the upload copies are deleted when done
        for path, name in save_uploads(files, folder):
            # library=None: read the library's name from the letter; the file name is the fallback
            letters = cr.analyze_file(path, None, PurePosixPath(name).name, fallback=library_from_name(name))
            rows += letters
            sha = archive.fingerprint(path)
            prints.append(sha)
            if sha not in SAMPLE_PRINTS:  # the bundled mock letters are never archived
                added += archive.save_file(path, name, batch, letter_facts(to_dataframe(letters)))
    return rows, prints, added


def letter_facts(df):
    """What the archive keeps about each letter in a DataFrame from to_dataframe()."""
    def value(x):  # pandas marks blanks as NaN or NA; the database wants None
        return None if pd.isna(x) else x
    return [{"letter": int(row["letter"]), "library": row["library"], "status": row["status"],
             "category": value(row["category"]), "tier": value(row["tier"]),
             "date": row["date"].strftime("%Y-%m-%d") if pd.notna(row["date"]) else None,
             "mentioned": list(row["mentioned"]), "what_happened": value(row["what happened"])}
            for _, row in df.iterrows()]


# ---------------------------------------------------------------- analysis with pandas

def to_dataframe(rows):
    """Turn the analysis rows into a pandas DataFrame with a few extra columns:
    status, category, tier, and the letter's date (read from its file name)."""
    df = pd.DataFrame(rows, columns=cr.RESULT_COLUMNS)

    # What happened to each letter: counted, no keywords matched, or set aside
    df["status"] = "counted"
    df.loc[df["most serious reason"].isna(), "status"] = "no keywords matched"
    df.loc[df["what happened"].isna(), "status"] = "set aside"

    # Library names: ignore capital letters and stray spaces, so "Arapahoe" and
    # "arapahoe " are one library, then show them nicely ("jcpl" -> "Jefferson County (JCPL)")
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
    """The numbers about a set of letters that are safe to show anyone, for the Board.

    Counts only. Library and reason names come from fixed lists in count_reasons.py
    and keywords.py, never from a letter's own words, and dates are rounded to the
    month. File names, incident descriptions and the words flagged in each letter
    are left out, since they can name or describe a person. `df` needs the columns
    library, status, category, tier, date and mentioned."""
    counted = df[df["status"] == "counted"]
    reasons = counted["category"].value_counts()
    tiers_seen = counted.groupby("category")["tier"].agg(set)
    months = pd.to_datetime(df["date"], errors="coerce").dropna().dt.to_period("M")
    mentioned = pd.Series([c for cats in df["mentioned"] for c in cats], dtype="object").value_counts()
    return {
        "letters": int(len(df)),
        "counted": int(len(counted)),
        "libraries": {library: int(n) for library, n in df["library"].value_counts().items()},
        "reasons": {reason: int(n) for reason, n in reasons.items()},
        # each reason's most serious tier, for its color ("Inappropriate Activities" is in two)
        "tier_of": {reason: next(t for t in TIERS if t in tiers_seen[reason]) for reason in reasons.index},
        "tiers": {tier: int(n) for tier, n in counted["tier"].value_counts().reindex(TIERS, fill_value=0).items()},
        "mentioned": {reason: int(n) for reason, n in mentioned.items()},
        "months": {str(month): int(n) for month, n in months.value_counts().sort_index().items()},
        "first_month": months.min().strftime("%b %Y") if len(months) else None,
        "last_month": months.max().strftime("%b %Y") if len(months) else None,
    }


# ---------------------------------------------------------------- charts with Matplotlib

# The report's color palette (dark mode, mostly green). Charts and page share it.
COLORS = {
    "background": "#0b1512",   # page background: near-black green
    "card": "#12211c",         # card and chart background
    "line": "#23392f",         # borders and grid lines
    "text": "#e3efe8",         # main text
    "muted": "#93ab9f",        # secondary text
    "green": "#34d399",        # main accent
    "deep_green": "#0f8a5f",   # darker green for gradients
    "teal": "#22b8c4",
    "amber": "#f5b94a",
    "coral": "#f07560",
    "violet": "#a78bfa",
}
# One color per severity tier, most serious first: Severe, Serious, Minor, Below Minor
TIER_COLORS = dict(zip(TIERS, [COLORS["coral"], COLORS["amber"], COLORS["teal"], COLORS["violet"]]))

# Make every Matplotlib chart match the dark page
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
    """Charts for the Board, drawn from a public_summary() and nothing else. Returns {name: image}."""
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
    ("keywords.py", "The 30 behavior groups, their keywords, the context rules, and the severity tiers."),
    ("app.py", "The web site: uploads, the pandas statistics, the Matplotlib charts, the Board and the admin pages."),
    ("archive.py", "The private archive of uploaded letters and the Board's posts, kept in an SQLite database."),
    ("pages.py", "The HTML pages, and the facts and sources on the Why it matters and Get the records tabs."),
    ("test_app.py", "Automated tests run on the 66 sample letters."),
]
CODE_FORMATTER = HtmlFormatter(style="github-dark", linenos="table", cssclass="code")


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
    """The sample letter files bundled in suspension_letters/."""
    if not SAMPLE_FOLDER.is_dir():
        return []
    return [f for f in SAMPLE_FOLDER.rglob("*") if f.suffix.lower() in LETTER_TYPES]


# Fingerprints of the sample letters: if someone uploads them, they aren't archived,
# so made-up letters never get mixed into the real totals.
SAMPLE_PRINTS = {archive.fingerprint(f) for f in sample_files()}
SAMPLE = {}  # the sample letters' analysis, made the first time it's needed


def sample_frame():
    """The sample letters analyzed into a DataFrame (worked out once, then reused)."""
    if "df" not in SAMPLE:
        SAMPLE["df"] = to_dataframe(cr.analyze_folder(SAMPLE_FOLDER))
    return SAMPLE["df"]


def ensure_example_post():
    """Put the sample letters on the Board as a labeled example, so it's never empty."""
    if sample_files() and not archive.has_example():
        archive.add_post("Example post: the 66 sample letters", "12 Colorado library systems (made-up incidents)",
                         "Project demo", public_summary(sample_frame()), "example", example=True)


# ---------------------------------------------------------------- pages

@app.context_processor
def shared_values():
    """Values every page template can use: colors, the tab bar and the logo."""
    return {"c": COLORS, "tier_colors": TIER_COLORS, "nav": pages.NAV, "logo": pages.LOGO}


def analyze_page(**values):
    """The Analyze tab, with a report if `values` has one."""
    values.setdefault("stats", None)
    values.setdefault("images", {})
    return render_template("analyze.html", active="analyze", max_mb=MAX_UPLOAD_MB,
                           sample_count=len(sample_files()), illustration=pages.ILLUSTRATION,
                           min_post=MIN_POST_LETTERS, **values)


def report(rows, prints=(), added=None, sample=False):
    """Build the report for a list of analysis rows.

    prints -- fingerprints of the uploaded files (none for the sample letters)
    added  -- how many of those files were new to the archive"""
    if not rows:
        return analyze_page(error="No PDF or TXT letters were found in the upload.")
    df = to_dataframe(rows)
    stats = statistics(df)

    # Keep what the download link and the Share form need; drop reports past KEEP_RUNS
    run_id = uuid.uuid4().hex[:12]
    RUNS[run_id] = {"csv": df[cr.RESULT_COLUMNS].to_csv(index=False),
                    "summary": public_summary(df),
                    "collection": archive.collection_fingerprint(prints) if prints else None,
                    # uploading the sample letters counts as the sample, too
                    "sample": sample or set(prints) <= SAMPLE_PRINTS}
    while len(RUNS) > KEEP_RUNS:
        RUNS.popitem(last=False)
    archived = None if sample else {"files": len(prints), "new": added}
    return analyze_page(stats=stats, images=charts(stats), run_id=run_id, share=RUNS[run_id],
                        summary=RUNS[run_id]["summary"], archived=archived)


@app.route("/")
def home():
    """The start page: upload form, no report yet."""
    return analyze_page()


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyze the letters the user uploaded, and add them to the archive."""
    files = [f for f in request.files.getlist("letters") if f.filename]
    if not files:
        return analyze_page(error="Choose one or more PDF, TXT or ZIP files first.")
    try:
        rows, prints, added = analyze_uploads(files, batch=uuid.uuid4().hex[:12])
    except zipfile.BadZipFile:
        return analyze_page(error="One of the ZIP files is damaged or isn't really a ZIP file.")
    return report(rows, prints, added)


@app.route("/sample", methods=["POST"])
def sample():
    """Analyze the bundled sample letters in suspension_letters/ (not archived)."""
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
    return render_template("records.html", active="records", contacts=pages.COLORADO_CONTACTS,
                           states=pages.STATES, letters=pages.REQUEST_LETTERS)


# ---------------------------------------------------------------- the Board

BOARD_CHARTS = {}  # the combined charts, kept until the archive changes


def combined_view():
    """Totals and charts for everything in the archive. Until the first upload,
    a preview made from the sample letters, clearly labeled."""
    letters = archive.public_letters()
    preview = not letters
    if preview:
        df = sample_frame()
    else:
        df = pd.DataFrame(letters).rename(columns={"letter_date": "date"})
    totals = archive.totals()
    key = (preview, totals["letters"], totals["last"])
    if BOARD_CHARTS.get("key") != key:  # redraw only when letters were added or removed
        summary = public_summary(df)
        BOARD_CHARTS.update(key=key, summary=summary, images=summary_charts(summary))
    return {"preview": preview, "summary": BOARD_CHARTS["summary"], "images": BOARD_CHARTS["images"],
            "uploads": 1 if preview else totals["uploads"]}


def board_page(message=None, ok=False, status=200):
    """The Board tab, with an optional message at the top."""
    ensure_example_post()
    return render_template("board.html", active="board", posts=archive.posts(), combined=combined_view(),
                           message=message, message_ok=ok), status


@app.route("/board")
def board():
    return board_page()


@app.route("/board/post", methods=["POST"])
def share():
    """Post a report's public summary to the Board. The numbers come from the report
    kept on the server, not from the form, so a post can't contain anything else."""
    run = RUNS.get(request.form.get("run_id", ""))
    if run is None:
        return board_page("That report has expired. Upload the letters again to post them.", status=404)
    if run["sample"] or run["summary"]["counted"] < MIN_POST_LETTERS:
        return board_page("Those results can't be posted.", status=400)
    if not archive.clean_text(request.form.get("title"), 90):
        return board_page("Give your post a title.", status=400)
    # The post doesn't keep the per-month counts, only the first and last month
    summary = {key: value for key, value in run["summary"].items() if key != "months"}
    number = archive.add_post(request.form.get("title"), request.form.get("place"),
                              request.form.get("author"), summary, run["collection"])
    if number is None:
        return board_page("These letters are already on the Board.", status=409)
    return redirect(f"/board#post-{number}", code=303)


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
    """The administrator's view of the private archive (or the login form)."""
    if not is_admin():
        return render_template("admin_login.html", active=None, enabled=bool(ADMIN_PASSWORD), error=None)
    return render_template("admin.html", active=None, totals=archive.totals(), letters=archive.admin_letters(),
                           posts=archive.posts(), data_dir=DATA_DIR,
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


def safe_name(text):
    """A file name with only safe characters, for names inside the ZIP download."""
    return re.sub(r"[^\w.() -]", "_", str(text or "unknown"))[:120]


@app.route("/admin/letters.zip")
@admin_only
def admin_zip():
    """Every archived letter file in one ZIP, in a folder per library."""
    bundle = tempfile.TemporaryFile()  # deleted when the download is done
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zipped:
        done = set()
        for row in archive.admin_letters():
            if row["sha256"] in done:  # a file holding several letters is listed once per letter
                continue
            done.add(row["sha256"])
            path, original = archive.letter_file(row["sha256"])
            if path is not None and path.exists():
                name = PurePosixPath(original or path.name).name
                zipped.write(path, f"{safe_name(row['library'])}/{row['sha256'][:8]}_{safe_name(name)}")
    bundle.seek(0)
    return send_file(bundle, mimetype="application/zip", as_attachment=True,
                     download_name="suspension_letter_archive.zip")


@app.route("/admin/letters.csv")
@admin_only
def admin_csv():
    """Every archived letter's results in one CSV, including file names and incident text."""
    table = pd.DataFrame(archive.admin_letters())
    return Response(table.to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=suspension_letter_archive.csv"})


@app.route("/admin/letter/<sha>")
@admin_only
def admin_letter(sha):
    """Download one archived letter file."""
    path, original = archive.letter_file(sha)
    if path is None or not path.exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=PurePosixPath(original or path.name).name)


@app.route("/admin/letter/<sha>/delete", methods=["POST"])
@admin_only
def admin_delete_letter(sha):
    archive.delete_file(sha)
    return redirect("/admin", code=303)


@app.route("/admin/post/<int:number>/delete", methods=["POST"])
@admin_only
def admin_delete_post(number):
    archive.delete_post(number)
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
