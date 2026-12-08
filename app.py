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
"""
import base64
import io
import re
import tempfile
import uuid
import zipfile
from collections import OrderedDict
from pathlib import Path, PurePosixPath

import matplotlib
matplotlib.use("Agg")  # draw charts to image files, not to a window on screen
import matplotlib.pyplot as plt
import pandas as pd
from flask import Flask, Response, abort, render_template_string, request
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

import count_reasons as cr  # the keyword analysis: reads letters, finds reasons
from keywords import SEVERITY

# ============================== SETTINGS ==============================

SAMPLE_FOLDER = Path(__file__).parent / "suspension_letters"  # the bundled mock letters
LETTER_TYPES = (".pdf", ".txt")       # file types that can hold a letter
MAX_UPLOAD_MB = 200                   # biggest upload accepted, all files together
TOP_WORDS = 25                        # how many frequent words to show
TOP_PHRASES = 15                      # how many frequent two-word phrases to show
KEEP_RUNS = 20                        # how many past reports stay available to download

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

# Finished reports' CSV files, kept in memory so they can be downloaded: {run id: csv text}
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


def analyze_uploads(files):
    """Run the keyword analysis on uploaded letters and return one row per letter."""
    rows = []
    with tempfile.TemporaryDirectory() as folder:  # deleted again when the analysis is done
        for path, name in save_uploads(files, folder):
            # library=None: read the library's name from the letter; the file name is the fallback
            rows += cr.analyze_file(path, None, PurePosixPath(name).name, fallback=library_from_name(name))
    return rows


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
        ax.grid(axis="x", linewidth=0.6)
        ax.tick_params(axis="y", length=0)
        for y, value in enumerate(data.values):  # write each count at the end of its bar
            ax.text(value, y, f"  {value}", va="center", fontsize=9, color=COLORS["text"])
    return draw


def charts(stats):
    """Make every chart in the report. Returns {name: image}."""
    images = {}
    images["library"] = chart(barh(stats["by_library"]["letters"], COLORS["green"], "Letters"),
                              height=max(3, 0.38 * len(stats["by_library"]) + 1))
    if len(stats["by_reason"]):
        reasons = stats["by_reason"].set_index("category")
        # each reason's bar takes the color of its most serious tier
        tier_of = {c: t.split(" / ")[0] for c, t in reasons["tier"].items()}
        images["reason"] = chart(barh(reasons["letters"], lambda c: TIER_COLORS.get(tier_of[c], COLORS["green"]),
                                      "Letters (most serious reason)"),
                                 height=max(3, 0.36 * len(reasons) + 1), width=5.5)

        def draw_tiers(ax):
            tiers = stats["by_tier"]
            ax.bar(tiers.index, tiers.values, color=[TIER_COLORS[t] for t in tiers.index], width=0.6)
            ax.set_ylabel("Letters")
            ax.grid(axis="y", linewidth=0.6)
            ax.tick_params(axis="x", colors=COLORS["text"], length=0)
            for x, value in enumerate(tiers.values):
                ax.text(x, value, str(value), ha="center", va="bottom", fontsize=10, color=COLORS["text"])
        images["tier"] = chart(draw_tiers, height=3, width=5.5)
    if len(stats["behaviors"]):
        images["behaviors"] = chart(barh(stats["behaviors"], COLORS["teal"], "Letters mentioning it"),
                                    height=max(3, 0.34 * len(stats["behaviors"]) + 1))
    if len(stats["words"]):
        images["words"] = chart(barh(stats["words"], COLORS["violet"], "Times used"),
                                height=max(3, 0.27 * len(stats["words"]) + 1), width=5.5)
    if stats["by_month"] is not None:
        months = stats["by_month"]

        def draw_months(ax):
            x = months.index.astype(str)
            ax.fill_between(x, months.values, color=COLORS["green"], alpha=0.15)
            ax.plot(x, months.values, marker="o", color=COLORS["green"], linewidth=2)
            ax.set_ylabel("Letters")
            ax.grid(axis="y", linewidth=0.6)
            ax.tick_params(axis="x", rotation=45)
        images["month"] = chart(draw_months, height=3.2)
    return images


# ---------------------------------------------------------------- web pages

# The picture at the top of the page: a library at night, a group of patrons,
# and an investigator looking at them through a magnifying glass. Drawn in SVG,
# so it needs no image file and stays sharp at any size.
ILLUSTRATION = """
<svg viewBox="0 0 520 300" role="img" aria-label="An investigator with a magnifying glass looking at a group of library patrons in front of a library building" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0d2a20"/><stop offset="1" stop-color="#12382a"/>
    </linearGradient>
    <linearGradient id="stone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2c5a47"/><stop offset="1" stop-color="#1d4234"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#f5b94a" stop-opacity="0.55"/><stop offset="1" stop-color="#f5b94a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lens" cx="0.35" cy="0.35" r="0.7">
      <stop offset="0" stop-color="#bff5dc" stop-opacity="0.55"/><stop offset="1" stop-color="#34d399" stop-opacity="0.12"/>
    </radialGradient>
    <clipPath id="lensclip"><circle cx="300" cy="178" r="34"/></clipPath>
  </defs>
  <rect width="520" height="300" rx="18" fill="url(#sky)"/>
  <!-- moon and stars -->
  <circle cx="455" cy="48" r="20" fill="#e8f5d0"/><circle cx="463" cy="42" r="18" fill="#0f2d22"/>
  <g fill="#cfeee0"><circle cx="60" cy="34" r="1.6"/><circle cx="140" cy="22" r="1.2"/><circle cx="390" cy="28" r="1.4"/>
    <circle cx="230" cy="16" r="1.1"/><circle cx="500" cy="90" r="1.2"/><circle cx="30" cy="80" r="1.1"/></g>
  <!-- library building -->
  <ellipse cx="170" cy="150" rx="150" ry="70" fill="url(#glow)"/>
  <polygon points="40,98 170,44 300,98" fill="#34d399"/>
  <polygon points="58,94 170,52 282,94" fill="#1d4234"/>
  <rect x="48" y="98" width="244" height="16" fill="#2c5a47"/>
  <text x="170" y="110.5" text-anchor="middle" font-family="Georgia, serif" font-size="11" letter-spacing="4" fill="#d9f7e8">LIBRARY</text>
  <rect x="56" y="114" width="228" height="106" fill="url(#stone)"/>
  <g fill="#3f7a61">
    <rect x="66" y="114" width="12" height="106"/><rect x="106" y="114" width="12" height="106"/>
    <rect x="222" y="114" width="12" height="106"/><rect x="262" y="114" width="12" height="106"/>
  </g>
  <g fill="#f5b94a"><rect x="84" y="132" width="16" height="22" rx="8"/><rect x="240" y="132" width="16" height="22" rx="8"/>
    <rect x="84" y="170" width="16" height="22" rx="2"/><rect x="240" y="170" width="16" height="22" rx="2"/></g>
  <path d="M146 220 V170 a24 24 0 0 1 48 0 V220 Z" fill="#f5b94a" opacity="0.9"/>
  <line x1="170" y1="150" x2="170" y2="220" stroke="#1d4234" stroke-width="2"/>
  <!-- book on the door arch -->
  <path d="M158 160 q12 -6 12 0 q0 -6 12 0 v10 q-12 -6 -12 0 q0 -6 -12 0 Z" fill="#1d4234"/>
  <rect x="44" y="220" width="252" height="8" fill="#3f7a61"/><rect x="36" y="228" width="268" height="8" fill="#2c5a47"/>
  <rect x="0" y="236" width="520" height="64" rx="0" fill="#0e2219"/>
  <!-- patrons -->
  <g>
    <circle cx="232" cy="190" r="10" fill="#f0c7a0"/><path d="M216 236 q0 -34 16 -34 q16 0 16 34 Z" fill="#f07560"/>
    <circle cx="268" cy="186" r="11" fill="#8d5a3c"/><path d="M250 236 q0 -38 18 -38 q18 0 18 38 Z" fill="#a78bfa"/>
    <circle cx="304" cy="192" r="9.5" fill="#d9a47a"/><path d="M289 236 q0 -32 15 -32 q15 0 15 32 Z" fill="#22b8c4"/>
    <circle cx="338" cy="188" r="10.5" fill="#5e3b28"/><path d="M321 236 q0 -36 17 -36 q17 0 17 36 Z" fill="#f5b94a"/>
    <!-- a patron holding a book -->
    <rect x="262" y="210" width="14" height="10" rx="1.5" fill="#e3efe8"/><line x1="269" y1="210" x2="269" y2="220" stroke="#a78bfa" stroke-width="1.2"/>
  </g>
  <!-- what the magnifying glass shows: the patron, drawn bigger and highlighted -->
  <g clip-path="url(#lensclip)">
    <rect x="260" y="140" width="80" height="80" fill="#0f3a2a"/>
    <circle cx="304" cy="176" r="13" fill="#d9a47a"/><path d="M283 236 q0 -44 21 -44 q21 0 21 44 Z" fill="#22b8c4"/>
    <circle cx="299" cy="174" r="1.6" fill="#0b1512"/><circle cx="309" cy="174" r="1.6" fill="#0b1512"/>
  </g>
  <!-- investigator: trench coat, hat, magnifying glass -->
  <g>
    <path d="M392 262 l-6 -70 q0 -18 22 -18 h14 q22 0 22 18 l-6 70 Z" fill="#c9a56a"/>
    <path d="M412 176 l-6 86 h-6 l-5 -72 Z" fill="#a98953"/>
    <rect x="393" y="214" width="58" height="6" fill="#6b5330"/>
    <circle cx="416" cy="160" r="13" fill="#e2b48c"/>
    <path d="M396 152 h40 l-4 -4 h-32 Z" fill="#1d3b2f"/><path d="M402 148 q2 -18 14 -18 q12 0 14 18 Z" fill="#1d3b2f"/>
    <rect x="402" y="144" width="28" height="4" fill="#34d399"/>
    <!-- arm reaching to the glass -->
    <path d="M396 196 q-30 -8 -54 -6" stroke="#c9a56a" stroke-width="11" stroke-linecap="round" fill="none"/>
    <circle cx="340" cy="190" r="6" fill="#e2b48c"/>
    <line x1="337" y1="198" x2="326" y2="204" stroke="#6b5330" stroke-width="7" stroke-linecap="round"/>
  </g>
  <circle cx="300" cy="178" r="34" fill="url(#lens)" stroke="#e3efe8" stroke-width="5"/>
  <path d="M282 164 a22 22 0 0 1 14 -10" stroke="#ffffff" stroke-opacity="0.7" stroke-width="3" fill="none" stroke-linecap="round"/>
  <line x1="325" y1="202" x2="336" y2="196" stroke="#e3efe8" stroke-width="5" stroke-linecap="round"/>
  <!-- floating letters being analyzed -->
  <g transform="translate(470 150) rotate(8)"><rect width="34" height="42" rx="4" fill="#e3efe8"/>
    <rect x="6" y="8" width="22" height="3" fill="#93ab9f"/><rect x="6" y="15" width="18" height="3" fill="#93ab9f"/>
    <rect x="6" y="22" width="20" height="3" fill="#f07560"/><circle cx="25" cy="33" r="6" fill="#34d399"/>
    <path d="M22 33 l2.2 2.2 l4 -4.4" stroke="#0b1512" stroke-width="1.8" fill="none"/></g>
  <g transform="translate(18 170) rotate(-10)"><rect width="30" height="38" rx="4" fill="#e3efe8"/>
    <rect x="5" y="7" width="20" height="3" fill="#93ab9f"/><rect x="5" y="14" width="15" height="3" fill="#f5b94a"/>
    <rect x="5" y="21" width="18" height="3" fill="#93ab9f"/></g>
