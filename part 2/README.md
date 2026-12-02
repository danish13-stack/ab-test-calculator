# Part 2: Planning and Reading the Waze Nudge A/B Test

The experiment my [Waze churn case study](https://github.com/danish13-stack/waze-churn-pm-case-study) recommended,
planned and analysed end to end with the maths from the Part 1 A/B test calculator.

**Notebook:** [`waze_nudge_ab_test.ipynb`](waze_nudge_ab_test.ipynb)

1. Download the Waze dataset from Kaggle (`juliasuzuki/waze-dataset-to-predict-user-churn`) with `kagglehub`
2. Flag likely churners with a simple rule (fewest driving days, 70% recall target)
3. Size the test: users per arm, duration, power curve
4. Run a **simulated** holdout experiment (real flagged users, assumed 15% save rate)
5. SRM check, including a logging bug that fakes a win
6. z-test, confidence intervals, plain-English verdict, nudges per user kept
7. Why peeking inflates false positives (A/A simulation)
8. PM calls, limitations, summary and a draft LinkedIn post

Charts are saved to `charts/`. The dataset is downloaded to `data/` (not committed).

## Run

```powershell
pip install -r requirements.txt
jupyter notebook waze_nudge_ab_test.ipynb
```

No Kaggle API key is needed: the dataset is public.
