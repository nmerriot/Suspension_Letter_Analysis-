# Library Suspension Letter Analyzer

This Python tool reads public library suspension and ban letters (PDF or TXT) and counts
the reasons patrons were suspended. It sorts each letter by keyword matching into 30 behavior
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
- **Censored words:** Words written with asterisks (f***) are still caught.
- **Set-asides:** Scanned or unreadable files, and letters that don't match the template,
  are marked for manual review instead of being silently skipped.

## Web app
`app.py` is a web page for analyzing letters in bulk. Upload PDF or TXT letters, or a ZIP of
hundreds, or analyze the 66 sample letters. The report shows:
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
- **Board:** charts of every letter uploaded so far, and results people chose to post.
- **How it works:** each step, and the code of every Python file.

## The archive, the Board and the admin pages
Every uploaded letter is saved to a private archive (`archive.py`): the files themselves
and an SQLite database, both in the `data/` folder (or `DATA_DIR`). A file is stored once,
by its SHA-256 fingerprint, so uploading the same letters twice doesn't count them twice.
The 66 sample letters are never archived.

The public only ever sees counts. After an upload, the report offers to post the results
to the Board: letters per library, per reason and per severity tier, and the first and last
month. Library and reason names come from the project's fixed lists, never from a letter's
own words. File names, letter text, flagged words and exact dates are left out, a post needs
at least 5 letters, and the title is cleaned of email addresses, phone numbers and links.

The administrator can open everything at `/admin`: every letter, its original file name and
incident description, and downloads of all letters (ZIP) and all results (CSV), plus delete
buttons for letters and posts. Set the password with the `ADMIN_PASSWORD` environment
variable; without one, the admin pages are off. `data/` is in `.gitignore`, so real letters
are never committed.

## Usage
On a Mac, use `python3` and `pip3` if `python` and `pip` aren't found.
1. Install the dependencies: `pip install -r requirements.txt`
2. Start the web app with `python app.py`, then open http://127.0.0.1:5050
3. Or, without the web app: put each library's letters in its own folder,
   `suspension_letters/<library_name>/`, and run `python count_reasons.py`.
   It prints counts for each library and saves `results.csv`.
4. Run the tests with `python -m pytest -v`.

## Run it online
`render.yaml` sets the app up for [Render](https://render.com):
1. Sign up at render.com with your GitHub account, and let Render see this repository.
2. Choose **New + > Blueprint**, pick this repository, and click **Apply**.
3. When the build finishes, Render shows the site's address (`https://....onrender.com`).
4. The admin password is on the service's **Environment** page (`ADMIN_PASSWORD`). Render
   made a random one; you can replace it with your own.

On the free plan the site sleeps after 15 minutes without visitors, so the first visit after
that takes about a minute to load. **The free plan also erases the archive and the Board's
posts** whenever the site restarts, redeploys or goes to sleep, because free services can't
keep files. To keep them, switch the service to a paid instance with a persistent disk: the
steps are in the comments in `render.yaml`. Anyone with the address can upload letters, so
only upload letters that were obtained lawfully, such as through a public records request.

To try the admin pages on your own computer:
`ADMIN_PASSWORD=choose-one python app.py`, then open http://127.0.0.1:5050/admin

## Files
- `app.py`: the web app (Flask, pandas, Matplotlib), the Board and the admin pages
- `archive.py`: the private archive of uploaded letters and the Board's posts (SQLite)
- `pages.py`: the HTML pages, and the facts and sources on the information tabs
- `render.yaml`: settings for hosting the app on Render
- `count_reasons.py`: reads letters and finds the reasons in each one
- `keywords.py`: the behavior groups, their keywords and severity tiers
- `test_app.py`: tests, run on the sample letters
- `suspension_letters/`: 66 mock letters from 12 Colorado library systems (fictional incidents)
- `sample_results.csv`: the analysis of the sample letters, one row per letter

## Limitations
Keyword matching can't understand meaning. "You did not threaten anyone" still counts as a
threat. Spot-check a sample of letters in `results.csv` before reporting the numbers.
Behaviors with no keyword group are missed: two sample letters about eating at the public
computers matched nothing and are listed for review. A library without an entry in `TEMPLATES`
has its whole letter searched, so its standard wording can inflate its counts.
