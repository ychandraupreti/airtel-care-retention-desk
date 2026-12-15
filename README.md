# airtel-care-retention-desk

Build and Evaluate - deliver a working solution with measurable outcomes and documented tradeoffs.
Build and Evaluate a Churn Model and a Grounded Care Assistant



Airtel Care and Retention Desk — learning starter

This is a reference implementation for Part A, not the finished capstone submission. The data and policies are fictional. The four supplied Python scripts have been extracted directly from the Word document (line breaks restored). Study the implementation and write your own explanations and code in accordance with the original-work rule. Parts B–E are not implemented in this starter. Do not present this README as the final submission.

How to run Part A

Open this folder in VS Code. In PowerShell (Windows), from the project root:

```powershell

py -3.13 -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

python -m pip install -r requirements.txt

python generate\_data.py

python part\_a\_ingest.py

python part\_a\_clean.py

```

If activation is blocked, select `.venv` as your Python interpreter in VS Code and use ` .\\.venv\\Scripts\\python.exe` in place of `python` (omit the leading space). On macOS/Linux use `python3 -m venv .venv` and `source .venv/bin/activate`. The brief requires Python 3.12 or newer; Part A was tested on Python 3.13.5 with the three pinned libraries. When starting later parts, install additional required packages in this same isolated environment, freeze the exact versions used (`python -m pip freeze > requirements.txt`), and re-run all scripts and acceptance checks before submission. Installation itself needs internet access or a local package cache, but project execution is offline.

Part A learning sequence

`generate\_data.py` — do not modify the supplied script or generated rows. It prints `2450 3582 8 30 16 40 14`.

`part\_a\_ingest.py` — inspect `fetch\_all`: page count, 429 retry header, timeout backoff, 400/401 terminal errors, injectable sleep, duplicate tickets, measured auth failure. Inspect `outputs/ingest\_report.json`.

`part\_a\_clean.py` function `audit` — raw strings are preserved; check `outputs/audit\_report.csv` for the 14 checks, before cleaning.

`schema\_check.py` — one schema; missing fields terminate validation on that field; numeric conversion and allowed/min/max rules. Inspect `validation\_report.csv` after cleaning.

`clean\_subscribers` and `clean\_all` — normalize, remove exact and stale duplicates, reject invalid plan keys, impute, flag bad dates and billing mismatches, filter orphan tickets and usage, sort, serialize. The code repeats the full clean with a fresh mock API and compares both SHA-256 hashes. Inspect the three clean CSV files and `clean\_log.json`, `rejected\_rows.csv`.

`experiment` — hide 200 observed charges with seed 7; compare global mean, global median, plan median. Read the generated `imputation\_experiment.csv`. Never type reference numbers into result files.

README answers for Part A

A-1: identify and explain three audit problems most harmful to churn modelling, with values from the audit file (3–5 sentences).

A-1: Audit Findings

The dataset contains 30 exact duplicate rows and 20 stale duplicate records, which can bias the churn model by counting subscribers multiple times. There are 90 missing tenure values and 60 missing monthly charges, which can affect prediction accuracy. Additionally, 6 invalid tenure values and 8 negative monthly charges can mislead the model into learning incorrect patterns.

A-2: compare all three measured MAEs, explain the per-subscriber cost of the rejected methods and when a rejected method might be preferable.

Add A-2 to the trade-off ledger (alternatives, measured numbers and file, choice, what it costs).

A-2: Trade-off findings

I used plan-level median imputation for monthly\_charges\_inr because it had the lowest MAE.

Imputation method	MAE (INR)

Global mean	194.38

Global median	187.15

Plan median	50.25



Choosing the global mean would have cost an additional INR 144.13 per subscriber, while the global median would have cost an additional INR 136.90 per subscriber. However, the global median could be better when individual plans have very few records to calculate a reliable median.

Remaining work and final submission

Use the supplied full task reference and original document to implement B, C, D and E. I will Extend this README with every run command, all 17 numbered answers, the ten-row trade-off ledger and the decision memo of no more than 250 words. Commit the generated and clean data, all requested text outputs, scripts, SQL, tests and exact requirements. Never commit `.env`, `data/care.db`, image files or virtual environments. Submit one public GitHub repository with `main` as the default branch.

