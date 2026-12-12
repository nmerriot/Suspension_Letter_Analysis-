"""
test_app.py: tests for the suspension letter analysis and the web app.

Run them from this folder with:   python -m pytest -v
They use the mock letters in suspension_letters/ as test data.
"""
import io
import json
import os
import sqlite3
import tempfile
import time
import zipfile

import pytest

# Keep the tests' totals out of the project folder (set before app is imported)
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="letter-findings-test-")

import app
import count_reasons as cr
import findings
import pages

SAMPLE = app.SAMPLE_FOLDER
SAMPLE_LETTERS = 62    # mock letters in suspension_letters/
SAMPLE_LIBRARIES = 11  # one folder per library
PASSWORD = "test-password"


@pytest.fixture(scope="module")
def sample_rows():
    """Analyze the sample letters once and share the rows between tests."""
    return cr.analyze_folder(SAMPLE)


@pytest.fixture
def client():
    """A test browser for the Flask app."""
    return app.app.test_client()


@pytest.fixture(autouse=True)
def empty_totals(tmp_path, monkeypatch):
    """Every test starts with empty Community Findings of its own, and a known admin password."""
    findings.setup(tmp_path)
    app.FINDINGS_CHARTS.clear()
    app.FAILED_LOGINS.clear()
    app.RECENT_ACTIONS.clear()
    monkeypatch.setattr(app, "ADMIN_PASSWORD", PASSWORD)


def txt_letters(count, patron="Jordan Q. Patron"):
    """`count` made-up TXT letters (not sample letters, so they are counted). Each file
    name and letter names a patron, to check that the name is never kept or shown."""
    acts = ["threatened to punch a staff member", "was intoxicated and yelling at staff",
            "stole a laptop from the desk", "was smoking in the restroom", "pushed another patron down",
            "brought a knife into the building", "was sleeping in the stacks", "yelled profanity at a librarian"]
    return [(io.BytesIO(f"Aurora Public Library\nTo: {patron}, jordan@example.com, 303-555-0100\n"
                        f"Description of incident:\nOn March {i + 1}, 2025 {patron} {acts[i % len(acts)]}.\n"
                        f"Issued by: Staff".encode()), f"Ban letter for {patron} {i}.txt")
            for i in range(count)]


def upload(client, letters, **fields):
    """Upload letters on the Analyze tab; `fields` are other form fields, like name and title."""
    return client.post("/analyze", data={"letters": letters, **fields}, content_type="multipart/form-data")


def run_id_of(html):
    return html.split('name="run_id" value="')[1].split('"')[0]


def arapahoe_letters(count):
    """`count` made-up TXT letters on Arapahoe Libraries letterhead, which the site skips."""
    return [(io.BytesIO(f"Arapahoe Libraries\nSmoky Hill Library\nOn May {i + 1}, 2026 a patron "
                        f"threatened staff.".encode()), f"notice_{i}.txt") for i in range(count)]


def everything_stored():
    """Every value in the Community Findings database, as one string."""
    with sqlite3.connect(findings.FOLDER / "findings.sqlite3") as db:
        return "\n".join(db.iterdump())


