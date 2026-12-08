"""
test_app.py: tests for the suspension letter analysis and the web app.

Run them from this folder with:   python -m pytest -v
They use the 66 mock letters in suspension_letters/ as test data.
"""
import io
import json
import os
import tempfile
import time
import zipfile

import pytest

# Keep the tests' archive out of the project folder (set before app is imported)
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="letter-archive-test-")

import app
import archive
import count_reasons as cr
import pages

SAMPLE = app.SAMPLE_FOLDER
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
def empty_archive(tmp_path, monkeypatch):
    """Every test starts with an empty archive of its own, and a known admin password."""
    archive.setup(tmp_path)
    app.BOARD_CHARTS.clear()
    app.FAILED_LOGINS.clear()
    monkeypatch.setattr(app, "ADMIN_PASSWORD", PASSWORD)


def txt_letters(count, patron="Jordan Q. Patron"):
    """`count` made-up TXT letters (not sample letters, so they get archived). Each file
    name and letter names a patron, to check that the name never reaches the Board."""
    acts = ["threatened to punch a staff member", "was intoxicated and yelling at staff",
            "stole a laptop from the desk", "was smoking in the restroom", "pushed another patron down",
            "brought a knife into the building", "was sleeping in the stacks", "yelled profanity at a librarian"]
    return [(io.BytesIO(f"Aurora Public Library\nTo: {patron}, jordan@example.com, 303-555-0100\n"
                        f"Description of incident:\nOn March {i + 1}, 2025 {patron} {acts[i % len(acts)]}.\n"
                        f"Issued by: Staff".encode()), f"Ban letter for {patron} {i}.txt")
            for i in range(count)]


def upload(client, letters):
    return client.post("/analyze", data={"letters": letters}, content_type="multipart/form-data")


def run_id_of(html):
    return html.split('name="run_id" value="')[1].split('"')[0]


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
    """All 66 sample letters are found, and every one has a layout in TEMPLATES,
    so only its incident description is searched (none set aside)."""
    assert len(sample_rows) == 66
    assert all("what happened" in row for row in sample_rows)
    assert {row["library"] for row in sample_rows} <= set(cr.TEMPLATES)


def test_template_wording_is_not_counted(sample_rows):
    """Standard wording like "returning ... during the suspension period" is outside the
    incident description, so it no longer counts as "returning while suspended" in every letter."""
    flagged = [row for row in sample_rows if "returning while suspended" in row]
    assert len(flagged) < 10


def test_known_letter_gets_the_right_reason(sample_rows):
    """Letter p26: a patron punched and cracked a computer monitor."""
    row = next(r for r in sample_rows if r["file"] == "aurora_notice_p26_2025-10-23.pdf")
    assert row["most serious reason"] == "Property Damage (Severe)"


def test_mock_arapahoe_letters_use_second_layout(sample_rows):
    """Arapahoe has two layouts; the 2026 mock notices match the second one."""
    arapahoe = [r for r in sample_rows if r["library"] == "arapahoe"]
    assert len(arapahoe) == 4
    assert all(r["what happened"].startswith("on ") for r in arapahoe)


def test_food_letters_are_flagged_for_review(sample_rows):
    """keywords.py has no food/drink group, so these letters go to the review list."""
    unmatched = {r["file"] for r in sample_rows if r.get("note") == "no keywords matched"}
    assert unmatched == {"aurora_notice_p07_2025-10-29.pdf", "longmont_notice_01_2026-01-29.pdf"}


@pytest.mark.parametrize("name, library", [
    ("denver_notice_01_2025-11-20.pdf", "denver"),
    ("Mulit - mock/JCPL_notice_02.pdf", "jcpl"),       # capitals don't matter
    ("Arapahoe/letter_001.pdf", "arapahoe"),          # file name isn't a library: use the folder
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
    ("ARAPAHOE LIBRARIES ... Sheridan Library ... Englewood, CO 80112", "arapahoe"),
    ("Boulder Public Library District | 1001 Arapahoe Ave.", "boulder"),  # street name isn't a library
    ("Dear patron, you were rude.", "unknown"),
])
def test_find_library(text, library):
    assert cr.find_library(text) == library


