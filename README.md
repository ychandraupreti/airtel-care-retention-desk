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

## Part C — Statistical Evidence

Pending implementation. Answers C-1 to C-4 and measured outputs will be added after Part C is executed.

## Part D — Churn Model, Leakage Check and Outreach Threshold

Pending implementation. Answers D-1 to D-5 and measured model results will be added after Part D is executed.

## Part E — Care Assistant and Priority Queue

Pending implementation. Answers E-1 to E-4 and measured extraction, retrieval, guard, application and queue results will be added after Part E is executed.

## Trade-off ledger

| Answer | Alternatives compared | Measured numbers and file | Choice | What it costs |
|---|---|---|---|---|
| A-2 | Global mean vs global median vs plan median | MAE: INR 194.38, INR 187.15 and INR 50.25, respectively (`outputs/imputation_experiment.csv`) | Plan median | Requires enough observations per plan; may be less reliable for small plan groups and does not capture individual billing variation. |
| B-1 | SQLite vs pandas vs DuckDB | q07: 0.014601s, 0.008078s, 0.082979s; q08: 0.046107s, 0.420777s, 0.025374s, respectively (`outputs/engine_comparison.csv`) | DuckDB for large analytical jobs | Additional dependency and slower q07 execution on the small dataset; large-scale performance still needs testing. |

The remaining eight entries (C-2, C-4, D-2, D-3, D-4, E-1, E-2 and E-4) will be added using the measured results of those parts.

## Decision memo

Pending completion of Parts C–E. The final memo will be no more than 250 words and will recommend a model, outreach threshold, extraction attempt limit and retrieval configuration, supported by measured results and three key risks.

## Reproducibility and submission

All scripts and generated text outputs must be committed together with the pinned `requirements.txt`. The four provided scripts remain unchanged. Raw generated data is not edited manually. The project runs offline once the dependencies have been installed. The generated SQLite database, virtual environment, secrets and cache files are excluded from Git. All work stays in a single public repository on the `main` branch. The final submission will include all five parts, 17 numbered answers, a ten-entry trade-off ledger and the decision memo.
