"""
count_reasons.py: count the reasons given in library suspension letters.

Put each library's letters (PDF or TXT files) in a folder named for that library,
then run:   python count_reasons.py

    suspension_letters/
        denver/       letter_001.pdf, letter_002.pdf, ...
        jcpl/         all_letters.pdf   (one file of many letters is fine once
                                         the library has an entry in TEMPLATES)

Each letter counts once, under the most serious reason it matches (the order
is the SEVERITY list in keywords.py). The script prints those counts, library
by library, and saves results.csv with one row per letter: its most serious
reason, plus every reason it matched, so you can check the choice. The
reasons and their keywords are in keywords.py, which must sit next to this file.
Letters from a library in EXCLUDED_LIBRARIES are skipped and never counted.
Needs pypdf. Install it once with:   pip install pypdf
"""
import csv
import logging
import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

from keywords import KEYWORDS, SEVERITY, NOT_IF_BEFORE, NOT_IF_AFTER, NEGATIONS  # see keywords.py
import colorado_libraries  # more Colorado library systems, and the site's goal

# Stop early if a keyword group is missing from SEVERITY, or listed twice
ranked = [group for _, _, groups in SEVERITY for group in groups]
for group in KEYWORDS:
    if ranked.count(group) != 1:
        raise SystemExit(f'"{group}" must appear exactly once in SEVERITY in keywords.py')

logging.getLogger("pypdf").setLevel(logging.ERROR)  # hide harmless warnings about oddly built PDFs

# ============================== SETTINGS ==============================

LETTERS_FOLDER = Path("suspension_letters")  # holds one folder per library
RESULTS_FILE = Path("results.csv")
CONTEXT_WORDS = 5  # how many words to show before and after each flagged word in the CSV

# For each library: one or more letter layouts. Each layout is the wording its
# letters have just BEFORE the description of what happened, then a list of
# wording that can come just AFTER it (copy both from letters). Only the text in
# between is searched, so template words like "safe" and "trespassing" aren't
# counted in every letter. The description stops at whichever closing wording
# comes first. Layouts are tried in order and the first that fits is used. Each
# name must match a library's folder name (or the start of its file names in the
# web app). A library left out of this list has each whole file searched as a
# single letter.
TEMPLATES = {
    "anythink": [("Summary of Incident", ["Terms of Suspension"])],
    "aurora": [("Description of incident:", ["Issued by:"])],
    "bemis": [("Incident Summary", ["During this suspension period", "APPEAL AND"])],
    "boulder": [("INCIDENT DETAILS", ["Returning to any restricted", "HOW TO APPEAL"])],
    "denver": [("NARRATIVE REPORT OF INCIDENT", ["Notice: Entering", "MANDATORY REINSTATEMENT"])],
    "douglas": [("Description of Incident", ["Enforcement Action"])],
    "englewood": [("INCIDENT SUMMARY", ["NOTICE OF EFFECTIVE DATE"])],
    "jcpl": [("INCIDENT DESCRIPTION", ["SUSPENSION TERMS"])],
    "longmont": [("INCIDENT DETAILS", ["TRESPASS & EXTENSION WARNING"])],
    "louisville": [("SUMMARY OF INCIDENT", ["NEXT STEPS"])],
    "westminster": [("INCIDENT REPORT", ["SCOPE:"])],
}

# How each library names itself in its letters (letterhead, signature, branch
# names). find_library() reads a letter's text and picks the library whose name
# appears FIRST, since the letterhead is at the top. Use full names, not one
# word: "englewood" alone would also match other libraries' addresses in Englewood, CO.
LIBRARY_NAMES = {
    "anythink": ["anythink", "rangeview library district"],
    # Arapahoe is listed only so its letters are recognized and skipped (see EXCLUDED_LIBRARIES)
    "arapahoe": ["arapahoe library district", "arapahoe libraries",
                 "castlewood library", "davies library", "eloise may library", "kelver library",
                 "koelbel library", "sheridan library", "smoky hill library", "southglenn library"],
    "aurora": ["aurora public library", "city of aurora"],
    "bemis": ["bemis public library"],
    "boulder": ["boulder public library"],
    "denver": ["denver public library"],
    "douglas": ["douglas county libraries"],
    "englewood": ["englewood public library", "city of englewood"],
    "jcpl": ["jefferson county public library"],
    "longmont": ["longmont public library", "city of longmont"],
    "louisville": ["louisville public library"],
    "westminster": ["city of westminster", "westminster public library"],
}
# Add the other Colorado library systems listed in colorado_libraries.py
LIBRARY_NAMES.update({library: names for library, (_, names) in colorado_libraries.LIBRARIES.items()})
# Libraries left out of the analysis: their letters are skipped, so nothing from
# them is counted, kept or shown. They stay in LIBRARY_NAMES so their letters are
# recognized (and not counted as "unknown").
EXCLUDED_LIBRARIES = {"arapahoe"}