# ---------------------------------------------------------------- statistics

def test_statistics_add_up(sample_rows):
    df = app.to_dataframe(sample_rows)
    stats = app.statistics(df)
    assert stats["overview"]["Letters uploaded"] == 66
    assert stats["overview"]["Libraries"] == 12
    # Aurora has the most letters in the sample (30)
    assert stats["by_library"].index[0] == "Aurora"
    assert stats["by_library"]["letters"].sum() == 66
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
    assert b"Analyze the 66 sample letters" in response.data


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
    """A file named for a patron, like the real Arapahoe "Ban Letter for ..." files,
    is credited to the library named inside the letter, not to the patron."""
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
    """The app is meant for hundreds of letters: upload the 66 samples five times
    over (330 letters) in one ZIP and check it finishes in reasonable time."""
    files = {}
    for copy in range(5):
        for pdf in SAMPLE.rglob("*.pdf"):
            files[f"batch{copy}/{pdf.parent.name}/{copy}_{pdf.name}"] = pdf.read_bytes()
    started = time.time()
    response = client.post("/analyze", data={"letters": (zip_of(files), "many.zip")},
                           content_type="multipart/form-data")
    seconds = time.time() - started
    assert response.status_code == 200
    assert "<b>330</b>Letters uploaded" in response.get_data(as_text=True)
    assert seconds < 60
    print(f"\n330 letters analyzed in {seconds:.1f} seconds")


# ---------------------------------------------------------------- showing the code

def test_code_is_shown_on_the_page(client):
    """The "How it works" tab lists every Python file with its code."""
    html = client.get("/how").get_data(as_text=True)
    assert 'id="how"' in html
    for name in ("count_reasons.py", "keywords.py", "app.py", "archive.py", "pages.py", "test_app.py"):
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
    for library in cr.TEMPLATES:  # the 12 libraries in the sample letters
        assert app.library_label(library).split()[0].lower() in contacts, library
    assert all(x["url"].startswith("https://") for x in pages.COLORADO_CONTACTS)


# ---------------------------------------------------------------- the private archive

def test_uploads_are_archived_once(client):
    html = upload(client, txt_letters(6)).get_data(as_text=True)
    assert "6 new files were added to the private archive" in html
    assert archive.totals()["files"] == 6
    html = upload(client, txt_letters(6)).get_data(as_text=True)  # the same files again
    assert "0 new files were added" in html
    assert archive.totals()["files"] == 6


def test_sample_letters_are_never_archived(client):
    client.post("/sample")
    denver = next((SAMPLE / "denver").glob("*.pdf")).read_bytes()
    upload(client, [(io.BytesIO(denver), "denver.pdf")])
    assert archive.totals()["files"] == 0


def test_admin_pages_are_private(client):
    upload(client, txt_letters(6))
    sha = archive.admin_letters()[0]["sha256"]
    for address in ("/admin/letters.zip", "/admin/letters.csv", f"/admin/letter/{sha}"):
        assert client.get(address).status_code == 302  # sent to the login form
    assert client.post(f"/admin/letter/{sha}/delete").status_code == 302
    assert "Jordan" not in client.get("/admin").get_data(as_text=True)  # login form only
    assert client.post("/admin/login", data={"password": "wrong"}).status_code == 401


def test_admin_login_and_downloads(client):
    upload(client, txt_letters(6))
    assert client.post("/admin/login", data={"password": PASSWORD}).status_code == 303
    html = client.get("/admin").get_data(as_text=True)
    assert "Ban letter for Jordan Q. Patron 0.txt" in html  # the admin sees everything
    names = zipfile.ZipFile(io.BytesIO(client.get("/admin/letters.zip").data)).namelist()
    assert len(names) == 6 and all(n.startswith("Aurora/") for n in names)
    assert "stole a laptop" in client.get("/admin/letters.csv").get_data(as_text=True)
    sha = archive.admin_letters()[0]["sha256"]
    assert client.post(f"/admin/letter/{sha}/delete").status_code == 303
    assert archive.totals()["files"] == 5


