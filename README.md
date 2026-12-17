# Airtel Care and Retention Desk

**Capstone Project — Build and Evaluate a Churn Model and a Grounded Care Assistant**

## Project overview

This project builds an end-to-end customer care and retention solution for a fictional Airtel-style telecom operator. It cleans subscriber records, ingests support tickets, analyses service performance, predicts customer churn and develops a grounded care assistant.

All subscriber records, tickets, plans and policies are synthetic. The project uses offline mock API and language-model services; no real customer data or paid API is required.

## Project status

| Part | Description | Marks allocated | Status |
|---|---|---:|---|
| A | Ingest, Validate and Clean | 18 | Implemented |
| B | Relational Layer and SQL Answers | 18 | Implemented; all six reconciliation checks passed |
| C | Statistical Evidence | 14 | Pending |
| D | Churn Model, Leakage Check and Outreach Threshold | 28 | Pending |
| E | Care Assistant and Priority Queue | 22 | Pending |

Parts A and B cover 36 of the 100 available marks; this is development coverage, not a grading result.

## How to run

Use Python 3.12 or newer (Python 3.13 is recommended for the current implementation), Git and Visual Studio Code. Run the commands below from the repository root in the VS Code PowerShell terminal.

### 1. Environment setup

For a fresh clone, create and activate a virtual environment and install the pinned dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If using another supported Python version, adjust the `py -3.13` command accordingly. For an existing virtual environment, skip its creation. The current Part B run uses DuckDB 2.0.1. The exact versions of all installed dependencies are recorded in `requirements.txt`. Dependency installation needs internet access or a local package cache; the project scripts themselves run offline.

If PowerShell blocks activation, select the `.venv` interpreter in VS Code and use `.\.venv\Scripts\python.exe` instead of `python` for the commands below.

### 2. Part A — Data generation, ingestion and cleaning

```powershell
python generate_data.py
python part_a_ingest.py
python part_a_clean.py
```

The generator prints `2450 3582 8 30 16 40 14` and creates the eight source data files. Do not modify the supplied scripts or manually change generated data. Schema validation and the imputation experiment run as part of `part_a_clean.py`.

### 3. Part B — Database, SQL and reconciliation

```powershell
python build_db.py
python run_queries.py
python part_b_reconcile.py
```

`build_db.py` rebuilds `data/care.db` and runs the constraint tests. The supplied `run_queries.py` executes all nine named SQL queries. `part_b_reconcile.py` compares the results across SQLite, pandas and DuckDB, benchmarks q07 and q08, and exports the subscriber feature table for Part D.

Parts C, D and E will be added to this run sequence as their implementation is completed.

## Current repository structure

```text
airtel-care-retention-desk/
├── README.md
├── requirements.txt
├── .gitignore
├── pytest.ini
├── generate_data.py
├── mock_api.py
├── mock_llm.py
├── run_queries.py
├── part_a_ingest.py
├── schema_check.py
├── part_a_clean.py
├── schema.sql
├── build_db.py
├── queries.sql
├── part_b_reconcile.py
├── data/
│   ├── raw_subscribers.csv
│   ├── plans.csv
│   ├── agents.csv
│   ├── monthly_usage.csv
│   ├── ticket_store.json
│   ├── kb_articles.csv
│   ├── kb_questions.csv
│   ├── guard_tests.csv
│   └── clean/
│       ├── subscribers.csv
│       ├── tickets.csv
│       └── monthly_usage.csv
└── outputs/
    ├── Part A reports (six files)
    └── Part B reports (15 files)
```

The database `data/care.db` is generated locally and is not committed.

## Part A — Ingest, Validate and Clean

### Implementation

- `generate_data.py`: generates the synthetic source data.
- `part_a_ingest.py`: handles authentication, pagination, rate limits, timeouts, retries and duplicate tickets using the mock API.
- `schema_check.py`: validates the subscriber schema without changing input records.
- `part_a_clean.py`: audits and cleans subscribers, filters orphan records, tests repeatability and compares three imputation strategies.

### Results