def zip_of(files):
    """Build a ZIP file in memory from {name inside the zip: bytes}."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------- the analysis

def test_every_sample_letter_is_read(sample_rows):
    """All the sample letters are found, and every one has a layout in TEMPLATES,
    so only its incident description is searched (none set aside)."""
    assert len(sample_rows) == len(app.sample_files()) == SAMPLE_LETTERS
    assert all("what happened" in row for row in sample_rows)
    assert {row["library"] for row in sample_rows} <= set(cr.TEMPLATES)
    assert app.sample_library_count() == SAMPLE_LIBRARIES


def test_template_wording_is_not_counted(sample_rows):
    """Standard wording like "returning ... during the suspension period" is outside the
    incident description, so it no longer counts as "returning while suspended" in every letter."""
    flagged = [row for row in sample_rows if "returning while suspended" in row]
    assert len(flagged) < 10


def test_known_letter_gets_the_right_reason(sample_rows):
    """Letter p26: a patron punched and cracked a computer monitor."""
    row = next(r for r in sample_rows if r["file"] == "aurora_notice_p26_2025-10-23.pdf")
    assert row["most serious reason"] == "Property Damage (Severe)"


def test_arapahoe_is_left_out(sample_rows, tmp_path):
    """Arapahoe Libraries is excluded: no sample letters, no letter layout, and a
    letter from it gives no rows at all, even when only its folder names it."""
    assert "arapahoe" in cr.EXCLUDED_LIBRARIES
    assert not (SAMPLE / "arapahoe").exists() and "arapahoe" not in cr.TEMPLATES
    assert not any(r["library"] == "arapahoe" for r in sample_rows)
    letter = tmp_path / "notice.txt"
    letter.write_text("ARAPAHOE LIBRARIES. Davies Library. The patron threatened staff.")
    assert cr.analyze_file(letter) == []
    letter.write_text("The patron threatened staff.")  # no library named: the folder decides
    assert cr.analyze_file(letter, fallback=app.library_from_name("Arapahoe/notice.txt")) == []


def test_food_letters_are_counted(sample_rows):
    """The two letters about eating at the computers now count under food/drink,
    so every sample letter has a reason."""
    food = {r["file"] for r in sample_rows if r.get("food/drink")}
    assert {"aurora_notice_p07_2025-10-29.pdf", "longmont_notice_01_2026-01-29.pdf"} <= food
    assert not [r for r in sample_rows if r.get("note") == "no keywords matched"]


@pytest.mark.parametrize("text, reason, found", [
    ("you threatened to stab a librarian", "threats", True),
    ("you did not threaten anyone, but you were yelling", "threats", False),
    ("staff never saw you smoking", "smoking/vaping", False),
    ("you were smoking in the restroom", "smoking/vaping", True),
])
def test_not_before_a_keyword(text, reason, found):
    """A keyword right after "not", "never" and similar words doesn't count."""
    assert (reason in cr.reasons_in(text)) == found


@pytest.mark.parametrize("name, library", [
    ("denver_notice_01_2025-11-20.pdf", "denver"),
    ("Mulit - mock/JCPL_notice_02.pdf", "jcpl"),       # capitals don't matter
    ("Denver/letter_001.pdf", "denver"),              # file name isn't a library: use the folder
    ("aurora - mock /notice.pdf", "aurora"),           # a word of the folder name
    ("Ban Letter for Pat (PITS 1234).pdf", "unknown"), # patron names are never taken as libraries
    ("letters/mystery.pdf", "unknown"),
])
def test_library_from_name(name, library):
    assert app.library_from_name(name) == library


def test_library_is_read_from_letter_text():
    """Every sample letter's library is found from its text alone, with no help
    from its folder or file name."""
    for pdf in SAMPLE.rglob("*.pdf"):
        assert cr.find_library(cr.get_text(pdf)) == pdf.parent.name, pdf.name


@pytest.mark.parametrize("text, library", [
    ("ARAPAHOE LIBRARIES ... Sheridan Library", "arapahoe"),  # recognized, so it can be skipped
    ("Boulder Public Library District | 1001 Arapahoe Ave.", "boulder"),  # street name isn't a library
    ("Dear patron, you were rude.", "unknown"),
])
def test_find_library(text, library):
    assert cr.find_library(text) == library


# ---------------------------------------------------------------- statistics

def test_statistics_add_up(sample_rows):
    df = app.to_dataframe(sample_rows)
    stats = app.statistics(df)
    assert stats["overview"]["Letters uploaded"] == SAMPLE_LETTERS
    assert stats["overview"]["Libraries"] == SAMPLE_LIBRARIES
    # Aurora has the most letters in the sample (30)
    assert stats["by_library"].index[0] == "Aurora"
    assert stats["by_library"]["letters"].sum() == SAMPLE_LETTERS
    # each counted letter has exactly one most serious reason
    assert stats["by_reason"]["letters"].sum() == stats["overview"]["Letters with a reason found"]
    assert stats["by_tier"].sum() == stats["overview"]["Letters with a reason found"]
    # common words and library names are left out of the word counts
    assert not set(stats["words"].index) & (app.STOPWORDS | set(cr.TEMPLATES))


