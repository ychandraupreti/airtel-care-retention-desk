"""Part B task 4: independent pandas and DuckDB checks and engine timings."""
# SQLite rounds exact halves away from zero; pandas rounds halves to even.
# A difference of 0.01 may be represented slightly above 0.01 in floating point.
# Therefore compare with atol=0.01 + 1e-9, rtol=0.
import re
import shutil
import sqlite3
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

OUTPUT = Path('outputs')
TOLERANCE = 0.01 + 1e-9


def read_queries():
    text = Path('queries.sql').read_text(encoding='utf-8')
    parts = re.split(r'^-- name: (\w+)\s*$', text, flags=re.M)
    return {name: sql.strip().rstrip(';') for name, sql in zip(parts[1::2], parts[2::2])}


def pandas_q02(subscribers, plans):
    joined = subscribers.merge(plans[['plan_id']], on='plan_id', how='inner')
    out = joined.groupby('plan_id', as_index=False).agg(
        subscribers=('subscriber_id', 'count'),
        avg_charges_inr=('monthly_charges_inr', 'mean'),
        churn_rate_pct=('churned', 'mean'))
    out['churn_rate_pct'] *= 100
    return out.round(2).sort_values('plan_id').reset_index(drop=True)


def pandas_q03(subscribers, plans):
    counts = subscribers.groupby('plan_id')['subscriber_id'].count().rename('subscribers')
    out = plans[['plan_id', 'plan_name']].merge(counts, on='plan_id', how='left')
    out['subscribers'] = out['subscribers'].fillna(0).astype(int)
    return out.sort_values('plan_id').reset_index(drop=True)


def pandas_q05(tickets):
    billing = set(tickets.loc[tickets['category'].eq('billing'), 'subscriber_id'])
    router = set(tickets.loc[tickets['category'].eq('router'), 'subscriber_id'])
    return pd.DataFrame([{'n_union_all': len(billing) + len(router),
                          'n_union': len(billing | router),
                          'n_intersect': len(billing & router),
                          'n_billing_only': len(billing - router)}])


def pandas_q07(subscribers):
    out = subscribers[['city', 'subscriber_id', 'monthly_charges_inr']].sort_values(
        ['city', 'monthly_charges_inr', 'subscriber_id'], ascending=[True, False, True]).copy()
    group = out.groupby('city', sort=False)
    out['row_num'] = group.cumcount() + 1
    out['rnk'] = group['monthly_charges_inr'].rank(method='min', ascending=False).astype(int)
    out['dense_rnk'] = group['monthly_charges_inr'].rank(method='dense', ascending=False).astype(int)
    out['city_avg_charges_inr'] = group['monthly_charges_inr'].transform('mean').round(2)
    return out.loc[out['row_num'] <= 3].reset_index(drop=True)


def pandas_q08(monthly_usage):
    out = monthly_usage.sort_values(['subscriber_id', 'month']).reset_index(drop=True).copy()
    group = out.groupby('subscriber_id', sort=False)['data_gb']
    out['usage_sep_gb'] = group.shift(1)
    out['usage_3m_avg_gb'] = group.transform(lambda x: x.rolling(3, min_periods=1).mean()).round(2)
    previous = out['usage_sep_gb'].replace(0, np.nan)
    out['usage_change_pct'] = (100.0 * (out['data_gb'] - previous) / previous).round(2)
    out = out.rename(columns={'data_gb': 'usage_oct_gb'})
    cols = ['subscriber_id', 'usage_oct_gb', 'usage_sep_gb', 'usage_change_pct', 'usage_3m_avg_gb']
    return out.loc[out['month'].eq('2026-10'), cols].reset_index(drop=True)


def matches(left, right):
    if list(left.columns) != list(right.columns) or len(left) != len(right):
        return False
    for col in left.columns:
        a, b = left[col].reset_index(drop=True), right[col].reset_index(drop=True)
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            if not np.isclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float),
                              atol=TOLERANCE, rtol=0, equal_nan=True).all():
                return False
        elif not (a.eq(b) | (a.isna() & b.isna())).fillna(False).all():
            return False
    return True


def duckdb_query(sql, subscribers, monthly_usage):
    # DuckDB replacement scans resolve these local DataFrames by their names.
    import duckdb
    return duckdb.sql(sql).df()


def timed(function):
    start = perf_counter()
    result = function()
    return result, perf_counter() - start


def main():
    # Install the pinned dependency before running the entire reconciliation.
    import duckdb  # noqa: F401
    queries = read_queries()
    names = {name.split('_', 1)[0]: name for name in queries}
    con = sqlite3.connect('data/care.db')
    con.execute('PRAGMA foreign_keys = ON')
    try:
        # Load inputs once, outside the timing interval. Timings include result
        # materialisation as DataFrames but not database creation or CSV reading.
        subscribers = pd.read_sql_query('SELECT * FROM subscribers', con)
        plans = pd.read_sql_query('SELECT * FROM plans', con)
        tickets = pd.read_sql_query('SELECT * FROM tickets', con)
        monthly_usage = pd.read_sql_query('SELECT * FROM monthly_usage', con)
        computations = {
            'q02': lambda: pandas_q02(subscribers, plans),
            'q03': lambda: pandas_q03(subscribers, plans),
            'q05': lambda: pandas_q05(tickets),
            'q07': lambda: pandas_q07(subscribers),
            'q08': lambda: pandas_q08(monthly_usage),
        }
        reconciliations, benchmarks = [], []
        for key, computation in computations.items():
            name = names[key]
            expected = pd.read_csv(OUTPUT / f'sql_{name}.csv')
            result, seconds = timed(computation)
            reconciliations.append((key, 'pandas', len(expected), len(result), matches(expected, result)))
            if key in ('q07', 'q08'):
                sql_result, sql_seconds = timed(lambda: pd.read_sql_query(queries[name], con))
                assert matches(expected, sql_result)
                duck_result, duck_seconds = timed(lambda: duckdb_query(queries[name], subscribers, monthly_usage))
                if key == 'q07':
                    reconciliations.append((key, 'duckdb', len(expected), len(duck_result), matches(expected, duck_result)))
                else:
                    assert matches(expected, duck_result), 'DuckDB q08 does not match SQLite'
                benchmarks.extend([('SQLite', key, sql_seconds), ('pandas', key, seconds), ('DuckDB', key, duck_seconds)])
        report = pd.DataFrame(reconciliations, columns=['query', 'engine', 'rows_sql', 'rows_other', 'match'])
        report.to_csv(OUTPUT / 'sql_pandas_reconciliation.csv', index=False)
        pd.DataFrame(benchmarks, columns=['engine', 'query', 'seconds']).to_csv(OUTPUT / 'engine_comparison.csv', index=False)
        unpaged = re.sub(r'\s+LIMIT\s+10\s+OFFSET\s+5\s*$', '', queries[names['q01']], flags=re.I)
        count = con.execute(f'SELECT COUNT(*) FROM ({unpaged})').fetchone()[0]
        (OUTPUT / 'q01_unpaged_rows.txt').write_text(f'{count}\n', encoding='utf-8')
        shutil.copyfile(OUTPUT / 'sql_q09_features.csv', OUTPUT / 'subscriber_features.csv')
        print(report.to_string(index=False))
        print(f'q01 without pagination: {count}')
        print(pd.read_csv(OUTPUT / 'engine_comparison.csv').to_string(index=False))
        assert report['match'].all(), 'Reconciliation failed; inspect output report'
    finally:
        con.close()


if __name__ == '__main__':
    main()