def test_too_many_wrong_passwords(client):
    for _ in range(app.LOGIN_TRIES):
        assert client.post("/admin/login", data={"password": "wrong"}).status_code == 401
    # even the right password is refused for a while after that
    assert client.post("/admin/login", data={"password": PASSWORD}).status_code == 429


def test_admin_is_off_without_a_password(client, monkeypatch):
    monkeypatch.setattr(app, "ADMIN_PASSWORD", "")
    assert b"turned off" in client.get("/admin").data
    assert client.post("/admin/login", data={"password": ""}).status_code == 401


# ---------------------------------------------------------------- the public board

def test_public_summary_is_counts_only(sample_rows):
    summary = app.public_summary(app.to_dataframe(sample_rows))
    assert set(summary) == {"letters", "counted", "libraries", "reasons", "tier_of", "tiers",
                            "mentioned", "months", "first_month", "last_month"}
    # every name in it comes from the project's fixed lists, never from a letter
    known_libraries = {app.library_label(x) for x in list(cr.LIBRARY_NAMES) + ["unknown"]}
    assert set(summary["libraries"]) <= known_libraries
    assert set(summary["reasons"]) | set(summary["mentioned"]) <= set(app.CATEGORY_OF.values())
    assert set(summary["tiers"]) == set(app.TIERS)
    assert sum(summary["libraries"].values()) == summary["letters"] == 66


def test_board_post_has_no_personal_details(client):
    html = upload(client, txt_letters(8)).get_data(as_text=True)
    response = client.post("/board/post", data={
        "run_id": run_id_of(html), "title": "Aurora letters, call 303-555-0100 or me@example.com",
        "place": "Aurora", "author": "Researcher https://example.com"})
    assert response.status_code == 303
    board = client.get("/board").get_data(as_text=True)
    assert "Aurora letters, call" in board
    for private in ("Jordan", "Patron", "Ban letter", "jordan@example.com", "me@example.com",
                    "303-555-0100", "example.com", "stole a laptop", "March 1, 2025"):
        assert private not in board, private
    stored = archive.posts()[0]
    assert "months" not in stored["summary"]  # only the first and last month are posted
    assert "Jordan" not in json.dumps(stored)


def test_posting_rules(client):
    # the sample letters can't be posted
    assert "can't be posted" in client.post("/sample").get_data(as_text=True)
    # too few letters to post
    html = upload(client, txt_letters(3)).get_data(as_text=True)
    assert 'name="run_id"' not in html and "At least 5 letters" in html
    # a collection can be posted once
    run = run_id_of(upload(client, txt_letters(6)).get_data(as_text=True))
    assert client.post("/board/post", data={"run_id": run, "title": "First"}).status_code == 303
    assert client.post("/board/post", data={"run_id": run, "title": "Again"}).status_code == 409
    assert client.post("/board/post", data={"run_id": "gone", "title": "x"}).status_code == 404
    run = run_id_of(upload(client, txt_letters(7)).get_data(as_text=True))
    assert client.post("/board/post", data={"run_id": run, "title": "   "}).status_code == 400


def test_board_charts_everything_uploaded(client):
    board = client.get("/board").get_data(as_text=True)
    assert "preview made from the 66" in board  # nothing uploaded yet
    assert "Example post: the 66 sample letters" in board
    upload(client, txt_letters(8))
    board = client.get("/board").get_data(as_text=True)
    assert "preview made from" not in board
    assert "<b>8</b>letters" in board and "data:image/png" in board


@pytest.mark.parametrize("typed, cleaned", [
    ("Denver letters 2024-2025", "Denver letters 2024-2025"),
    ("call (303) 555-0100 now", "call now"),
    ("me@example.com wrote this", "wrote this"),
    ("see https://example.com/x and www.example.org", "see and"),
    ("card 21234567890", "card"),
])
def test_clean_text(typed, cleaned):
    assert archive.clean_text(typed, 90) == cleaned