| Metric | Result | Source |
|---|---:|---|
| Raw subscriber rows | 2,450 | `outputs/audit_report.csv` |
| API rows fetched | 3,594 | `outputs/ingest_report.json` |
| Unique tickets fetched | 3,582 | `outputs/ingest_report.json` |
| Duplicate API tickets removed | 12 | `outputs/ingest_report.json` |
| API calls | 83 | `outputs/ingest_report.json` |
| Rate-limit responses | 9 | `outputs/ingest_report.json` |
| Read timeouts | 1 | `outputs/ingest_report.json` |
| Raw subscriber rows with schema violations | 1,255 | `outputs/validation_report.csv` |
| Clean subscriber rows with schema violations | 0 | `outputs/validation_report.csv` |
| Clean subscribers | 2,388 | `outputs/clean_log.json` |
| Clean tickets | 3,568 | `outputs/clean_log.json` |
| Clean usage rows | 14,328 | `outputs/clean_log.json` |
| Repeat cleaning produces identical SHA-256 hashes | True | `outputs/clean_log.json` |

### Required outputs

| File | Purpose |
|---|---|
| `outputs/ingest_report.json` | API ingestion metrics |
| `outputs/audit_report.csv` | Fourteen raw data audit checks |
| `outputs/validation_report.csv` | Raw and clean schema validation |
| `outputs/clean_log.json` | Cleaning counts and repeatability hashes |
| `outputs/rejected_rows.csv` | Rejected subscribers, tickets and usage rows |
| `outputs/imputation_experiment.csv` | Imputation mean absolute errors (MAE) |

### A-1. Audit findings

The dataset contains 30 exact duplicate rows and 20 stale duplicate records, which can bias the churn model by counting subscribers multiple times. There are 90 missing tenure values and 60 missing monthly charges, which can reduce prediction accuracy. Additionally, 6 invalid tenure values and 8 negative monthly charges can mislead the model into learning incorrect patterns.

**Source:** `outputs/audit_report.csv`.

### A-2. Trade-off — Imputation

I used plan-level median imputation for `monthly_charges_inr` because it had the lowest MAE.

| Imputation method | MAE (INR) |
|---|---:|
| Global mean | 194.38 |
| Global median | 187.15 |
| Plan median | 50.25 |

Choosing the global mean would have increased the average absolute error by INR 144.13 per subscriber, while choosing the global median would have increased it by INR 136.90. However, the global median could be better when individual plans have too few records to calculate a reliable median. These differences measure estimation error, not actual financial losses.

**Source:** `outputs/imputation_experiment.csv`.

## Part B — Relational Layer and SQL Answers

### Implementation

- `schema.sql`: creates five tables with primary keys, foreign keys, unique constraints, NOT NULL constraints and default values.
- `build_db.py`: loads the clean data, tests five invalid inserts and one default-value insert, and rolls back every test.
- `queries.sql`: contains all nine named SQL queries.
- `run_queries.py`: executes the named queries and exports their CSV results.
- `part_b_reconcile.py`: independently recomputes results using pandas and DuckDB, compares values within the required tolerance, records engine timings and exports the feature table.

### Database counts

| Table | Rows |
|---|---:|
| plans | 8 |
| subscribers | 2,388 |
| agents | 30 |
| tickets | 3,568 |
| monthly_usage | 14,328 |

**Source:** `outputs/db_counts.csv`.

### SQL queries

| Query | Purpose | Output rows |
|---|---|---:|
| q01_filter | Filter subscribers and paginate results | 10 |
| q02_plan_summary | Summarise subscriber counts, charges and churn by plan | 7 |
| q03_plan_leftjoin | Include plans with no subscribers | 8 |
| q04_idle_agents | Find agents with no tickets | 1 |
| q05_set_operations | Compare subscriber sets using UNION, UNION ALL, INTERSECT and EXCEPT | 1 |
| q06_slow_billing_subscribers | Identify subscribers with slow billing resolutions | 5 |
| q07_top_per_city | Rank subscribers by charges within each city | 24 |
| q08_usage_trend | Calculate usage change and rolling averages | 2,388 |
| q09_features | Build the subscriber-level churn feature table | 2,388 |

The full q01 filter without pagination returns 31 rows (`outputs/q01_unpaged_rows.txt`). The exported feature table has 2,388 rows and 15 columns (`outputs/subscriber_features.csv`).

### Engine reconciliation

| Query | Engine | SQLite rows | Other rows | Match |
|---|---|---:|---:|---|
| q02 | pandas | 7 | 7 | True |
| q03 | pandas | 8 | 8 | True |
| q05 | pandas | 1 | 1 | True |
| q07 | pandas | 24 | 24 | True |
| q07 | DuckDB | 24 | 24 | True |
| q08 | pandas | 2,388 | 2,388 | True |

All six reconciliation checks passed. Numeric values are compared with an absolute tolerance of `0.01 + 1e-9` to account for rounding and floating-point differences. SQLite rounds exact halves away from zero, while pandas rounds halves to the even digit.

