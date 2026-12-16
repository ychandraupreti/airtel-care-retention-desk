"""Part B tasks 1–2: build the database and demonstrate constraints."""
import csv
import sqlite3
from pathlib import Path

import pandas as pd

DATA = Path('data')
OUTPUT = Path('outputs')
SOURCES = {
    'plans': DATA / 'plans.csv',
    'subscribers': DATA / 'clean/subscribers.csv',
    'agents': DATA / 'agents.csv',
    'tickets': DATA / 'clean/tickets.csv',
    'monthly_usage': DATA / 'clean/monthly_usage.csv',
}


def insert(con, table, record):
    cols = ', '.join(record)
    placeholders = ', '.join('?' for _ in record)
    con.execute(f'INSERT INTO {table} ({cols}) VALUES ({placeholders})',
                tuple(record.values()))


def load(con, table, path):
    # Explicit database columns exclude Part A bookkeeping flags.
    columns = [row[1] for row in con.execute(f'PRAGMA table_info({table})')]
    with path.open(encoding='utf-8', newline='') as f:
        for raw in csv.DictReader(f):
            row = {col: raw[col] for col in columns if col in raw}
            for col in ('signup_date', 'cancellation_reason', 'resolution_hours'):
                if col in row and row[col] == '':
                    row[col] = None
            if table == 'subscribers':
                row['autopay'] = {'Yes': 1, 'No': 0}[row['autopay']]
            insert(con, table, row)


def test_constraints(con):
    con.row_factory = sqlite3.Row
    original = dict(con.execute("SELECT * FROM subscribers WHERE subscriber_id='S0001'").fetchone())
    candidate = dict(original, subscriber_id='S9998', phone='0000000000')
    ticket = dict(con.execute('SELECT * FROM tickets ORDER BY ticket_id LIMIT 1').fetchone())
    cases = [
        ('fk_unknown_plan', 'subscribers', dict(candidate, plan_id='P99')),
        ('pk_duplicate', 'subscribers', dict(candidate, subscriber_id='S0001')),
        ('unique_phone', 'subscribers', dict(candidate, phone=original['phone'])),
        ('not_null_name', 'subscribers', dict(candidate, name=None)),
        ('fk_unknown_subscriber', 'tickets', dict(ticket, ticket_id='T9999', subscriber_id='S9999')),
    ]
    results = []
    for name, table, record in cases:
        con.execute('SAVEPOINT constraint_test')
        try:
            insert(con, table, record)
            results.append((name, False, 'Insert unexpectedly succeeded'))
        except sqlite3.IntegrityError as exc:
            results.append((name, True, str(exc)))
        finally:
            con.execute('ROLLBACK TO constraint_test')
            con.execute('RELEASE constraint_test')
    defaults = {k: v for k, v in candidate.items() if k not in ('country', 'support_calls_30d')}
    con.execute('SAVEPOINT constraint_test')
    try:
        insert(con, 'subscribers', defaults)
        country, calls = con.execute("SELECT country, support_calls_30d FROM subscribers WHERE subscriber_id=?", (defaults['subscriber_id'],)).fetchone()
        results.append(('defaults', False, f'country={country};support_calls_30d={calls}'))
    except sqlite3.IntegrityError as exc:
        results.append(('defaults', True, str(exc)))
    finally:
        con.execute('ROLLBACK TO constraint_test')
        con.execute('RELEASE constraint_test')
    return pd.DataFrame(results, columns=['test', 'raised', 'message'])


def main():
    OUTPUT.mkdir(exist_ok=True)
    for path in SOURCES.values():
        if not path.is_file():
            raise FileNotFoundError(f'{path}: run Part A first')
    db = DATA / 'care.db'
    db.unlink(missing_ok=True)  # Derived database; rebuild on every run.
    con = sqlite3.connect(db)
    try:
        con.execute('PRAGMA foreign_keys = ON')
        con.executescript(Path('schema.sql').read_text(encoding='utf-8'))
        with con:
            for table, path in SOURCES.items():
                load(con, table, path)
        tests = test_constraints(con)
        counts = pd.DataFrame([(t, con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0])
                               for t in SOURCES], columns=['table', 'rows'])
        tests.to_csv(OUTPUT / 'constraint_tests.csv', index=False)
        counts.to_csv(OUTPUT / 'db_counts.csv', index=False)
        print(counts.to_string(index=False))
        print(tests.to_string(index=False))
        assert tests['raised'].tolist() == [True]*5 + [False]
        assert tests.iloc[-1]['message'] == 'country=India;support_calls_30d=0'
        assert not con.execute('PRAGMA foreign_key_check').fetchall()
    finally:
        con.close()


if __name__ == '__main__':
    main()
