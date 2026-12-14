# Library Suspension Letter Analyzer

> **Course project:** This pilot project was prepared for **LIS-S 509: Python for Information Professionals**, part of the Master of Library and Information Science (MLIS) degree at **Indiana University Indianapolis**.

This Python tool reads public library suspension and ban letters (PDF or TXT) and counts
the reasons patrons were suspended. It sorts each letter by keyword matching into 31 behavior
groups based on the Arapahoe Library District Patron Code of Conduct, such as threats,
weapons, theft, verbal abuse, intoxication and sleeping. Each letter is then counted once,
under its most serious reason, using the policy's Severe, Serious and Minor tiers. The script
prints counts for each library and saves a `results.csv` with one row per letter. Each row
shows the letter's most serious reason, every reason it matched, and the flagged words with
the text around them, so you can check the results by hand.

## How it works
- **Template trimming:** For libraries listed in `TEMPLATES`, only the part of the letter
  that describes the incident is searched. Standard wording that appears in every letter
  (like "safe" or "trespassing") doesn't inflate the counts. One PDF can hold many letters.
- **Flexible keywords:** In `keywords.py`, `threat*` matches any ending (threat, threatened,
  threatening), and a standalone `*` matches any one word (`lowered * pants`).
- **Context rules:** Some matches are skipped based on nearby words. "Threatened to punch"
  counts as a threat, not violence. "Punched the monitor" counts as property damage, not
  assault.
- **"Not" rule:** a keyword right after "not", "never", "didn't" and similar words
  (`NEGATIONS` in `keywords.py`) is skipped, so "you did not threaten anyone" isn't a threat.
- **Censored words:** Words written with asterisks (f***) are still caught.
- **Set-asides:** Scanned or unreadable files, and letters that don't match the template,
  are marked for manual review instead of being silently skipped.
- **Excluded libraries:** Letters from a library in `EXCLUDED_LIBRARIES` (in
  `count_reasons.py`) are skipped entirely: not analyzed, counted or kept. Arapahoe Libraries
  is excluded; its names stay in `LIBRARY_NAMES` only so its letters are recognized and skipped.

## Web app
`app.py` is a web page for analyzing letters in bulk. Upload PDF or TXT letters, or a ZIP of
hundreds, or analyze the 62 sample letters. The report shows:
- which libraries have the most suspension letters, and each library's most common reason
- the most serious reason per letter, and letters per severity tier
- every behavior mentioned, since one letter often describes several
- a library-by-reason table
- the most frequently used words and two-word phrases in the incident descriptions
- letters per month, when file names carry dates
- letters to read by hand, with a CSV download of the full results

The results are handled with pandas and the charts are drawn with Matplotlib. Each letter's
library is read from the letter itself: the first library name in it, usually the letterhead
(`LIBRARY_NAMES` in `count_reasons.py`). So files can have any name, such as a patron's name.
Only a letter that names no known library falls back to its file or folder name. Library
names and reasons ignore capital letters, and each reason appears once in the report.

The site has five tabs:
- **Analyze letters:** upload letters and get the report above.
- **Why it matters:** shootings at U.S. libraries (1999 to 2026, with sources), why library
  workers are the first responders, and why suspension records are worth collecting. Adapted
  from the supplemental brief *Serious Security Risks in Libraries*.
- **Get the records:** how to request suspension letters under the Colorado Open Records Act
  (CORA) and other states' public records laws, a request template that fills itself in, and
  who handles requests for each Colorado library in the sample.
- **Community Findings:** a progress bar toward the goal of letters from every public library
  system in Colorado, the Community Board of who uploaded what, running totals and charts of
  every letter uploaded so far, and results people chose to share. (The old `/board` address
  sends visitors here.)
- **How it works:** each step, and the code of every Python file.