</svg>"""

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Library Suspension Letter Analyzer</title>
<style>
  :root {
    --bg: {{ c.background }}; --card: {{ c.card }}; --line: {{ c.line }}; --text: {{ c.text }}; --muted: {{ c.muted }};
    --green: {{ c.green }}; --deep: {{ c.deep_green }}; --teal: {{ c.teal }}; --amber: {{ c.amber }};
    --coral: {{ c.coral }}; --violet: {{ c.violet }};
  }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; margin: 0; color: var(--text);
         background: radial-gradient(1200px 600px at 80% -10%, #12382a 0%, var(--bg) 60%) fixed; line-height: 1.5; }
  a { color: var(--green); }
  code { background: #0a1a14; padding: 1px 5px; border-radius: 4px; color: var(--amber); }

  /* top banner with the illustration */
  .hero { max-width: 1140px; margin: 0 auto; padding: 36px 32px 12px; display: grid;
          grid-template-columns: 1.05fr 1fr; gap: 32px; align-items: center; }
  .eyebrow { display: inline-block; font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
             color: var(--green); border: 1px solid #1f5a42; background: #0f2a20; padding: 4px 10px; border-radius: 99px; }
  .hero h1 { font-size: 40px; line-height: 1.1; margin: 14px 0 12px; letter-spacing: -.02em; }
  .hero h1 span { background: linear-gradient(90deg, var(--green), var(--teal)); -webkit-background-clip: text;
                  background-clip: text; color: transparent; }
  .hero p { color: var(--muted); font-size: 17px; margin: 0 0 18px; max-width: 520px; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { font-size: 13px; padding: 5px 11px; border-radius: 99px; background: #0f2219; border: 1px solid var(--line); }
  .chip i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
  .hero svg { width: 100%; height: auto; filter: drop-shadow(0 18px 40px rgba(0,0,0,.45)); }

  main { max-width: 1140px; margin: 0 auto; padding: 16px 32px 60px; }
  section { background: linear-gradient(180deg, #142620, var(--card)); border: 1px solid var(--line);
            border-radius: 16px; padding: 22px 26px; margin-bottom: 22px; position: relative; overflow: hidden; }
  section::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent, var(--green)); }
  h2 { margin: 0 0 12px; font-size: 20px; display: flex; align-items: center; gap: 10px; }
  h2 .dot { width: 12px; height: 12px; border-radius: 4px; background: var(--accent, var(--green)); flex: none; }
  h3 { font-size: 15px; color: var(--muted); margin: 4px 0 8px; }
  .muted { color: var(--muted); font-size: 14px; }

  /* upload area */
  .upload { display: grid; grid-template-columns: 1fr auto; gap: 18px; align-items: center; }
  .drop { border: 2px dashed #2b5b47; border-radius: 12px; padding: 16px; background: #0e1d18; }
  input[type=file] { color: var(--muted); font-size: 14px; }
  input[type=file]::file-selector-button { background: #1a3a2e; color: var(--text); border: 1px solid #2b5b47;
       border-radius: 8px; padding: 8px 14px; margin-right: 12px; cursor: pointer; }
  .button { background: linear-gradient(135deg, var(--green), var(--deep)); color: #04130d; font-weight: 700;
            border: 0; border-radius: 10px; padding: 11px 18px; font-size: 15px; cursor: pointer;
            box-shadow: 0 6px 18px rgba(52, 211, 153, .25); }
  .button:hover { filter: brightness(1.08); }
  .button.secondary { background: transparent; color: var(--teal); border: 1px solid var(--teal); box-shadow: none; }
  .row { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 12px; }
  .error { background: #3a1712; color: #ffb4a6; border: 1px solid #7a2e22; padding: 10px 14px; border-radius: 10px; }

  /* overview numbers: one accent color per card */
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
  .card { background: #0e1d18; border: 1px solid var(--line); border-top: 3px solid var(--c); border-radius: 12px;
          padding: 14px 16px; color: var(--muted); font-size: 14px; }
  .card b { display: block; font-size: 30px; color: var(--c); line-height: 1.1; margin-bottom: 4px; }
  .card:nth-child(1) { --c: var(--green); } .card:nth-child(2) { --c: var(--teal); }
  .card:nth-child(3) { --c: var(--amber); } .card:nth-child(4) { --c: var(--violet); }
  .card:nth-child(5) { --c: var(--coral); }
  .download { display: inline-block; margin-top: 14px; padding: 8px 14px; border-radius: 9px; text-decoration: none;
              background: #0f2a20; border: 1px solid #1f5a42; color: var(--green); font-weight: 600; }

  /* tables */
  table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0; }
  th, td { border: 0; border-bottom: 1px solid var(--line); padding: 7px 10px; text-align: left; vertical-align: top; }
  thead th { background: #0f2a20; color: var(--green); font-weight: 600; position: sticky; top: 0; }
  tbody th { color: var(--text); font-weight: 600; }
  tbody tr:nth-child(even) { background: rgba(255,255,255,.02); }
  tbody tr:hover { background: rgba(52, 211, 153, .07); }
  table.dataframe { border: 0; }
  .scroll { overflow-x: auto; border-radius: 10px; }
  img.chart { width: 100%; border-radius: 10px; border: 1px solid var(--line); }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; color: var(--muted); margin: 6px 0 12px; }
  .legend i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  /* How it works */
  .steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 6px 0 18px; }
  .step { background: #0e1d18; border: 1px solid var(--line); border-radius: 12px; padding: 14px; font-size: 14px; color: var(--muted); }
  .step b { display: block; color: var(--text); margin: 6px 0 4px; font-size: 15px; }
  .step .num { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%;
               background: var(--c); color: #04130d; font-weight: 800; font-size: 13px; }
  .step code { font-size: 12px; }
  .step:nth-child(1) { --c: var(--green); } .step:nth-child(2) { --c: var(--teal); }
  .step:nth-child(3) { --c: var(--amber); } .step:nth-child(4) { --c: var(--coral); }
  .step:nth-child(5) { --c: var(--violet); } .step:nth-child(6) { --c: var(--green); }
  details.file { border: 1px solid var(--line); border-radius: 12px; margin-bottom: 10px; background: #0e1d18; overflow: hidden; }
  details.file summary { cursor: pointer; padding: 12px 16px; display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
  details.file summary:hover { background: rgba(52, 211, 153, .06); }
  details.file summary .fname { font-family: ui-monospace, Menlo, monospace; color: var(--green); font-weight: 700; }
  details.file summary .lines { font-size: 12px; color: var(--amber); }
  details.file summary .desc { color: var(--muted); font-size: 14px; flex-basis: 100%; }
  .codebox { max-height: 560px; overflow: auto; border-top: 1px solid var(--line); font-size: 12.5px; }
  .codebox .raw { display: block; padding: 8px 16px; font-size: 13px; }
  {{ code_css }}
  .code, .code pre, .codetable { background: #0a1611 !important; margin: 0; }
  .codetable { width: auto; border-collapse: collapse; }
  .codetable td { border: 0; padding: 0 12px; }
  .code pre { font-family: ui-monospace, Menlo, Consolas, monospace; line-height: 1.5; }
  .linenos pre, .linenos { color: #4e6a5d !important; background: #0a1611 !important; user-select: none; }
  .navlink { display: inline-block; margin-top: 16px; color: var(--green); text-decoration: none; font-weight: 600; }
  footer { text-align: center; color: var(--muted); font-size: 13px; padding: 10px 0 40px; }
  @media (max-width: 860px) { .hero, .two, .upload { grid-template-columns: 1fr; } .hero h1 { font-size: 32px; } }
</style></head><body>

<header class="hero">
  <div>
    <span class="eyebrow">Library patron conduct analytics</span>
    <h1>Why are patrons <span>suspended</span> from public libraries?</h1>
    <p>Upload suspension and ban letters, by the hundreds, and get a report on the reasons
       behind them and which libraries issue the most.</p>
    <div class="chips">
      <span class="chip"><i style="background: var(--green)"></i>Reads PDF &amp; TXT letters</span>
      <span class="chip"><i style="background: var(--teal)"></i>30 behavior groups</span>
      <span class="chip"><i style="background: var(--amber)"></i>Severity tiers</span>
      <span class="chip"><i style="background: var(--violet)"></i>Word frequency</span>
    </div>
    <a class="navlink" href="#how">See how it works and read the Python code &#8595;</a>
  </div>
  {{ illustration|safe }}
</header>

<main>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Analyze letters</h2>
  <form action="/analyze" method="post" enctype="multipart/form-data" class="upload">
    <div class="drop">
      <input type="file" name="letters" multiple accept=".pdf,.txt,.zip">
      <p class="muted" style="margin: 10px 0 0">PDF or TXT suspension letters, or a ZIP of many (up to {{ max_mb }} MB).
       Each letter's library is read from the letter itself (its letterhead), so files can have
       any name. Letters that name no known library fall back to their file or folder name.
       Uploaded files are deleted as soon as they are analyzed; the results are kept in memory only
       for the download link.</p>
    </div>
    <button class="button" type="submit">Analyze uploaded letters</button>
  </form>
  <form action="/sample" method="post" class="row">
    <button class="button secondary" type="submit">Analyze the {{ sample_count }} sample letters</button>
    <span class="muted">66 mock letters from 12 Colorado library systems</span>
  </form>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
</section>

{% if stats %}
<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>Overview</h2>
  <div class="cards">{% for label, value in stats.overview.items() %}<div class="card"><b>{{ value }}</b>{{ label }}</div>{% endfor %}</div>
  <p class="muted">Each letter is counted once, under its most serious reason, using the Severe / Serious / Minor
  tiers in keywords.py. Only the incident description is searched for libraries with a known letter layout.</p>
  <a class="download" href="/download/{{ run_id }}.csv">&#8595; Download the full results (CSV, one row per letter)</a>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Which libraries suspend the most?</h2>
  <img class="chart" src="{{ images.library }}" alt="Bar chart of letters per library">
  <div class="scroll">{{ stats.by_library.to_html(index_names=False)|safe }}</div>
</section>

{% if images.reason %}
<section style="--accent: var(--coral)">
  <h2><span class="dot"></span>Why are patrons suspended? (most serious reason per letter)</h2>
  <div class="legend">{% for tier, color in tier_colors.items() %}<span><i style="background: {{ color }}"></i>{{ tier }}</span>{% endfor %}</div>
  <div class="two">
    <div><img class="chart" src="{{ images.reason }}" alt="Bar chart of most serious reasons"></div>
    <div><img class="chart" src="{{ images.tier }}" alt="Bar chart of letters per severity tier">
         {{ stats.by_reason.to_html(index=False)|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.behaviors %}
<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>Every reason mentioned (a letter can mention several)</h2>
  <p class="muted">One letter often describes several behaviors (for example, intoxication and threats).
  This counts every reason with a keyword in the incident description; the chart above counts only each letter's most serious one.</p>
  <img class="chart" src="{{ images.behaviors }}" alt="Bar chart of reasons mentioned">
</section>
{% endif %}

{% if stats.crosstab is not none and stats.crosstab|length %}
<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Reasons by library</h2>
  <div class="scroll">{{ stats.crosstab.to_html(index_names=False)|safe }}</div>
</section>
{% endif %}

{% if images.words %}
<section style="--accent: var(--violet)">
  <h2><span class="dot"></span>Most frequently used words in incident descriptions</h2>
  <div class="two">
    <div><img class="chart" src="{{ images.words }}" alt="Bar chart of most frequent words"></div>
    <div><h3>Most frequent two-word phrases</h3>
      {{ stats.phrases.rename("times used").to_frame().to_html(index_names=False)|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.month %}
<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Letters per month</h2>
  <img class="chart" src="{{ images.month }}" alt="Line chart of letters per month">
</section>
{% endif %}

{% if stats.review|length %}
<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Letters to read by hand ({{ stats.review|length }})</h2>
  <p class="muted">These letters had no keyword matches, or their text could not be read. Keyword
  matching can miss behaviors that keywords.py doesn't list.</p>
  <div class="scroll">{{ stats.review.fillna("").to_html(index=False)|safe }}</div>
</section>
{% endif %}
{% endif %}

<section id="how" style="--accent: var(--violet)">
  <h2><span class="dot"></span>How it works</h2>
  <p class="muted">Each letter goes through these steps. The function that does each step is named below it;
  open a file to read its code.</p>
  <div class="steps">
    <div class="step"><span class="num">1</span><b>Read the letter</b>Text is pulled out of each PDF or TXT file. <code>get_text()</code></div>
    <div class="step"><span class="num">2</span><b>Find the library</b>The first library name in the letter, usually the letterhead. <code>find_library()</code></div>
    <div class="step"><span class="num">3</span><b>Cut to the incident</b>Only the incident description is kept, so standard wording isn't counted. <code>what_happened()</code></div>
    <div class="step"><span class="num">4</span><b>Match keywords</b>Regular expressions find the 30 behavior groups, with context rules. <code>reasons_in()</code></div>
    <div class="step"><span class="num">5</span><b>Rank severity</b>Each letter counts once, under its most serious reason. <code>most_serious()</code></div>
    <div class="step"><span class="num">6</span><b>Analyze &amp; chart</b>pandas builds the statistics; Matplotlib draws the charts. <code>statistics()</code>, <code>charts()</code></div>
  </div>
  {% for file in listings %}
  <details class="file">
    <summary><span class="fname">{{ file.name }}</span><span class="lines">{{ file.lines }} lines</span>
      <span class="desc">{{ file.description }}</span></summary>
    <div class="codebox">
      <a class="raw" href="/source/{{ file.name }}" target="_blank">Open as plain text</a>
      {{ file.html }}
    </div>
  </details>
  {% endfor %}
</section>
</main>
<footer>Library Suspension Letter Analyzer &middot; Python, Flask, pandas &amp; Matplotlib</footer>
</body></html>"""