**Source:** `outputs/sql_pandas_reconciliation.csv`.

### Measured engine execution times

| Engine | q07 (seconds) | q08 (seconds) |
|---|---:|---:|
| SQLite | 0.014601 | 0.046107 |
| pandas | 0.008078 | 0.420777 |
| DuckDB | 0.082979 | 0.025374 |

The timings include query computation and result materialisation, but not input loading. These are measurements from the small synthetic dataset, not a benchmark of 100 million rows. Execution times may vary between runs and machines.

**Source:** `outputs/engine_comparison.csv`.

### Required outputs

| File | Purpose |
|---|---|
| `outputs/db_counts.csv` | Database table counts |
| `outputs/constraint_tests.csv` | Constraint and default-value test results |
| `outputs/sql_q01_filter.csv` | Filtered subscriber records |
| `outputs/sql_q02_plan_summary.csv` | Plan summary |
| `outputs/sql_q03_plan_leftjoin.csv` | All plans including unused plans |
| `outputs/sql_q04_idle_agents.csv` | Agents without tickets |
| `outputs/sql_q05_set_operations.csv` | Subscriber set-operation counts |
| `outputs/sql_q06_slow_billing_subscribers.csv` | Slow billing resolutions |
| `outputs/sql_q07_top_per_city.csv` | City rankings |
| `outputs/sql_q08_usage_trend.csv` | Usage trends |
| `outputs/sql_q09_features.csv` | SQL feature table |
| `outputs/subscriber_features.csv` | Feature table for Part D |
| `outputs/sql_pandas_reconciliation.csv` | Six reconciliation checks |
| `outputs/q01_unpaged_rows.txt` | Unpaged filter count |
| `outputs/engine_comparison.csv` | Six measured execution times |

### B-1. Trade-off — SQL engines and set operations

For a nightly job on 100 million rows, I would choose DuckDB because it is designed for large analytical queries and can process larger-than-memory data. For q07, pandas took 0.008078 seconds, SQLite took 0.014601 seconds and DuckDB took 0.082979 seconds. For q08, DuckDB was fastest at 0.025374 seconds, compared with SQLite at 0.046107 seconds and pandas at 0.420777 seconds. These measurements come from a small dataset, so a larger benchmark is needed before confirming this choice in production.

In q05, UNION ALL returns 1,501 billing/router category memberships, while UNION returns 1,261 unique subscribers. UNION ALL is useful when both category memberships must be preserved, whereas UNION is useful when preparing a contact list without duplicate subscribers. The difference of 240 represents subscribers appearing in both categories.

**Sources:** `outputs/engine_comparison.csv` and `outputs/sql_q05_set_operations.csv`.

### B-2. Database constraints

- **fk_unknown_plan:** Prevents subscribers from being assigned invalid plans, avoiding incorrect plan analysis and unmatched plan records.
- **pk_duplicate:** Prevents duplicate subscriber IDs, avoiding double counting and duplicate churn records.
- **unique_phone:** Prevents subscribers from sharing the same phone number under this schema, avoiding ambiguous customer identification and outreach.
- **not_null_name:** Prevents NULL customer names, avoiding incomplete customer records in the care console.
- **fk_unknown_subscriber:** Prevents tickets from being linked to nonexistent subscribers, avoiding orphan tickets and incorrect churn features.

The defaults test also checks `country=India;support_calls_30d=0`. All test inserts are rolled back so the database counts remain unchanged.

**Source:** `outputs/constraint_tests.csv`.

## Part C — Statistical Evidence (14 marks)

### Implementation and input data

Part C tests whether the care desk meets its 24-hour mean resolution target and measures how reliable the statistical evidence is. It uses the 3,492 closed tickets in `data/clean/tickets.csv` (76 open tickets are excluded from resolution-time calculations), the 30 agents in `data/agents.csv` and the feature table `outputs/subscriber_features.csv` from Part B.

- `part_c_stats.py`: implements C1–C4 through `describe_and_flag()`, `sample_and_clt()`, `hypothesis_tests()` and `intervals_and_errors()`.
- `charts.py`: implements the three required in-memory chart functions for C5.
- `tests/test_charts.py`: contains six automated tests covering every chart assertion.
- `pytest.ini`: configures imports from the repository root using exactly two lines: `[pytest]` and `pythonpath = .`.