NAME_PATTERNS = {library: re.compile("|".join(r"\b" + re.escape(name) + r"\b" for name in names))
                 for library, names in LIBRARY_NAMES.items()}


def find_library(text, fallback="unknown"):
    """Return the library whose name appears first in a letter's text, or
    `fallback` if no library in LIBRARY_NAMES is named."""
    text = clean(text)
    first = {}  # library -> where its name first appears
    for library, names in NAME_PATTERNS.items():
        match = names.search(text)
        if match:
            first[library] = match.start()
    return min(first, key=first.get) if first else fallback

# ======================================================================


def get_text(file):
    """Return all the text in a PDF or TXT file."""
    if file.suffix.lower() == ".txt":
        return file.read_text(encoding="utf-8", errors="replace")
    reader = PdfReader(file)
    return " ".join(page.extract_text() for page in reader.pages)


def clean(text):
    """Lowercase the text, straighten curly apostrophes, and join the lines back up."""
    text = text.lower().replace("’", "'")
    return " ".join(text.split())


CENSORED = re.compile(r"\w+(?:\*+\w*)+")  # a word with asterisks in it, like f*** or b****


def mark_censored(text):
    """Add "(censored)" after each word written with asterisks. In keywords.py a *
    means "any ending", so keywords.py lists the word "censored" to catch these."""
    return CENSORED.sub(r"\g<0> (censored)", text)  # \g<0> is the word that matched


def what_happened(text, library):
    """Return the description of what happened from each letter in one file.
    None stands for a letter that doesn't match the library's template wording."""
    if library not in TEMPLATES:
        return [text]
    for start, endings in TEMPLATES[library]:  # try each layout until one fits
        letters = clean(text).split(clean(start))[1:]  # one piece per letter, so bundled files work too
        if letters:
            break
    else:  # no layout's opening wording is in this file
        return [None]
    descriptions = []
    for letter in letters:
        # where each closing wording starts in this letter (-1 means it isn't there)
        spots = [letter.find(clean(end)) for end in endings]
        spots = [spot for spot in spots if spot != -1]
        # keep the text before the first closing wording, or None if none is there
        descriptions.append(letter[:min(spots)] if spots else None)
    return descriptions


def pattern(keyword):
    """Turn a keyword from keywords.py into a regular expression."""
    parts = []
    for word in clean(keyword).split():
        if word == "*":
            parts.append(r"[\w'-]+")  # a * on its own: any one word
        else:
            parts.append(re.escape(word).replace(r"\*", r"\w*"))  # a * after letters: any ending
    # \b marks the edge of a word, so "hit" can't match inside "white" or "hitch"
    return r"\b" + " ".join(parts) + r"\b"


# Build every pattern once, up front, instead of again for each letter
PATTERNS = {reason: [re.compile(pattern(k)) for k in keywords]
            for reason, keywords in KEYWORDS.items()}


def in_context(description, start, end):
    """Return the flagged words in [brackets] with the words around them."""
    # Split on spaces only, so punctuation stays attached the way it was in the letter.
    # The +1 covers the piece touching the flagged word (a space, or punctuation like a comma).
    before = " ".join(description[:start].split(" ")[-(CONTEXT_WORDS + 1):])
    after = " ".join(description[end:].split(" ")[:CONTEXT_WORDS + 1])
    return before + "[" + description[start:end] + "]" + after


BLOCK_BEFORE = {group: [re.compile(pattern(w)) for w in words] for group, words in NOT_IF_BEFORE.items()}
BLOCK_AFTER = {group: [re.compile(pattern(w)) for w in words] for group, words in NOT_IF_AFTER.items()}
NEGATED = [re.compile(pattern(w)) for w in NEGATIONS]


def ignored(description, group, start, end):
    """True if a match should be skipped because of the context rules in keywords.py,
    like "threatened to [punch]" or "[punched] the computer monitor"."""
    # Only look inside the same clause: stop at a comma, period, semicolon, etc.
    before = re.split(r"[.,;:!?]", description[:start])[-1]
    after = re.split(r"[.,;:!?]", description[end:])[0]
    after = " ".join(after.split()[:3])     # up to 3 words after it
    just_before = " ".join(before.split()[-3:])  # the 3 words right before it, for NEGATIONS
    return (any(p.search(just_before) for p in NEGATED)
            or any(p.search(before) for p in BLOCK_BEFORE.get(group, []))
            or any(p.search(after) for p in BLOCK_AFTER.get(group, [])))


def reasons_in(description):
    """Return {reason: [each flagged word with the words around it]} for every
    reason with a keyword in the description, in the order they appear."""
    found = {}
    for reason, patterns in PATTERNS.items():
        spans = sorted({(m.start(), m.end()) for p in patterns for m in p.finditer(description)
                        if not ignored(description, reason, m.start(), m.end())},
                       key=lambda span: (span[0], -span[1]))  # by position, longest first
        hits, kept_end = [], -1
        for start, end in spans:
            if end <= kept_end:  # inside a longer match already shown ("despite this" in "despite this warning")
                continue
            hits.append(in_context(description, start, end))
            kept_end = end
        if hits:
            found[reason] = hits
    return found