def test_no_reason_is_repeated(sample_rows):
    """Each reason appears once in every table, ignoring capitals: "Inappropriate
    Activities" (listed under two tiers) is one row, and "every reason mentioned"
    uses the same reason names, not lowercase keyword groups like "threats"."""
    stats = app.statistics(app.to_dataframe(sample_rows))
    for names in (stats["by_reason"]["category"], stats["behaviors"].index,
                  stats["crosstab"].columns, stats["by_library"].index):
        lowered = [str(n).lower() for n in names]
        assert len(lowered) == len(set(lowered)), list(names)
    reasons = set(stats["by_reason"]["category"])
    assert set(stats["behaviors"].index) <= set(app.CATEGORY_OF.values())
    assert reasons <= set(stats["behaviors"].index)  # every most-serious reason was mentioned


def test_library_names_ignore_capitals():
    rows = [{"library": "Denver", "file": "a.pdf"}, {"library": "denver ", "file": "b.pdf"},
            {"library": "DENVER", "file": "c.pdf"}]
    df = app.to_dataframe(rows)
    assert df["library"].unique().tolist() == ["Denver"]


# ---------------------------------------------------------------- the web app

def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert f"Analyze the {SAMPLE_LETTERS} sample letters" in html
    assert f"Mock letters from {SAMPLE_LIBRARIES} Colorado library systems" in html


def test_sample_report(client):
    html = client.post("/sample").get_data(as_text=True)
    assert "Which libraries suspend the most?" in html
    assert "Why are patrons suspended?" in html
    assert html.count("data:image/png") >= 5  # the charts were drawn


def test_zip_upload_skips_junk(client):
    """A ZIP with folders, Mac system files, a non-letter and a path that tries to
    leave the folder: only the real letters are analyzed."""
    denver = next((SAMPLE / "denver").glob("*.pdf")).read_bytes()
    upload = zip_of({
        "suspension_letters/Mulit - mock/denver_notice_01.pdf": denver,
        "../../denver_notice_02.pdf": denver,
        "__MACOSX/._denver_notice_01.pdf": b"junk",
        "notes.docx": b"not a letter",
    })
    response = client.post("/analyze", data={"letters": (upload, "letters.zip")},
                           content_type="multipart/form-data")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<b>2</b>Letters uploaded" in html
    assert "Denver" in html


def test_upload_named_after_patron(client):
    """A file named for a patron, like "Ban Letter for ...", is credited to the
    library named inside the letter, not to the patron."""
    denver = next((SAMPLE / "denver").glob("*.pdf")).read_bytes()
    response = client.post("/analyze", data={"letters": (io.BytesIO(denver), "Ban Letter for Eloise.pdf")},
                           content_type="multipart/form-data")
    html = response.get_data(as_text=True)
    assert "Denver" in html and "Eloise" not in html.split("Which libraries")[1].split("</section>")[0]


def test_txt_upload_and_csv_download(client):
    letter = b"Aurora Public Library. Description of incident: You threatened to punch a staff member. Issued by: staff"
    response = client.post("/analyze", data={"letters": (io.BytesIO(letter), "aurora_test.txt")},
                           content_type="multipart/form-data")
    html = response.get_data(as_text=True)
    run_id = html.split("/download/")[1].split(".csv")[0]
    csv_text = client.get(f"/download/{run_id}.csv").get_data(as_text=True)
    assert "aurora_test.txt" in csv_text
    assert "Threats (Severe)" in csv_text


def test_bad_uploads(client):
    assert b"Choose one or more" in client.post("/analyze", data={}).data
    response = client.post("/analyze", data={"letters": (io.BytesIO(b"nope"), "broken.zip")},
                           content_type="multipart/form-data")
    assert b"damaged" in response.data
    assert client.get("/download/doesnotexist.csv").status_code == 404


def test_hundreds_of_letters(client):
    """The app is meant for hundreds of letters: upload the samples five times
    over (310 letters) in one ZIP and check it finishes in reasonable time."""
    files = {}
    for copy in range(5):
        for pdf in SAMPLE.rglob("*.pdf"):
            files[f"batch{copy}/{pdf.parent.name}/{copy}_{pdf.name}"] = pdf.read_bytes()
    started = time.time()
    response = client.post("/analyze", data={"letters": (zip_of(files), "many.zip")},
                           content_type="multipart/form-data")
    seconds = time.time() - started
    assert response.status_code == 200
    assert f"<b>{5 * SAMPLE_LETTERS}</b>Letters uploaded" in response.get_data(as_text=True)
    assert seconds < 60
    print(f"\n{5 * SAMPLE_LETTERS} letters analyzed in {seconds:.1f} seconds")


