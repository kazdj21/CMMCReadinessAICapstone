# Human-reviewed recommender benchmark

`benchmark_cases_adjudicated.csv` contains 14 fictional evidence narratives with reviewed family and assessment-objective labels. Thirteen cases have topical mappings; one unrelated purchase receipt is a no-mapping case. The student reviewed and approved the cases and labels, and CMMC experts also reviewed them. Reviewer credentials and the review protocol were not recorded.

The labels identify plausible topical relevance to the pinned CMMC Level 2 objective text. They do not establish that evidence is authentic, sufficient, implemented, applicable, or compliant. The set is small and curated, so results describe these cases and do not estimate performance on contractor evidence.

## Run the evaluation

```powershell
.venv\Scripts\python.exe -m model_tests.benchmark
.venv\Scripts\python.exe -m pytest -q model_tests
```

The report gives family top-three hit rate, precision@3 and recall@3, objective precision@5 and recall@5, and suggestion counts for the no-mapping case. The evaluation does not measure live assistant behavior.