**Results status:** All eight locally generated Part C output files were reviewed against the problem statement. The seven statistical reports match the required numerical values or tolerance bands, and the chart-test log confirms six tests passed in 6.81 seconds. The chart finding for the numeric correlation matrix is based on the tested Part B q09 feature table; the heatmap value was not independently re-computed from a locally uploaded feature table. Execution times may differ.

### C1 — Descriptive statistics and outlier detection

Sample standard deviation uses `ddof=1`; population standard deviation uses `ddof=0`. Skewness is calculated using pandas.

| Metric | Result |
|---|---:|
| Closed tickets (n) | 3,492 |
| Mean resolution (hours) | 26.07 |
| Median resolution (hours) | 21.90 |
| Sample standard deviation | 16.71 |
| Population standard deviation | 16.70 |
| Skewness | 2.06 |
| First quartile (Q1) | 14.90 |
| Third quartile (Q3) | 32.90 |

Mean resolution is 2.07 hours above the 24-hour target. The positive skew indicates a long right tail of slow tickets.

**Source:** `outputs/descriptives.csv`.

The interquartile range (IQR) is 18 hours. For each multiplier k, the upper fence is Q3 + k × IQR. The IQR rule counts tickets strictly above the upper fence; the z-score rule uses population standard deviation and flags absolute z-scores greater than 3.

| Method | Parameter | Tickets flagged |
|---|---:|---:|
| IQR | 1.0 | 254 |
| IQR | 1.5 | 160 |
| IQR | 3.0 | 34 |
| z-score | 3 | 64 |

**Source:** `outputs/outliers.csv`.

### C2 — Sampling and Central Limit Theorem

The three sampling methods are simple random sampling (400 tickets, seed 7), proportional stratified sampling by city (seed 7) and convenience sampling (first 400 records sorted by city and ticket ID). Mean error is the absolute difference from the population mean. City total variation distance (TVD) is half the sum of absolute differences in city proportions.

| Method | Sample size | Mean error (hours) | City TVD |
|---|---:|---:|---:|
| srs | 400 | 0.4896 | 0.0632 |
| stratified | 399 | 1.3555 | 0.0024 |
| convenience | 400 | 2.9361 | 0.8276 |

Stratified sampling best preserves the city distribution, although simple random sampling has the lowest mean error in this particular run. Convenience sampling is biased toward the first city in the sorted data.

**Source:** `outputs/sampling.csv`.

For the Central Limit Theorem experiment, 500 samples of 50 closed tickets are drawn with replacement using `np.random.default_rng(42)` and the original CSV row order.

| Metric | Result |
|---|---:|
| empirical_sd_of_means | 2.4345 |
| theoretical_se | 2.3624 |
| ratio | 1.0305 |
| skew_of_means | 0.5184 |
| skew_of_population | 2.0574 |

The theoretical standard error is population standard deviation divided by the square root of 50. The empirical SD uses sample standard deviation (`ddof=1`), a documented implementation choice. The ratio is close to 1 and the sample means are less skewed than the population, supporting the CLT.

**Source:** `outputs/clt.json`.

### C3 — Five hypothesis tests

All tests use a significance level of 0.05. T statistics are computed from NumPy formulas; SciPy provides p-values, ANOVA and chi-square calculations. Following the brief, T2 uses the Welch standard error with degrees of freedom n1 + n2 − 2 instead of the usual Welch–Satterthwaite formula. T4 records the between-groups degrees of freedom (3); the within-groups degrees of freedom is 2,217.

| Test | Method | Statistic | df | p-value | Decision |
|---|---|---:|---:|---:|---|
| T1 | One-sample t-test: mean vs 24 hours | 7.30 | 3491 | 3.44e-13 | reject_H0 |
| T2 | Independent two-sample t-test: weekday vs weekend | -1.34 | 3490 | 0.1799 | fail_to_reject_H0 |
| T3 | Paired t-test: agent hours before vs after | 4.82 | 29 | 4.19e-05 | reject_H0 |
| T4 | One-way ANOVA: four metro cities | 12.38 | 3 | 4.96e-08 | reject_H0 |
| T5 | Chi-square independence: metro city vs channel | 42.39 | 6 | 1.54e-07 | reject_H0 |

**Source:** `outputs/hypothesis_tests.csv`.

### C4 — Confidence intervals and simulated error rates

The 95% confidence interval for each metro city uses the sample mean ± t critical value × sample standard deviation / square root of n.

| City | Closed tickets | Mean hours | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| Bengaluru | 602 | 23.55 | 22.35 | 24.74 |
| Delhi | 651 | 25.84 | 24.49 | 27.20 |
| Hyderabad | 397 | 30.12 | 28.19 | 32.06 |
| Mumbai | 571 | 25.83 | 24.57 | 27.10 |

