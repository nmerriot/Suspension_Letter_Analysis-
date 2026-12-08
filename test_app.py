"""
test_app.py: tests for the suspension letter analysis and the web app.

Run them from this folder with:   python -m pytest -v
They use the 66 mock letters in suspension_letters/ as test data.
"""
import io
import time
import zipfile

import pytest

import app
import count_reasons as cr

SAMPLE = app.SAMPLE_FOLDER


@pytest.fixture(scope="module")
def sample_rows():
    """Analyze the sample letters once and share the rows between tests."""
    return cr.analyze_folder(SAMPLE)


@pytest.fixture
def client():
    """A test browser for the Flask app."""
    return app.app.test_client()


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
    """The "How it works" section lists every Python file with its code."""
    html = client.get("/").get_data(as_text=True)
    assert 'id="how"' in html
    for name in ("count_reasons.py", "keywords.py", "app.py", "test_app.py"):
        assert name in html
    assert "reasons_in" in html and "most_serious" in html  # the code itself, highlighted


def test_source_route_only_serves_project_files(client):
    response = client.get("/source/count_reasons.py")
    assert response.status_code == 200
    assert "def what_happened" in response.get_data(as_text=True)
    assert client.get("/source/requirements.txt").status_code == 404
    assert client.get("/source/..%2Fapp.py").status_code == 404
