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

def chart(draw, height=4.0):
    """Draw one Matplotlib chart with the function `draw(ax)` and return it as
    a PNG image the web page can show directly (a base64 data URL)."""
    fig, ax = plt.subplots(figsize=(8, height))
    draw(ax)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    plt.close(fig)  # free the memory; a server may draw many charts
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def barh(series, color, xlabel):
    """Return a function that draws `series` as horizontal bars, biggest at the top."""
    def draw(ax):
        data = series.sort_values()
        ax.barh(data.index.astype(str), data.values, color=color)
        ax.set_xlabel(xlabel)
        for y, value in enumerate(data.values):  # write each count at the end of its bar
            ax.text(value, y, f" {value}", va="center", fontsize=8)
    return draw


def charts(stats):
    """Make every chart in the report. Returns {name: image}."""
    images = {}
    images["library"] = chart(barh(stats["by_library"]["letters"], "#2f6db3", "Letters"),
                              height=max(3, 0.35 * len(stats["by_library"]) + 1))
    if len(stats["by_reason"]):
        reasons = stats["by_reason"].set_index("category")["letters"]
        images["reason"] = chart(barh(reasons, "#c0504d", "Letters (most serious reason)"),
                                 height=max(3, 0.35 * len(reasons) + 1))
        tier_colors = ["#8b1a1a", "#d9822b", "#e3b23c", "#8fa8c8"][:len(TIERS)]
        images["tier"] = chart(lambda ax: (ax.bar(stats["by_tier"].index, stats["by_tier"].values,
                                                  color=tier_colors), ax.set_ylabel("Letters")), height=3)
    if len(stats["behaviors"]):
        images["behaviors"] = chart(barh(stats["behaviors"], "#6b8e23", "Letters mentioning it"),
                                    height=max(3, 0.3 * len(stats["behaviors"]) + 1))
    if len(stats["words"]):
        images["words"] = chart(barh(stats["words"], "#7a5195", "Times used"),
                                height=max(3, 0.28 * len(stats["words"]) + 1))
    if stats["by_month"] is not None:
        months = stats["by_month"]
        images["month"] = chart(lambda ax: (ax.plot(months.index.astype(str), months.values, marker="o",
                                                    color="#2f6db3"),
                                            ax.set_ylabel("Letters"),
                                            ax.tick_params(axis="x", rotation=45)), height=3.2)
    return images


