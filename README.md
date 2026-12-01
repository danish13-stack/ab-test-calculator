# 🧪 A/B Test Calculator

Week 1 of my Martech build series: a web tool for **planning** and **reading** A/B tests.

- **Plan a test:** baseline rate, MDE (relative or absolute), α, power, one/two-sided and number of arms give you users per arm and test duration.
- **Power curve:** shows how the required sample size grows as the MDE shrinks.
- **Read results:** two-proportion z-test, p-value, confidence interval on lift, and a plain-English verdict.
- **SRM check:** chi-square test that the traffic split matches the plan.
- **PM guardrails:** peeking warning, MDE guidance, warnings for tests that are too short or too long.

Stack: Python · Streamlit · scipy · numpy · plotly. Deployed on Streamlit Community Cloud.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
streamlit run app.py
```

## Tests

```powershell
pytest -v
```

`tests/test_stats.py` checks `stats.py` against reference implementations in
**statsmodels** and **scipy**. Any function that isn't written yet (missing, or raising
`NotImplementedError`) is **skipped**, not failed, so the suite tracks progress.

## `stats.py` interface

The app and tests expect these functions. Convention: **A = control, B = variant**, and a
positive z or lift means B beats A. Rates and MDEs are fractions (`0.05`, not `5`).

| Function | Returns | Checked against |
|---|---|---|
| `sample_size_per_arm(baseline, mde, alpha=0.05, power=0.80, two_sided=True, mde_type="relative", n_arms=2)` | `int` users per arm, rounded up | `statsmodels` `NormalIndPower` + Cohen's h (±3%) |
| `two_proportion_ztest(conv_a, n_a, conv_b, n_b, two_sided=True)` | `(z, p_value)` with pooled SE; one-sided tests B > A | `statsmodels` `proportions_ztest` |
| `diff_confidence_interval(conv_a, n_a, conv_b, n_b, alpha=0.05)` | `(low, high)` for `p_b − p_a`, unpooled Wald | `confint_proportions_2indep(method="wald", compare="diff")` |
| `relative_lift_ci(conv_a, n_a, conv_b, n_b, alpha=0.05)` | `(low, high)` for `p_b / p_a − 1`, log-ratio (delta method) | `confint_proportions_2indep(method="log", compare="ratio")` − 1 |
| `srm_check(observed, expected_ratios)` | `(chi2, p_value)`; ratios need not sum to 1 | `scipy.stats.chisquare` |

Notes on the choices baked into the tests:

- **Multiple arms:** `n_arms > 2` applies a Bonferroni correction, α / (n_arms − 1), for each
  variant-vs-control comparison.
- **Sample size tolerance:** statsmodels uses the arcsine (Cohen's h) approximation, while
  the textbook pooled/unpooled normal formula differs from it by about 1%. Either passes.
- **Bad inputs:** `sample_size_per_arm` should raise `ValueError` when the baseline isn't in
  (0, 1), the target rate falls outside (0, 1), or the MDE is 0.

## Deploy to Streamlit Community Cloud

1. Push this repo to GitHub (public, or private with Streamlit access granted).
2. Go to [share.streamlit.io](https://share.streamlit.io), click **Create app** and choose the repo,
   the branch and `app.py`.
3. Pick a Python version (3.11+) under *Advanced settings*. Cloud installs `requirements.txt`
   only; the dev dependencies (pytest, statsmodels) aren't needed at runtime.
4. Deploy. Every push to the branch redeploys the app.