## Progress bar and Community Board
- **Progress bar:** the goal is suspension letters from every public library system in
  Colorado. The bar shows how many different library systems have had letters uploaded, out of
  `GOAL` in `colorado_libraries.py` (110, the number of public libraries in the Colorado State
  Library's 2025 annual report). A letter counts toward a library only if the analysis
  recognizes the library's name. `colorado_libraries.py` lists about 55 more Colorado systems
  beyond the 11 in the sample. The list isn't complete yet; add a library there to have its
  letters recognized.
- **Community Board:** when uploading, a person can give a name or nickname and a title (both
  optional; no account needed). Each upload that adds new letters goes on the board: who,
  the title, when, how many letters and which libraries. The name is remembered for that
  person's next upload. Email addresses, phone numbers and links are taken out of names and
  titles. The letters themselves are never shown; they are deleted after the analysis.
- **Compare libraries:** for each library with letters, its most common reason and the share
  of its letters for Severe behavior.
- **Request tracker** (Get the records tab): anyone can add "planning", "request sent" or
  "letters received" for a library, so two people don't request the same letters. Requests in
  progress also show on Community Findings.
- **Spam limits:** each visitor can upload (or update the tracker) `UPLOADS_PER_HOUR` times an
  hour (30). Names and titles with a word from `BLOCKED_WORDS` in `findings.py` are left blank,
  and the administrator can remove board and tracker entries.
- **Many users at once:** the database runs in SQLite's WAL mode, so visitors can read the
  totals while an upload is being saved. Uploads are added one at a time, so no letter is
  counted twice. The board lists the newest 100 uploads (`BOARD_SIZE` in `app.py`).

## Community Findings and the admin page
Uploaded letters are not kept. Each upload is analyzed in a temporary folder that is deleted
as soon as the analysis ends. Only counts are added to the running totals (`findings.py`, an
SQLite database in the `data/` folder or `DATA_DIR`): letters per library, per reason, per
severity tier and per month. To avoid counting the same letter twice, the site remembers
each file's SHA-256 fingerprint, a code that can't be turned back into the letter. The sample
letters are never counted. The report itself stays in the server's memory only so its CSV
download and Share form work, until newer reports replace it or the site restarts.

After an upload, the report also offers to share the results as a finding of their own:
letters per library, per reason and per severity tier, and the first and last month.
Library and reason names come from the project's fixed lists, never from a letter's own
words. File names, letter text, flagged words and exact dates are left out, a shared finding
needs at least 5 letters, and the title is cleaned of email addresses, phone numbers and links.

The administrator's page, `/admin`, shows the totals, the Community Board and the shared
findings, the request tracker, and how many letters came from a library the site doesn't
recognize (add those libraries to `colorado_libraries.py`). There, the administrator can remove
an upload from the board or a line from the tracker (its letters stay in the
totals), take down a shared finding, or start the totals and the board over (after test uploads,
for example). There are no letters to see or download, because none are kept. Set the password with
the `ADMIN_PASSWORD` environment variable; without one, the admin page is off. `data/` is in
`.gitignore`, so the totals are never committed.

## Usage
On a Mac, use `python3` and `pip3` if `python` and `pip` aren't found.
1. Install the dependencies: `pip install -r requirements.txt`
2. Start the web app with `python app.py`, then open http://127.0.0.1:5050
3. Or, without the web app: put each library's letters in its own folder,
   `suspension_letters/<library_name>/`, and run `python count_reasons.py`.
   It prints counts for each library and saves `results.csv`.
4. Run the tests with `python -m pytest -v`.

## View it online (read-only)
A read-only copy of the website, showing the report on the 62 sample letters and every tab,
is at https://nmerriot.github.io/Suspension_Letter_Analysis-/ (GitHub Pages, from the `docs/`
folder). It can't take uploads. After changing the site, run `python build_static.py` and
commit `docs/` to update it.