# ---------------------------------------------------------------- showing the code

def test_code_is_shown_on_the_page(client):
    """The "How it works" tab lists every Python file with its code."""
    html = client.get("/how").get_data(as_text=True)
    assert 'id="how"' in html
    for name in ("count_reasons.py", "keywords.py", "app.py", "findings.py", "pages.py", "test_app.py"):
        assert name in html
    assert "reasons_in" in html and "most_serious" in html  # the code itself, highlighted


def test_source_route_only_serves_project_files(client):
    response = client.get("/source/count_reasons.py")
    assert response.status_code == 200
    assert "def what_happened" in response.get_data(as_text=True)
    assert client.get("/source/requirements.txt").status_code == 404
    assert client.get("/source/..%2Fapp.py").status_code == 404


# ---------------------------------------------------------------- the tabs

def test_every_tab_loads(client):
    for _, address, label, _ in pages.NAV:
        response = client.get(address)
        assert response.status_code == 200, address
        assert label in response.get_data(as_text=True)


def test_why_page_counts_match_its_list(client):
    html = client.get("/why").get_data(as_text=True)
    killed = sum(e["killed"] for e in pages.INCIDENTS)
    staff = sum(e["staff_killed"] for e in pages.INCIDENTS)
    assert f"<b>{killed}</b>" in html and f"<b>{staff} of {killed}</b>" in html
    assert all(e["sources"] for e in pages.INCIDENTS)  # every incident has a source
    assert "Clovis-Carver" in html and "Amber Clark" in html


def test_records_page_covers_every_sample_library(client):
    html = client.get("/records").get_data(as_text=True)
    assert "Colorado Open Records Act" in html and "24-90-119" in html
    contacts = " ".join(x["library"].lower() for x in pages.COLORADO_CONTACTS)
    for library in cr.TEMPLATES:  # the libraries in the sample letters
        assert app.library_label(library).split()[0].lower() in contacts, library
    assert all(x["url"].startswith("https://") for x in pages.COLORADO_CONTACTS)
    assert "Arapahoe Librar" not in html and "arapahoelibraries" not in html  # left out


# ---------------------------------------------------------------- Community Findings totals

def test_uploads_are_counted_once(client):
    html = upload(client, txt_letters(6)).get_data(as_text=True)
    assert "6\n  letters were added to the" in html and "The uploaded files have been deleted." in html
    assert findings.totals()["letters"] == 6 and findings.totals()["libraries"] == {"Aurora": 6}
    html = upload(client, txt_letters(6)).get_data(as_text=True)  # the same files again
    assert "Nothing new was added" in html and "6 were already counted" in html
    assert findings.totals()["letters"] == 6 and findings.totals()["uploads"] == 1


def test_letters_are_not_kept(client):
    """After an upload, the data folder holds only the totals database, and nothing
    in it comes from a letter: no names, contact details, file names or text."""
    upload(client, txt_letters(6))
    # (findings.sqlite3-wal and -shm are SQLite's working files for the same database)
    assert {f.name.split("-")[0] for f in findings.FOLDER.iterdir()} == {"findings.sqlite3"}
    stored = everything_stored()
    assert "Aurora" in stored  # the counts are there
    for private in ("Jordan", "Patron", "Ban letter", "jordan@example.com", "303-555-0100",
                    "laptop", "threatened", "March", "2025-03-01"):
        assert private not in stored, private


def test_sample_letters_are_never_counted(client):
    client.post("/sample")
    denver = next((SAMPLE / "denver").glob("*.pdf")).read_bytes()
    html = upload(client, [(io.BytesIO(denver), "denver.pdf")]).get_data(as_text=True)
    assert "is a sample letter" in html
    assert findings.totals()["letters"] == 0


