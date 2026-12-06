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

## Usage
1. Install the dependency: `pip install pypdf`
2. Put each library's letters in its own folder: `suspension_letters/<library_name>/`
3. Keep `keywords.py` in the same folder as `count_reasons.py`, then run:
   `python count_reasons.py`

## Limitations
Keyword matching can't understand meaning. "You did not threaten anyone" still counts as a
threat. Spot-check a sample of letters in `results.csv` before reporting the numbers.
