# One player, two IDs?
A review queue for split college basketball careers. Python 3.10+ and SQLite via the standard library. No credentials, network access or third-party packages required.

## Reproduce
1. Download the [Sports Reference internship sample](https://docs.google.com/spreadsheets/d/1awsOjRDnGjFj48zjBiOJl8x89j9yDrXtZ_wBhhh9LBE/edit?gid=0) as CSV via File → Download. Save as players.csv alongside match.py. The employer's raw data is not bundled.
2. Run `python -m unittest -v` and then `python match.py players.csv` from this directory. On Windows, use py instead of python if necessary.
3. Inspect pairs.csv, trials.csv and surname_trials.csv. The script replaces these reports in the current folder. The accompanying results.md summarizes a run on the supplied sample.

## Method
The loader reads person_id, year_id, school_id, class and g. It removes exact duplicates on these fields and keeps all remaining season records. Name features are derived from the ID, leaving the original key intact. The first token is assumed to be a given name. Compound first names and unlisted nicknames can fail.

SQL generates plausible pairs via surname and initial, short edit distance, or shared first name and school history. Python uses the earlier career's final row and the later career's first row for progression and checks the full histories for overlapping game participation. Each pair carries a points breakdown. Seven points puts a pair in the review queue. This hand-set threshold and the 10-game overlap rule are heuristics. No records are merged. The sample is small enough for a self-join. At production scale I would index normalized name components, block candidate generation before computing string distances, and validate against independently labeled examples.

## What the tests measure
Split one existing ID after each possible season, one trial at a time. Give the later segment a fresh suffix, then rerun the full search. Repeat with an artificial new surname. Count a hit only when the correct pair reaches review. The tests assume source IDs are internally consistent. These trials share players and are not independent. They test retrieval of planted links, not precision on real cases. To estimate real precision and recall, have reviewers verify a held-out set of links and nonlinks, including pairs excluded before scoring.

Implementation and analysis developed with AI assistance.