def test_arapahoe_uploads_are_skipped(client):
    """Arapahoe letters in an upload are skipped: not in the report, the totals,
    the CSV or even the fingerprints. The other letters are counted as usual."""
    html = upload(client, arapahoe_letters(3) + txt_letters(6)).get_data(as_text=True)
    assert "3 files were skipped: this site leaves out letters from Arapahoe Libraries" in html
    assert "<b>6</b>Letters uploaded" in html
    csv_text = client.get(f"/download/{html.split('/download/')[1].split('.csv')[0]}.csv").get_data(as_text=True)
    assert "arapahoe" not in csv_text.lower() and "notice_0.txt" not in csv_text
    assert findings.totals()["letters"] == 6
    assert "rapahoe" not in everything_stored()
    with sqlite3.connect(findings.FOLDER / "findings.sqlite3") as db:
        assert db.execute("SELECT COUNT(*) FROM counted_files").fetchone()[0] == 6
    # an upload of only Arapahoe letters gives an explanation, not a report
    html = upload(client, arapahoe_letters(1)).get_data(as_text=True)
    assert "1 file was skipped" in html and "Overview" not in html
    assert findings.totals()["letters"] == 6


def test_admin_pages_are_private(client):
    upload(client, txt_letters(6))
    assert client.post("/admin/start-over").status_code == 302  # sent to the login form
    assert client.post("/admin/post/1/delete").status_code == 302
    assert findings.totals()["letters"] == 6
    assert "letters counted" not in client.get("/admin").get_data(as_text=True)  # login form only
    assert client.post("/admin/login", data={"password": "wrong"}).status_code == 401
    for gone in ("/admin/letters.zip", "/admin/letters.csv"):  # no letters are kept to download
        assert client.get(gone).status_code == 404


def test_admin_sees_totals_and_can_start_over(client):
    upload(client, txt_letters(6))
    client.get("/findings")  # adds the example finding
    assert client.post("/admin/login", data={"password": PASSWORD}).status_code == 303
    html = client.get("/admin").get_data(as_text=True)
    assert "<b>6</b>letters counted" in html and "<b>1</b>upload<" in html
    assert "Jordan" not in html and "laptop" not in html  # even the admin sees counts only
    assert client.post("/admin/start-over").status_code == 303
    assert findings.totals()["letters"] == 0
    assert findings.has_example()  # shared findings stay
    # once the totals start over, the same letters can be counted again
    assert "6\n  letters were added" in upload(client, txt_letters(6)).get_data(as_text=True)


def test_too_many_wrong_passwords(client):
    for _ in range(app.LOGIN_TRIES):
        assert client.post("/admin/login", data={"password": "wrong"}).status_code == 401
    # even the right password is refused for a while after that
    assert client.post("/admin/login", data={"password": PASSWORD}).status_code == 429


def test_admin_is_off_without_a_password(client, monkeypatch):
    monkeypatch.setattr(app, "ADMIN_PASSWORD", "")
    assert b"turned off" in client.get("/admin").data
    assert client.post("/admin/login", data={"password": ""}).status_code == 401


# ---------------------------------------------------------------- shared findings

def test_public_summary_is_counts_only(sample_rows):
    summary = app.public_summary(app.to_dataframe(sample_rows))
    assert set(summary) == {"letters", "counted", "libraries", "reasons", "tier_of", "tiers",
                            "mentioned", "months", "first_month", "last_month",
                            "library_reasons", "library_tiers"}
    # every name in it comes from the project's fixed lists, never from a letter
    known_libraries = {app.library_label(x) for x in list(cr.LIBRARY_NAMES) + ["unknown"]}
    assert set(summary["libraries"]) <= known_libraries
    assert set(summary["reasons"]) | set(summary["mentioned"]) <= set(app.CATEGORY_OF.values())
    assert set(summary["tiers"]) == set(app.TIERS)
    assert sum(summary["libraries"].values()) == summary["letters"] == SAMPLE_LETTERS
    # the per-library pairs are made of those same fixed names
    for pair in summary["library_reasons"]:
        library, reason = pair.split("|")
        assert library in known_libraries and reason in set(app.CATEGORY_OF.values())
    assert {pair.split("|")[1] for pair in summary["library_tiers"]} <= set(app.TIERS)