def most_serious(found):
    """Return "category (tier)" for the most serious reason found, or None."""
    for category, tier, groups in SEVERITY:  # SEVERITY runs from most to least serious
        if any(group in found for group in groups):
            return f"{category} ({tier})"
    return None


CATEGORIES = list(dict.fromkeys(f"{c} ({t})" for c, t, _ in SEVERITY))  # in severity order
RESULT_COLUMNS = (["library", "file", "letter", "note", "most serious reason"]
                  + list(KEYWORDS) + ["what happened"])


def analyze_file(file, library=None, name=None, fallback="unknown"):
    """Analyze one PDF or TXT file and return one result row (a dict) per letter in it,
    or an empty list if the letter is from a library in EXCLUDED_LIBRARIES.

    file     -- path to the PDF or TXT file
    library  -- the library the letter came from; picks its layout in TEMPLATES.
                None means: read the library's name from the letter itself
    name     -- the file name to show in the results (defaults to the file's own name)
    fallback -- the library to use if library is None and the letter names none
    """
    try:
        text = mark_censored(clean(get_text(file)))
    except Exception as error:  # a damaged or locked file
        print(f"Couldn't open {file}: {error}")
        text = ""
    if library is None:
        library = find_library(text, fallback)
    if library in EXCLUDED_LIBRARIES:
        return []  # left out: nothing from this letter is counted or kept

    rows = []
    for number, description in enumerate(what_happened(text, library), start=1):
        row = {"library": library, "file": name or file.name, "letter": number}
        if not text:
            row["note"] = "set aside: no text (a scan, or a damaged file)"
        elif description is None:
            row["note"] = "set aside: template wording not found"
        else:
            row["what happened"] = description.strip()
            found = reasons_in(description)
            for reason, hits in found.items():
                row[reason] = " | ".join(hits)  # a | between each flagged spot
            if found:
                row["most serious reason"] = most_serious(found)  # one count per letter
            else:
                row["note"] = "no keywords matched"
        rows.append(row)
    return rows


def analyze_folder(folder=LETTERS_FOLDER):
    """Analyze every PDF and TXT file in each library's subfolder of `folder`.
    Returns the result rows for all letters, library by library."""
    rows = []
    for library_folder in sorted(Path(folder).iterdir()):
        if not library_folder.is_dir():
            continue
        if library_folder.name.strip().lower() in EXCLUDED_LIBRARIES:
            print(f"Skipping {library_folder.name}: that library is left out (EXCLUDED_LIBRARIES)")
            continue
        for file in sorted(library_folder.rglob("*")):  # rglob also looks inside subfolders
            if file.suffix.lower() in (".pdf", ".txt"):
                rows += analyze_file(file, library_folder.name.strip().lower(),  # "Denver" folder = "denver"
                                     str(file.relative_to(library_folder)))
    return rows


def tally(rows):
    """Count one library's rows: letters searched, each most serious reason,
    letters that matched nothing, and letters set aside to read by hand."""
    counts = Counter()
    for row in rows:
        if "what happened" not in row:
            counts["set aside to read"] += 1
            continue
        counts["letters searched"] += 1
        counts[row.get("most serious reason") or "matched nothing"] += 1
    return counts


def print_summary(rows):
    """Print each library's counts, each letter counted once under its most serious reason."""
    for library in dict.fromkeys(row["library"] for row in rows):  # each library once, in order
        counts = tally([row for row in rows if row["library"] == library])
        print(f"\n{library.upper()}  (each letter counted once, under its most serious reason)")
        if library not in TEMPLATES:
            print("  (not in TEMPLATES, so whole files were searched)")
        print(f"  {'letters searched':<45}{counts['letters searched']:>6}")
        for name in CATEGORIES + ["matched nothing", "set aside to read"]:
            print(f"  {name:<45}{counts[name]:>6}")


def save_csv(rows, path=RESULTS_FILE):
    """Save one row per letter to a CSV file that opens cleanly in Excel."""
    with open(path, "w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Analyze the letters in LETTERS_FOLDER, print the counts and save results.csv."""
    if not LETTERS_FOLDER.is_dir():
        raise SystemExit(f"Can't find the folder {LETTERS_FOLDER.resolve()}")
    rows = analyze_folder(LETTERS_FOLDER)
    if not rows:
        raise SystemExit(f"\nNo PDF or TXT files found in the library folders in {LETTERS_FOLDER.resolve()}")
    print_summary(rows)
    save_csv(rows)
    print(f"\nSaved one row per letter to {RESULTS_FILE.resolve()}")


# Run the analysis only when this file is run directly (python count_reasons.py),
# not when app.py imports its functions.
if __name__ == "__main__":
    main()
