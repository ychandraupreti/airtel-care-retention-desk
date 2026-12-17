"""Part C, tasks 1–4: compute all statistical outputs from upstream files."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

OUT = Path('outputs')
METROS = ['Bengaluru', 'Delhi', 'Hyderabad', 'Mumbai']
ALPHA = 0.05


def save_csv(name, rows, columns):
    pd.DataFrame(rows, columns=columns).to_csv(OUT / name, index=False)


def describe_and_flag(values):
    """C1: calculate descriptive statistics and compare four outlier rules."""
    x = pd.Series(values)
    q1, q3 = x.quantile([0.25, 0.75])
    metrics = {'n': len(x), 'mean': x.mean(), 'median': x.median(),
               'std_sample': x.std(ddof=1), 'std_population': x.std(ddof=0),
               'skew': x.skew(), 'q1': q1, 'q3': q3}
    save_csv('descriptives.csv', [(k, str(int(v)) if k == 'n' else f'{v:.2f}')
                                  for k, v in metrics.items()], ['metric', 'value'])
    iqr = q3 - q1
    rows = [('IQR', k, int((x > q3 + k * iqr).sum())) for k in (1.0, 1.5, 3.0)]
    z = (x - x.mean()) / x.std(ddof=0)
    rows.append(('z-score', 3, int((z.abs() > 3).sum())))
    save_csv('outliers.csv', rows, ['method', 'parameter', 'count'])


def sample_and_clt(df, values):
    """C2: compare sample representativeness and simulate sampling means."""
    samples = {
        'srs': df.sample(400, random_state=7),
        'stratified': df.groupby('city', group_keys=False).sample(frac=400/len(df), random_state=7),
        'convenience': df.sort_values(['city', 'ticket_id']).head(400),
    }
    population_shares = df['city'].value_counts(normalize=True)
    rows = []
    for method, sample in samples.items():
        shares = sample['city'].value_counts(normalize=True).reindex(population_shares.index, fill_value=0)
        tvd = 0.5 * (shares - population_shares).abs().sum()
        rows.append((method, len(sample), abs(sample.resolution_hours.mean() - values.mean()), tvd))
    save_csv('sampling.csv', rows, ['method', 'n', 'mean_error', 'city_tvd'])
    rng = np.random.default_rng(42)
    means = np.array([rng.choice(values, size=50, replace=True).mean() for _ in range(500)])
    empirical = float(means.std(ddof=1))  # sample SD of simulated means
    theoretical = float(values.std(ddof=0) / np.sqrt(50))
    result = {'empirical_sd_of_means': empirical, 'theoretical_se': theoretical,
              'ratio': empirical/theoretical, 'skew_of_means': float(pd.Series(means).skew()),
              'skew_of_population': float(pd.Series(values).skew())}
    (OUT / 'clt.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


def one_sample_t(values, null_mean):
    """Calculate the t statistic directly; SciPy supplies the p-value."""
    return (np.mean(values) - null_mean) / (np.std(values, ddof=1) / np.sqrt(len(values)))


def hypothesis_tests(df, values, agents):
    """C3: five tests, with the exact degrees of freedom specified by the brief."""
    rows = []

    def add(test_id, description, statistic, dfree, p):
        rows.append((test_id, description, float(statistic), int(dfree), float(p),
                     'reject_H0' if p < ALPHA else 'fail_to_reject_H0'))

    t1 = one_sample_t(values, 24)
    add('T1', 'One-sample t-test: mean resolution vs 24 hours', t1, len(values)-1,
        2*stats.t.sf(abs(t1), len(values)-1))
    weekdays = pd.to_datetime(df.created_at).dt.dayofweek < 5
    a = df.loc[weekdays, 'resolution_hours'].to_numpy()
    b = df.loc[~weekdays, 'resolution_hours'].to_numpy()
    t2 = (a.mean()-b.mean()) / np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    # Deliberate brief convention: Welch SE with n1+n2-2 df, not Welch-Satterthwaite.
    df2 = len(a)+len(b)-2
    add('T2', 'Independent t-test: weekday vs weekend', t2, df2, 2*stats.t.sf(abs(t2), df2))
    diff = (agents.hours_before - agents.hours_after).to_numpy()
    t3 = one_sample_t(diff, 0)
    add('T3', 'Paired t-test: agent hours before vs after', t3, len(diff)-1,
        2*stats.t.sf(abs(t3), len(diff)-1))
    groups = [df.loc[df.city.eq(city), 'resolution_hours'].to_numpy() for city in METROS]
    f, p = stats.f_oneway(*groups)
    add('T4', 'One-way ANOVA: four metro cities', f, len(groups)-1, p)
    metro = df[df.city.isin(METROS)]
    table = pd.crosstab(metro.city, metro.channel)
    chi, p, df5, _ = stats.chi2_contingency(table)
    add('T5', 'Chi-square independence: metro city vs channel', chi, df5, p)
    save_csv('hypothesis_tests.csv', rows, ['test_id', 'description', 'statistic', 'df', 'p_value', 'decision'])


def intervals_and_errors(df, values):
    """C4: city-specific t intervals and seeded simulation of rejection rates."""
    intervals = []
    for city in METROS:
        x = df.loc[df.city.eq(city), 'resolution_hours'].to_numpy()
        n = len(x)
        mean = x.mean()
        margin = stats.t.ppf(0.975, n-1) * x.std(ddof=1) / np.sqrt(n)
        intervals.append((city, n, mean, mean-margin, mean+margin))
    save_csv('confidence_intervals.csv', intervals, ['city', 'n', 'mean', 'ci_low', 'ci_high'])
    rows = []
    for true_mean, n in [(24, 40), (28, 40), (24, 160), (28, 160)]:
        population = values - values.mean() + true_mean
        rng = np.random.default_rng(11)  # fresh generator for each scenario
        critical = stats.t.ppf(0.975, n-1)
        rejected = 0
        for _ in range(2000):
            sample = rng.choice(population, size=n, replace=True)
            rejected += abs(one_sample_t(sample, 24)) > critical
        rows.append((true_mean, n, rejected/2000))
    save_csv('error_rates.csv', rows, ['true_mean', 'sample_size', 'rejection_rate'])


def main():
    OUT.mkdir(exist_ok=True)
    # Preserve original CSV order: seeded simulations depend on this ordering.
    tickets = pd.read_csv('data/clean/tickets.csv')
    df = tickets.dropna(subset=['resolution_hours']).copy()
    values = df.resolution_hours.to_numpy(dtype=float)
    agents = pd.read_csv('data/agents.csv')
    describe_and_flag(values)
    sample_and_clt(df, values)
    hypothesis_tests(df, values, agents)
    intervals_and_errors(df, values)
    print(f'Part C tasks 1–4 complete: {len(df)} closed tickets, {len(agents)} agents.')
    for name in ['descriptives.csv', 'outliers.csv', 'sampling.csv', 'clt.json',
                 'hypothesis_tests.csv', 'confidence_intervals.csv', 'error_rates.csv']:
        print(f'\n{OUT / name}\n{(OUT / name).read_text(encoding="utf-8").strip()}')


if __name__ == '__main__':
    main()
