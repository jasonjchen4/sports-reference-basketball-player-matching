"""Rank possible split college careers for manual review. No network or external packages."""
import argparse
import csv
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

SQL = Path(__file__).with_name('candidates.sql').read_text()
CLASSES = {'FR': 1, 'SO': 2, 'JR': 3, 'SR': 4}
ALIASES = {'samuel': 'sam', 'christopher': 'chris', 'jennifer': 'jen'}


def name(pid):
    base = re.sub(r'-[0-9]+$', '', pid.casefold())
    first, _, last = base.partition('-')
    clean = lambda s: re.sub(r'[\W_]', '', s)
    first = clean(first)
    return ALIASES.get(first, first), clean(last)


def edits(a, b):
    """Levenshtein distance, retaining only the previous row."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        nxt = [i]
        for j, y in enumerate(b, 1):
            nxt.append(min(nxt[-1]+1, row[j]+1, row[j-1]+(x != y)))
        row = nxt
    return row[-1]


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = [(r['person_id'].strip(), int(r['year_id']), r['school_id'].strip(),
                 r['class'].strip().upper(), int(r['g'] or 0)) for r in csv.DictReader(f)]
    if not rows or any(not p or not s or not name(p)[1] for p, _, s, _, _ in rows):
        raise ValueError('Expected nonempty player IDs, name slugs and schools.')
    return sorted(set(rows))


def candidates(rows):
    db = sqlite3.connect(':memory:')
    try:
        db.create_function('first_name', 1, lambda p: name(p)[0])
        db.create_function('last_name', 1, lambda p: name(p)[1])
        db.create_function('edits', 2, edits)
        db.execute('CREATE TABLE players(person_id TEXT, year_id INTEGER, school_id TEXT, cls TEXT, g INTEGER)')
        db.executemany('INSERT INTO players VALUES(?,?,?,?,?)', rows)
        db.execute('CREATE INDEX history ON players(person_id,school_id)')
        return db.execute(SQL).fetchall()
    finally:
        db.close()


def score(left, right):
    """Heuristic points, not probabilities. Preserve evidence even for poor matches."""
    a, b = sorted((left, right), key=lambda h: h[0][1])
    p, end, school, cls, _ = a[-1]
    q, start, dest, nxt, _ = b[0]
    first, last = name(p)
    other, surname = name(q)
    reasons = {}
    if (first, last) == (other, surname):
        reasons['same normalized name'] = 5
    elif edits(first, other) + edits(last, surname) == 1:
        reasons['one edit'] = 4
    elif first == other:
        reasons['same first name'] = 2
    else:
        reasons['same surname and initial'] = 1
    if school == dest:
        reasons['same school at boundary'] = 3
    gap = start - end
    if gap > 0:
        reasons['next season' if gap == 1 else 'gap'] = 2 if gap == 1 else 1
        if cls in CLASSES and nxt in CLASSES:
            step = CLASSES[nxt] - CLASSES[cls]
            if step < 0 or step > gap:
                reasons['class conflict'] = -6
            else:
                reasons['class progression' if step else 'repeated class'] = 2 if step else 1
    else:
        conflict = any(x[1] == y[1] and x[2] != y[2] and min(x[4], y[4]) >= 10
                       for x in a for y in b)
        reasons['10+ games at different schools in same year' if conflict else 'overlapping timelines'] = -9 if conflict else -4
    total = sum(reasons.values())
    return total, 'review' if total >= 7 else 'low', '; '.join(f'{k} {v:+}' for k,v in reasons.items())


def histories(rows):
    result = defaultdict(list)
    for r in sorted(rows):
        result[r[0]].append(r)
    return result


def rank(rows):
    h = histories(rows)
    result = [(p,q,*score(h[p],h[q])) for p,q in candidates(rows)]
    return sorted(result, key=lambda r: (-r[2], r[0], r[1]))


def evaluate(rows, change=False):
    # Each test changes only one career. Re-run the entire search to test blocking too.
    for pid, career in histories(rows).items():
        years = sorted({r[1] for r in career})
        for year in years[1:]:
            fake = re.sub(r'-\d+$', '', pid) + '-999999'
            if change:
                fake = pid.split("-")[0] + "-syntheticname-999999"
            assert all(r[0] != fake for r in rows)
            trial = [(fake if p == pid and y >= year else p,y,s,c,g) for p,y,s,c,g in rows]
            hits = [r for r in rank(trial) if fake in r[:2] and r[3] == 'review']
            yield pid, year, any(pid in r[:2] for r in hits), len(hits)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file')
    args = parser.parse_args()
    rows = read(args.csv_file)
    ranked = rank(rows)
    trials = list(evaluate(rows))
    changed = list(evaluate(rows, True))
    print("Synthetic surname change retrieval:", sum(r[2] for r in changed), "of", len(changed))
    count = len(histories(rows))
    print(f'{len(rows)} rows, {count} IDs, {count*(count-1)//2} possible pairs')
    print(f'{len(ranked)} candidates, {sum(r[3]=="review" for r in ranked)} for review')
    print(f'Synthetic split retrieval: {sum(r[2] for r in trials)}/{len(trials)}')
    print(f'Splits with extra review candidates: {sum(r[3]>1 for r in trials)}')
    for filename, header, data in [
        ('pairs.csv', ['id_a','id_b','score','priority','evidence'],ranked),
        ('surname_trials.csv',['original','split_year','recovered','review_count'],changed),
        ('trials.csv',['original','split_year','recovered','review_count'],trials)]:
        with open(filename,'w',newline='',encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(data)


if __name__ == '__main__':
    run()