Hyderabad has the highest observed mean resolution time among the four cities. Bengaluru's interval includes 24 hours, while the other three intervals are above 24 hours.

**Source:** `outputs/confidence_intervals.csv`.

For each scenario, shift the resolution-hour population to the specified true mean, draw 2,000 samples with replacement, reset `np.random.default_rng(11)` for each scenario and apply a two-sided one-sample t-test against 24 hours using the 5% critical value.

| True mean (hours) | Sample size | Rejection rate | Interpretation |
|---:|---:|---:|---|
| 24 | 40 | 0.0685 | Type I error rate: 6.85% |
| 28 | 40 | 0.2600 | Power: 26.00% |
| 24 | 160 | 0.0555 | Type I error rate: 5.55% |
| 28 | 160 | 0.8915 | Power: 89.15% |

At a true mean of 28 hours, the Type II error rate decreases from 74.00% to 10.85% as the sample size increases from 40 to 160.

**Source:** `outputs/error_rates.csv`.

### C5 — Chart functions and automated testing

All three chart functions return matplotlib Figure objects using the non-interactive Agg backend without saving images.

| Function | Description | Key finding |
|---|---|---|
| `chart_city_bar(tickets)` | Mean resolution hours for the four metro cities; zero y-axis baseline and no legend | Hyderabad: highest mean, 30.12 hours |
| `chart_resolution_hist(tickets)` | Resolution-hour distribution with 30 bins | Median: 21.9 hours; right-skewed |
| `chart_corr_heatmap(features)` | Correlation matrix of numeric subscriber features, including churn and potential leakage columns for exploratory analysis | `retention_offer_declined` has the strongest absolute numeric correlation with churn (r = 0.82) |

The six chart tests are:

1. `test_city_bar_title_has_a_digit`
2. `test_city_bar_y_axis_starts_at_zero`
3. `test_city_bar_no_legend` (also checks four bars)
4. `test_hist_title_has_a_digit`
5. `test_hist_has_more_than_five_bars`
6. `test_heatmap_title_has_a_digit`

Figures are closed using `plt.close(fig)` even if an assertion fails. The local test run reported **6 passed in 6.81s**, as recorded in `outputs/pytest_charts.txt`. Do not save or commit rendered chart images.

### Required outputs and acceptance criteria

| File | Required check |
|---|---|
| `outputs/descriptives.csv` | Eight metrics; match reference values above, skew within ±0.03 |
| `outputs/outliers.csv` | Exact counts 254, 160, 34 and 64 |
| `outputs/sampling.csv` | SRS n=400; stratified n=395–405 and TVD ≤0.01; convenience n=400, mean error ≥2 and TVD ≥0.8 |
| `outputs/clt.json` | Empirical SD 2.2–2.6; theoretical SE 2.36 ±0.01; ratio 0.9–1.1; mean skew closer to zero |
| `outputs/hypothesis_tests.csv` | T1–T3 statistics within ±0.01, T4–T5 within ±0.05; required df and decisions; T1/T3 p<0.001, T2 p=0.10–0.30, T4 p<1e-6, T5 p<1e-5 |
| `outputs/confidence_intervals.csv` | Four metro sample counts and intervals match reference, with interval tolerance ±0.05 hours |
| `outputs/error_rates.csv` | Four scenarios with rates in 0.04–0.09, 0.20–0.32, 0.04–0.07 and 0.85–0.93 respectively |
| `outputs/pytest_charts.txt` | All six chart tests pass |

### C-1. Hypothesis tests

| Test | H0 (null hypothesis) | H1 (alternative hypothesis) | Reason for test and decision |
|---|---|---|---|
| T1 | Mean resolution equals 24 hours. | Mean resolution differs from 24 hours. | A one-sample t-test compares one mean with a target; reject H0 because the mean of 26.07 hours is significantly above 24 hours. |
| T2 | Weekday and weekend means are equal. | The two means differ. | An independent two-sample t-test compares separate groups of tickets; fail to reject H0 (p=0.1799), as evidence of a difference is insufficient. |
| T3 | Mean before-after difference is zero. | Mean difference is not zero. | A paired t-test compares the same agents twice; reject H0 (t=4.82), showing hours are significantly lower after the intervention. |
| T4 | All four metro city means are equal. | At least one city mean differs. | ANOVA compares more than two means; reject H0 (F=12.38), showing resolution times differ across metros. |
| T5 | City and channel are independent. | City and channel are associated. | Chi-square compares categorical counts; reject H0 (chi-square=42.39), showing channel mix varies by city. |