def test_shared_finding_has_no_personal_details(client):
    html = upload(client, txt_letters(8)).get_data(as_text=True)
    response = client.post("/findings/share", data={
        "run_id": run_id_of(html), "title": "Aurora letters, call 303-555-0100 or me@example.com",
        "place": "Aurora", "author": "Researcher https://example.com"})
    assert response.status_code == 303
    page = client.get("/findings").get_data(as_text=True)
    assert "Aurora letters, call" in page
    for private in ("Jordan", "Patron", "Ban letter", "jordan@example.com", "me@example.com",
                    "303-555-0100", "example.com", "stole a laptop", "March 1, 2025"):
        assert private not in page, private
    stored = next(p for p in findings.posts() if not p["example"])
    assert "months" not in stored["summary"]  # only the first and last month are shared
    assert "Jordan" not in json.dumps(stored)


def test_sharing_rules(client):
    # the sample letters can't be shared
    assert "can't be shared" in client.post("/sample").get_data(as_text=True)
    # too few letters to share
    html = upload(client, txt_letters(3)).get_data(as_text=True)
    assert 'name="run_id"' not in html and "At least 5 letters" in html
    # a collection can be shared once
    run = run_id_of(upload(client, txt_letters(6)).get_data(as_text=True))
    assert client.post("/findings/share", data={"run_id": run, "title": "First"}).status_code == 303
    assert client.post("/findings/share", data={"run_id": run, "title": "Again"}).status_code == 409
    assert client.post("/findings/share", data={"run_id": "gone", "title": "x"}).status_code == 404
    run = run_id_of(upload(client, txt_letters(7)).get_data(as_text=True))
    assert client.post("/findings/share", data={"run_id": run, "title": "   "}).status_code == 400


def test_findings_total_everything_uploaded(client):
    page = client.get("/findings").get_data(as_text=True)
    assert f"preview made from the\n  {SAMPLE_LETTERS} made-up sample letters" in page  # nothing uploaded yet
    assert f"Example: the {SAMPLE_LETTERS} sample letters" in page
    assert f"{SAMPLE_LIBRARIES} Colorado library systems" in page
    upload(client, txt_letters(8))
    page = client.get("/findings").get_data(as_text=True)
    assert "preview made from" not in page
    assert "<b>8</b>letters" in page and "data:image/png" in page
    upload(client, txt_letters(5, patron="Sam Other"))  # different letters add to the totals
    assert "<b>13</b>letters" in client.get("/findings").get_data(as_text=True)


def test_old_board_address_moves_to_findings(client):
    response = client.get("/board")
    assert response.status_code == 301 and response.headers["Location"].endswith("/findings")


@pytest.mark.parametrize("typed, cleaned", [
    ("Denver letters 2024-2025", "Denver letters 2024-2025"),
    ("call (303) 555-0100 now", "call now"),
    ("me@example.com wrote this", "wrote this"),
    ("see https://example.com/x and www.example.org", "see and"),
    ("card 21234567890", "card"),
])
def test_clean_text(typed, cleaned):
    assert findings.clean_text(typed, 90) == cleaned


# ---------------------------------------------------------------- Community Board and progress

def test_board_shows_who_added_what(client):
    """Each upload that adds letters goes on the Community Board with the uploader's name and title."""
    upload(client, txt_letters(3), name="Sam R.", title="Aurora letters from a CORA request")
    html = client.get("/findings").get_data(as_text=True)
    assert "Community Board" in html and "Sam R." in html
    assert "added 3 letters" in html and "Aurora letters from a CORA request" in html
    assert "Aurora (3)" in html
    assert "Jordan" not in html  # the patron named in the letters never appears


def test_board_name_is_optional_and_cleaned(client):
    upload(client, txt_letters(2))
    upload(client, txt_letters(2, patron="Casey Patron"), name="sam@example.com Sam 303-555-0100")
    board = findings.contributions()
    assert [b["name"] for b in board] == ["Sam", "Anonymous"]  # newest first; email and phone removed
    assert findings.contributor_count() == 2


def test_name_is_remembered(client):
    upload(client, txt_letters(1), name="Robin")
    assert 'value="Robin"' in client.get("/").get_data(as_text=True)


def test_repeat_upload_adds_nothing_to_board(client):
    upload(client, txt_letters(2), name="Sam")
    upload(client, txt_letters(2), name="Sam")  # the same files again
    assert len(findings.contributions()) == 1