## Run it online
`render.yaml` sets the app up for [Render](https://render.com):
1. Sign up at render.com with your GitHub account, and let Render see this repository.
2. Choose **New + > Blueprint**, pick this repository, and click **Apply**.
3. When the build finishes, Render shows the site's address (`https://....onrender.com`).
4. The admin password is on the service's **Environment** page (`ADMIN_PASSWORD`). Render
   made a random one; you can replace it with your own.

On the free plan the site sleeps after 15 minutes without visitors, so the first visit after
that takes about a minute to load. **The free plan also erases the Community Findings totals
and shared findings** whenever the site restarts, redeploys or goes to sleep, because free
services can't keep files. To keep them, switch the service to a paid instance with a persistent disk: the
steps are in the comments in `render.yaml`. Anyone with the address can upload letters, so
only upload letters that were obtained lawfully, such as through a public records request.

To try the admin page on your own computer:
`ADMIN_PASSWORD=choose-one python app.py`, then open http://127.0.0.1:5050/admin

## Files
- `app.py`: the web app (Flask, pandas, Matplotlib), Community Findings and the admin page
- `findings.py`: the running totals, the Community Board and shared findings (SQLite); no letters are kept
- `build_static.py`: saves the read-only copy of the website in `docs/` for GitHub Pages
- `colorado_libraries.py`: the progress bar's goal, and more Colorado library systems to recognize
- `pages.py`: the HTML pages, and the facts and sources on the information tabs
- `render.yaml`: settings for hosting the app on Render
- `count_reasons.py`: reads letters and finds the reasons in each one
- `keywords.py`: the behavior groups, their keywords and severity tiers
- `test_app.py`: tests, run on the sample letters
- `suspension_letters/`: 62 mock letters from 11 Colorado library systems (fictional incidents)
- `sample_results.csv`: the analysis of the sample letters, one row per letter

## Limitations
Keyword matching can't understand meaning. A keyword right after "not", "never" and similar
words is skipped ("you did not threaten anyone"), but other ways of saying something didn't
happen can still be counted. Spot-check a sample of letters in `results.csv` before reporting
the numbers. Behaviors with no keyword group are missed and listed for review. A library without an entry in `TEMPLATES`
has its whole letter searched, so its standard wording can inflate its counts.

## AI use disclosure
**Tool:** Claude (model Claude Opus 5.5, made by Anthropic), used through Claude Code, an AI
coding assistant that can read, write and run code on the author's computer, from December 8 to
December 12, 2026. Every commit it helped with is marked "Co-Authored-By: Claude" in this
repository's history (17 of the first 20 commits), so each change can be traced.

**The author's part.** The author chose the problem from their work on a public library safety
team and set the project's goals and scope. They wrote the first version of the keyword-counting
script, the keyword list built from the Arapahoe Library District Patron Code of Conduct, and the
first README (November 8 to December 6, before any AI-credited commit). They asked for each later
feature, made the design decisions (what the site should do, keeping only counts to protect patron
privacy, which libraries to include, how it should look), and reviewed and approved the changes.

**What the AI did:**
- **Program code:** reorganized and renamed the scripts; wrote the Flask website (`app.py`,
  `pages.py`, `findings.py`), including the pandas statistics, the Matplotlib charts, the
  information tabs, Community Findings and the admin page; added reading each letter's library
  from its letterhead.
- **Later features:** the progress bar, the Community Board, the records-request tracker, the
  library comparison table, the upload limits and blocked words, the food and drink keyword group,
  the rule that skips a keyword after "not" or "never", the browser tab icon, and
  `build_static.py`, which makes the read-only copy of the website.
- **Library list:** wrote `colorado_libraries.py`. Its list of about 55 more Colorado library
  systems came from the AI's general knowledge and has not been checked against the official
  State Library list. The goal of 110 libraries came from the AI's web search of Colorado State
  Library sources.
- **Testing:** wrote the automated tests in `test_app.py`, ran them after every change, and found
  and fixed bugs, including one that the privacy tests caught before it was published.
- **Sample data:** created the 62 mock suspension letters (fictional incidents) and ran the program
  on them to produce `sample_results.csv`.
- **Design:** drew the logo and the library illustration (as SVG code) and made the requested color
  changes.
- **Writing:** wrote this README, `START HERE.txt` and the testing and results document, and drafted
  the text of the website's information tabs. At the author's request it drafted the course
  reflection report from the author's discussion posts and the project's history; the final version
  is the author's responsibility.
- **Project setup:** organized the project folders, removed duplicate letter files, made the GitHub
  commits, set up the website on GitHub Pages, and assembled the course submission.

**How the work was checked.** Every change was run against the automated tests and the 62 sample
letters before it was kept, and the commit history shows exactly what changed in each step.