# ---------------------------------------------------------------- showing the code

# The project's Python files, shown on the page under "How it works", in the
# order a letter passes through them. (file name, what it does)
SOURCE_FILES = [
    ("count_reasons.py", "Reads each letter, finds the incident description, matches keywords "
                         "and picks the most serious reason."),
    ("keywords.py", "The 30 behavior groups, their keywords, the context rules, and the severity tiers."),
    ("app.py", "This web page: uploads, the pandas statistics, the Matplotlib charts and the report."),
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


def sample_count():
    """How many sample letters are bundled in suspension_letters/."""
    if not SAMPLE_FOLDER.is_dir():
        return 0
    return sum(1 for f in SAMPLE_FOLDER.rglob("*") if f.suffix.lower() in LETTER_TYPES)


def report(rows):
    """Build the report page for a list of analysis rows."""
    if not rows:
        return page(error="No PDF or TXT letters were found in the upload.")
    df = to_dataframe(rows)
    stats = statistics(df)

    # keep the CSV so the "Download" link works; drop the oldest reports past KEEP_RUNS
    run_id = uuid.uuid4().hex[:12]
    RUNS[run_id] = df[cr.RESULT_COLUMNS].to_csv(index=False)
    while len(RUNS) > KEEP_RUNS:
        RUNS.popitem(last=False)
    return page(stats=stats, images=charts(stats), run_id=run_id)


def page(**values):
    """Fill in the page template; `values` holds the report parts, if any."""
    values.setdefault("stats", None)
    values.setdefault("images", {})
    return render_template_string(PAGE, max_mb=MAX_UPLOAD_MB, sample_count=sample_count(), c=COLORS,
                                  tier_colors=TIER_COLORS, illustration=ILLUSTRATION, listings=LISTINGS,
                                  code_css=Markup(CODE_FORMATTER.get_style_defs(".code")), **values)


@app.route("/")
def home():
    """The start page: upload form, no report yet."""
    return page()


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyze the letters the user uploaded."""
    files = [f for f in request.files.getlist("letters") if f.filename]
    if not files:
        return page(error="Choose one or more PDF, TXT or ZIP files first.")
    try:
        rows = analyze_uploads(files)
    except zipfile.BadZipFile:
        return page(error="One of the ZIP files is damaged or isn't really a ZIP file.")
    return report(rows)


@app.route("/sample", methods=["POST"])
def sample():
    """Analyze the bundled sample letters in suspension_letters/."""
    if not SAMPLE_FOLDER.is_dir():
        return page(error=f"The sample folder {SAMPLE_FOLDER} is missing.")
    return report(cr.analyze_folder(SAMPLE_FOLDER))


@app.route("/download/<run_id>.csv")
def download(run_id):
    """Send a finished report's results as a CSV file."""
    if run_id not in RUNS:
        abort(404)
    return Response(RUNS[run_id], mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=suspension_results.csv"})


@app.route("/source/<name>")
def source(name):
    """Show one of the project's Python files as plain text (only the files in SOURCE_FILES)."""
    if name not in dict(SOURCE_FILES):
        abort(404)
    path = Path(__file__).parent / name
    return Response(path.read_text(encoding="utf-8"), mimetype="text/plain; charset=utf-8")


@app.errorhandler(413)
def too_big(_error):
    """Shown when an upload is bigger than MAX_UPLOAD_MB."""
    return page(error=f"That upload is over {MAX_UPLOAD_MB} MB. Try fewer files at a time."), 413


if __name__ == "__main__":
    # On your own computer: http://127.0.0.1:5050 (not 5000, which macOS uses for AirPlay).
    # A hosting service sets PORT itself; online, the app is started with gunicorn instead
    # (see render.yaml), which serves many visitors at once.
    import os
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
