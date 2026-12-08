# Order-to-payout reconciliation — AI-assisted portfolio prototype

Prepared with AI assistance for Sowmya Kathari to review, run and adapt before submitting. All records are synthetic; not Puffy data or a deployed accounting workflow. No external dependencies, model API calls, accounting postings, or live integrations.

## Run locally (Python 3.10+)
From the extracted directory:

```sh
python reconcile.py --orders orders.csv --payouts payouts.csv --out review.csv
python -m unittest -v
```

Expected: 9 distinct references, 3 exact matches, 6 exceptions, 13 passing tests. Matched net: AED 426.80. Output CSV includes source record numbers (header = record 1), normalized reference, status, amounts, signed difference (paid minus expected), and reason. Open in a text editor or import as text into a spreadsheet. `test_results.txt` records a successful run. Use a new output filename for subsequent runs and only rely on it after successful completion; a failed run may leave a prior file unchanged.

## Review and handover
1. Keep original exports unchanged; use approved data and record the period, file versions and run identifier separately. The demo assumes a single order and payout per reference, one currency, nonnegative two-decimal amounts, and expected net = gross minus fee. Confirm these rules with the accountant before real use.
2. Run tests, then the reconciliation. Missing required headers or blank references stop the run. Other invalid amounts/currencies are flagged when paired. All records are included in the review report with source record locators.
3. Verify matched amounts against both sources and review all exceptions. Never auto-resolve duplicates, currency mismatches, missing records or amount differences. Escalate unclear accounting treatment to the designated accountant.
4. Record the review, decisions and sign-off externally. Rerun after approved source corrections and compare the old and new outputs. The prototype does not implement sign-off storage or write to ledgers.
5. For later cycles, measure preparation, run oversight, review, correction, rework, handover and maintenance minutes; log elapsed turnaround separately. Compare quality and effort against a comparable manual run. No real savings have been measured.

## Limitations and next steps
No refunds, chargebacks, partial or batch settlements, FX, date windows, multi-currency totals, or bank/ERP integration. No production privacy, access-control, immutable audit log, file hashing or spreadsheet export security guarantees. Validate schema and matching rules with accounting; add versioned source manifests, approved controls, regression fixtures, and repeated-cycle monitoring before live use. No accounting advice or approval is automated. AI was used to draft the code, tests and documentation; deterministic Python executes matching. Applicant should reproduce the results, make and document their own changes, and accurately disclose AI assistance.
