"""
build_static.py: save a read-only copy of the website in docs/, for GitHub Pages.

GitHub Pages can show web pages but can't run Python, so this script runs the
Flask app (app.py) on the 62 sample letters, saves each page as an HTML file,
and points the links between pages at those files. The copy shows everything a
visitor sees after "Analyze the 62 sample letters": the report, its charts, and
every tab, including the code on the How it works tab. Uploading letters, the
Community Board and the request tracker need the real app, so in the copy their
buttons explain that instead.

Run it from this folder after changing the site:   python build_static.py
then commit the docs/ folder. GitHub Pages serves it at
https://nmerriot.github.io/Suspension_Letter_Analysis-/
"""
import os
import re
import shutil
import tempfile
from pathlib import Path

# Use an empty, temporary data folder, so the copy holds no real uploads
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="static-copy-")

import app  # noqa: E402  (imported after DATA_DIR is set)

HERE = Path(__file__).parent
OUT = HERE / "docs"
GITHUB = "https://github.com/nmerriot/Suspension_Letter_Analysis-"

# Each page of the copy: (file name, how to get it from the app)
PAGES = {
    "index.html": ("POST", "/sample"),   # the start page, with the sample letters' report
    "why.html": ("GET", "/why"),
    "records.html": ("GET", "/records"),
    "findings.html": ("GET", "/findings"),
    "how.html": ("GET", "/how"),
}

# Where each of the app's addresses goes in the copy
LINKS = {"/": "index.html", "/why": "why.html", "/records": "records.html",
         "/findings": "findings.html", "/how": "how.html", "/admin": GITHUB,
         "/favicon.svg": "favicon.svg", "/favicon.png": "favicon.png"}

BANNER = """
<div style="background:#20795a;color:#fff;padding:9px 16px;text-align:center;font-size:14px">
  Read-only copy of the website, showing the report on the 62 sample letters.
  Uploading letters and the community features need the full app:
  see <a style="color:#fff;font-weight:700" href="{github}">the code on GitHub</a> to run it.
</div>"""

# In the copy, the sample button shows the report; every other form explains the limit
FORMS = """
<script>
document.addEventListener("submit", function (event) {
  event.preventDefault();
  if (event.target.getAttribute("action") === "/sample") { location.href = "index.html#report"; return; }
  alert("This is a read-only copy of the website, so it can't take uploads or save anything. "
        + "The full app runs on your own computer: see START HERE.txt in the project.");
});
</script>"""


def fix_links(html):
    """Point the app's own addresses at the saved files (or at GitHub)."""
    def replace(match):
        attribute, path, anchor = match.group(1), match.group(2), match.group(3) or ""
        if path.startswith("/source/"):  # a Python file's plain text: show it on GitHub
            return f'{attribute}="{GITHUB}/blob/main/{path[len("/source/"):]}"'
        if path.startswith("/download/"):  # the report's CSV: the sample results file
            return f'{attribute}="sample_results.csv"'
        return f'{attribute}="{LINKS.get(path, path)}{anchor}"'
    return re.sub(r'(href)="(/[^"#]*)(#[^"]*)?"', replace, html)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    client = app.app.test_client()
    for name, (method, address) in PAGES.items():
        response = client.post(address) if method == "POST" else client.get(address)
        assert response.status_code == 200, (address, response.status_code)
        html = fix_links(response.get_data(as_text=True))
        html = html.replace("<body>", "<body>" + BANNER.format(github=GITHUB), 1)
        html = html.replace("</body>", FORMS + "</body>", 1)
        (OUT / name).write_text(html, encoding="utf-8")
    (OUT / "favicon.svg").write_text(app.FAVICON_SVG, encoding="utf-8")
    shutil.copy(HERE / "favicon.png", OUT / "favicon.png")
    shutil.copy(HERE / "sample_results.csv", OUT / "sample_results.csv")
    (OUT / ".nojekyll").write_text("")  # serve the files as they are
    print(f"Saved {len(PAGES)} pages to {OUT}")


if __name__ == "__main__":
    main()
