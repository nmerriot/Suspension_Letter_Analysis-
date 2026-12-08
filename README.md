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

## Usage
On a Mac, use `python3` and `pip3` if `python` and `pip` aren't found.
1. Install the dependencies: `pip install -r requirements.txt`
2. Start the web app with `python app.py`, then open http://127.0.0.1:5050
3. Or, without the web app: put each library's letters in its own folder,
   `suspension_letters/<library_name>/`, and run `python count_reasons.py`.
   It prints counts for each library and saves `results.csv`.
4. Run the tests with `python -m pytest -v`.

## Run it online
`render.yaml` sets the app up for [Render](https://render.com), which can host it for free:
1. Sign up at render.com with your GitHub account, and let Render see this repository.
2. Choose **New + > Blueprint**, pick this repository, and click **Apply**.
3. When the build finishes, Render shows the site's address (`https://....onrender.com`).

On the free plan the site sleeps after 15 minutes without visitors, so the first visit after
that takes about a minute to load. Anyone with the address can upload letters, so don't
upload real patron letters to the online site.

The page's **How it works** section shows each step and the code of every Python file.

## Files
- `app.py`: the web app (Flask, pandas, Matplotlib)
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