# ---------------------------------------------------------------- web pages

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Library Suspension Letter Analyzer</title>
<style>
  body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; margin: 0; color: #222; background: #f5f6f8; }
  header { background: #1f3b5c; color: white; padding: 22px 32px; }
  header h1 { margin: 0 0 4px; font-size: 24px; }
  header p { margin: 0; opacity: .85; }
  main { max-width: 1100px; margin: 0 auto; padding: 24px 32px 60px; }
  section { background: white; border-radius: 8px; padding: 20px 24px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
  h2 { margin-top: 0; font-size: 19px; color: #1f3b5c; }
  .cards { display: flex; flex-wrap: wrap; gap: 12px; }
  .card { flex: 1 1 160px; background: #eef3f9; border-radius: 6px; padding: 12px 14px; }
  .card b { display: block; font-size: 26px; color: #1f3b5c; }
  table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0; }
  th, td { border-bottom: 1px solid #e3e6ea; padding: 6px 8px; text-align: left; vertical-align: top; }
  th { background: #f0f2f5; }
  img { max-width: 100%; }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
  @media (max-width: 800px) { .two { grid-template-columns: 1fr; } }
  .button { background: #2f6db3; color: white; border: 0; border-radius: 5px; padding: 9px 16px; font-size: 15px; cursor: pointer; text-decoration: none; display: inline-block; }
  .muted { color: #666; font-size: 14px; }
  .error { background: #fdecea; color: #8b1a1a; padding: 10px 14px; border-radius: 6px; }
  .scroll { overflow-x: auto; }
</style></head><body>
<header><h1>Library Suspension Letter Analyzer</h1>
<p>Why are patrons suspended from public libraries, and which libraries suspend the most?</p></header>
<main>

<section>
  <h2>Analyze letters</h2>
  <form action="/analyze" method="post" enctype="multipart/form-data">
    <p><input type="file" name="letters" multiple accept=".pdf,.txt,.zip">
       <button class="button" type="submit">Analyze uploaded letters</button></p>
    <p class="muted">PDF or TXT suspension letters, or a ZIP of many (up to {{ max_mb }} MB).
       Each letter's library is read from the letter itself (its letterhead), so files can have
       any name. Letters that name no known library fall back to their file or folder name.</p>
  </form>
  <form action="/sample" method="post"><button class="button" type="submit">Analyze the {{ sample_count }} sample letters</button></form>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
</section>

{% if stats %}
<section>
  <h2>Overview</h2>
  <div class="cards">{% for label, value in stats.overview.items() %}<div class="card"><b>{{ value }}</b>{{ label }}</div>{% endfor %}</div>
  <p class="muted">Each letter is counted once, under its most serious reason, using the Severe / Serious / Minor
  tiers in keywords.py. Only the incident description is searched for libraries with a known letter layout.
  <a href="/download/{{ run_id }}.csv">Download the full results (CSV, one row per letter)</a></p>
</section>

<section>
  <h2>Which libraries suspend the most?</h2>
  <img src="{{ images.library }}" alt="Bar chart of letters per library">
  <div class="scroll">{{ stats.by_library.to_html(index_names=False)|safe }}</div>
</section>

{% if images.reason %}
<section>
  <h2>Why are patrons suspended? (most serious reason per letter)</h2>
  <div class="two">
    <div><img src="{{ images.reason }}" alt="Bar chart of most serious reasons"></div>
    <div><img src="{{ images.tier }}" alt="Bar chart of letters per severity tier">
         {{ stats.by_reason.to_html(index=False)|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.behaviors %}
<section>
  <h2>Every reason mentioned (a letter can mention several)</h2>
  <p class="muted">One letter often describes several behaviors (for example, intoxication and threats).
  This counts every reason with a keyword in the incident description; the chart above counts only each letter's most serious one.</p>
  <img src="{{ images.behaviors }}" alt="Bar chart of behaviors mentioned">
</section>
{% endif %}

{% if stats.crosstab is not none and stats.crosstab|length %}
<section>
  <h2>Reasons by library</h2>
  <div class="scroll">{{ stats.crosstab.to_html(index_names=False)|safe }}</div>
</section>
{% endif %}

{% if images.words %}
<section>
  <h2>Most frequently used words in incident descriptions</h2>
  <div class="two">
    <div><img src="{{ images.words }}" alt="Bar chart of most frequent words"></div>
    <div><h3>Most frequent two-word phrases</h3>
      {{ stats.phrases.rename("times used").to_frame().to_html()|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.month %}
<section>
  <h2>Letters per month</h2>
  <img src="{{ images.month }}" alt="Line chart of letters per month">
</section>
{% endif %}

{% if stats.review|length %}
<section>
  <h2>Letters to read by hand ({{ stats.review|length }})</h2>
  <p class="muted">These letters had no keyword matches, or their text could not be read. Keyword
  matching can miss behaviors that keywords.py doesn't list.</p>
  <div class="scroll">{{ stats.review.fillna("").to_html(index=False)|safe }}</div>
</section>
{% endif %}
{% endif %}
</main></body></html>"""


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
    return render_template_string(PAGE, max_mb=MAX_UPLOAD_MB, sample_count=sample_count(), **values)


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


@app.errorhandler(413)
def too_big(_error):
    """Shown when an upload is bigger than MAX_UPLOAD_MB."""
    return page(error=f"That upload is over {MAX_UPLOAD_MB} MB. Try fewer files at a time."), 413


if __name__ == "__main__":
    # Port 5050, because macOS uses port 5000 for AirPlay
    app.run(host="127.0.0.1", port=5050, debug=False)