def test_progress_toward_every_colorado_library(client):
    """The progress bar counts each library system with letters, out of the goal."""
    html = client.get("/").get_data(as_text=True)
    assert f"0</span> <span class=\"muted\">of {app.colorado_libraries.GOAL}" in html
    pueblo = [(io.BytesIO(b"Pueblo City-County Library District\nOn May 1, 2026 a patron threatened staff."),
               "letter.txt")]
    upload(client, txt_letters(1) + pueblo)
    p = app.progress()
    assert p["reached"] == 2 and p["names"] == ["Aurora", "Pueblo City-County Library District"]
    assert "Pueblo City-County Library District" in client.get("/findings").get_data(as_text=True)


def test_admin_can_remove_board_entries(client):
    upload(client, txt_letters(2), name="Spam Name")
    client.post("/admin/login", data={"password": PASSWORD})
    number = findings.contributions()[0]["id"]
    client.post(f"/admin/board/{number}/delete")
    assert findings.contributions() == [] and findings.totals()["letters"] == 2  # totals are kept


def test_tab_icon(client):
    """Every page links the logo as the browser tab's icon, and the icon is served."""
    assert 'rel="icon"' in client.get("/").get_data(as_text=True)
    svg = client.get("/favicon.svg")
    assert svg.status_code == 200 and svg.mimetype == "image/svg+xml" and b"<svg" in svg.data
    for address in ("/favicon.png", "/favicon.ico"):
        png = client.get(address)
        assert png.status_code == 200 and png.data.startswith(b"\x89PNG")


# ---------------------------------------------------------------- spam limits, comparison, request tracker

def test_blocked_words_are_left_out(client):
    upload(client, txt_letters(1), name="shit poster", title="Bitcoin casino")
    entry = findings.contributions()[0]
    assert entry["name"] == "Anonymous" and entry["title"] == ""


def test_too_many_uploads_in_an_hour(client, monkeypatch):
    monkeypatch.setattr(app, "UPLOADS_PER_HOUR", 2)
    assert upload(client, txt_letters(1)).status_code == 200
    assert upload(client, txt_letters(1, patron="B")).status_code == 200
    response = upload(client, txt_letters(1, patron="C"))
    assert response.status_code == 429 and "try again later" in response.get_data(as_text=True)


def test_library_comparison(client):
    pueblo = [(io.BytesIO(f"Pueblo City-County Library District\nOn May {i + 1}, 2026 a patron "
                          f"threatened staff.".encode()), f"p{i}.txt") for i in range(2)]
    upload(client, txt_letters(8) + pueblo)
    rows = {r["library"]: r for r in app.library_comparison(findings.totals())}
    assert rows["Pueblo City-County Library District"]["top_reason"] == "Threats"
    assert rows["Pueblo City-County Library District"]["severe_share"] == 100
    assert rows["Aurora"]["letters"] == 8 and 0 < rows["Aurora"]["severe_share"] < 100
    assert "Compare libraries" in client.get("/findings").get_data(as_text=True)


def test_request_tracker(client):
    client.post("/records/track", data={"name": "Robin", "library": "Pikes Peak Library District", "status": "planning"})
    client.post("/records/track", data={"name": "Robin", "library": "Pikes Peak Library District", "status": "requested"})
    assert [(r["name"], r["library"], r["status"]) for r in findings.requests()] == [
        ("Robin", "Pikes Peak Library District", "requested")]  # the update replaced the first line
    assert "requested letters from Pikes Peak Library District" in client.get("/findings").get_data(as_text=True)
    assert "Pikes Peak Library District" in client.get("/records").get_data(as_text=True)
    bad = client.post("/records/track", data={"library": "Not A Library", "status": "planning"})
    assert bad.status_code == 400 and len(findings.requests()) == 1
    assert "Arapahoe Libraries" not in app.ALL_LIBRARIES  # excluded libraries can't be chosen


def test_admin_sees_unknown_letters_and_requests(client):
    upload(client, [(io.BytesIO(b"Some Library\nOn May 1, 2026 a patron threatened staff."), "x.txt")])
    client.post("/records/track", data={"library": "Denver", "status": "planning"})
    client.post("/admin/login", data={"password": PASSWORD})
    html = client.get("/admin").get_data(as_text=True)
    assert "came from a library the" in html and "Request tracker" in html
    client.post(f"/admin/request/{findings.requests()[0]['id']}/delete")
    assert findings.requests() == []