These results show statistical associations and differences in synthetic data; they do not establish causality or actual telecom service performance.

**Sources:** `outputs/hypothesis_tests.csv`, `outputs/descriptives.csv`.

### C-2. Trade-off — Sample size

For 40 tickets, the Type I error rate was 6.85% and power at a true mean of 28 hours was 26%. For 160 tickets, the Type I error rate was 5.55% and power increased to 89.15%. I would choose 160 tickets for important studies because power increases by 63.15 percentage points, reducing the chance of missing a genuine difference. However, it requires reviewing 120 extra tickets per study.

**Source:** `outputs/error_rates.csv`.

### C-3. Chart selection

- **Bar chart — Care managers:** Hyderabad has the highest average resolution time of 30.12 hours among the four metro cities. Bars make the city averages easy to compare.
- **Histogram — Service quality team:** The median resolution time is 21.9 hours, with a long right tail. A histogram shows the distribution and unusually slow tickets.
- **Heatmap — Machine learning team:** `retention_offer_declined` has a correlation of 0.82 with churn. A heatmap makes relationships and possible data leakage visible; this feature is assessed for leakage in Part D and the correlation does not prove causation.

**Sources:** `charts.py`, `outputs/confidence_intervals.csv`, `outputs/descriptives.csv` and `outputs/subscriber_features.csv`.

### C-4. Trade-off — Outlier detection

I would use IQR 1.5 because it flags 160 slow tickets for manual review. The looser IQR 1.0 rule flags 254 tickets, requiring 94 extra reviews; the stricter IQR 3.0 rule flags only 34, leaving 126 tickets unflagged compared with IQR 1.5. The z-score rule flags 64 tickets but is sensitive to the skewed distribution.

**Source:** `outputs/outliers.csv`.

## Part D — Churn Model, Leakage Check and Outreach Threshold

Pending implementation. Answers D-1 to D-5 and measured model results will be added after Part D is executed.

## Part E — Care Assistant and Priority Queue

Pending implementation. Answers E-1 to E-4 and measured extraction, retrieval, guard, application and queue results will be added after Part E is executed.

## Trade-off ledger

| Answer | Alternatives compared | Measured numbers and file | Choice | What it costs |
|---|---|---|---|---|
| A-2 | Global mean vs global median vs plan median | MAE: INR 194.38, INR 187.15 and INR 50.25, respectively (`outputs/imputation_experiment.csv`) | Plan median | Requires enough observations per plan; may be less reliable for small plan groups and does not capture individual billing variation. |
| B-1 | SQLite vs pandas vs DuckDB | q07: 0.014601s, 0.008078s, 0.082979s; q08: 0.046107s, 0.420777s, 0.025374s, respectively (`outputs/engine_comparison.csv`) | DuckDB for large analytical jobs | Additional dependency and slower q07 execution on the small dataset; large-scale performance still needs testing. |
| C-2 | Sample sizes 40 vs 160 | Type I error: 6.85% vs 5.55%; power at 28 hours: 26% vs 89.15% (`outputs/error_rates.csv`) | 160 tickets for important studies | 120 additional tickets per study; four times the sample size. |
| C-4 | IQR 1.0 vs 1.5 vs 3.0 vs z-score 3 | 254, 160, 34 and 64 flagged tickets, respectively (`outputs/outliers.csv`) | IQR 1.5 | 126 more reviews than IQR 3.0; 94 fewer tickets flagged than IQR 1.0. |

Four of the ten trade-off entries are documented. The remaining six entries (D-2, D-3, D-4, E-1, E-2 and E-4) will be added using the measured results of those parts.

## Decision memo

Pending completion of Parts D–E. The final memo will be no more than 250 words and will recommend a model, outreach threshold, extraction attempt limit and retrieval configuration, supported by measured results and three key risks.

## Reproducibility and submission

All scripts and generated text outputs must be committed together with the pinned `requirements.txt`. The four provided scripts remain unchanged. Raw generated data is not edited manually. The project runs offline once the dependencies have been installed. The generated SQLite database, virtual environment, secrets and cache files are excluded from Git. Keep the generated CSV, JSON and text reports, including the chart-test log. Do not commit rendered chart images. All work stays in a single public repository on the `main` branch. The final submission will include all five parts, 17 numbered answers, a ten-entry trade-off ledger and the decision memo.
