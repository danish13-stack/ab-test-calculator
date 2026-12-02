# 🧪 A/B Test Calculator

**🚀 Try it live: [ab-test-calculator-danish130.streamlit.app](https://ab-test-calculator-danish130.streamlit.app/)**

**Plan an A/B test, read its results, and avoid the classic mistakes. No statistics degree needed.**

This is Week 1 of my Martech build series. It has two parts:

| | What it is | Who it's for |
|---|---|---|
| **Part 1: the calculator** ([`app.py`](app.py)) | A web app where you type in numbers and get answers: how many users you need, whether your result is real, and whether your traffic split is broken | Anyone running experiments: PMs, marketers, analysts |
| **Part 2: the case study** ([`part 2/`](part%202/)) | A Jupyter notebook that uses the same maths end to end on real data (Waze users) | Anyone who wants to see the whole process with real numbers |

Built with Python, Streamlit, scipy, numpy and plotly. The app deploys to Streamlit Community Cloud.

---

## Contents

1. [What is an A/B test? (in 60 seconds)](#1-what-is-an-ab-test-in-60-seconds)
2. [What the calculator does](#2-what-the-calculator-does)
3. [Key ideas in plain English](#3-key-ideas-in-plain-english)
4. [Part 2: the Waze case study](#4-part-2-the-waze-case-study)
5. [Getting started (step by step)](#5-getting-started-step-by-step)
6. [How the project is organised](#6-how-the-project-is-organised)
7. [How the maths works (short version)](#7-how-the-maths-works-short-version)
8. [Tests: how we know the maths is right](#8-tests-how-we-know-the-maths-is-right)
9. [Deploying the app online](#9-deploying-the-app-online)
10. [Common mistakes this project protects you from](#10-common-mistakes-this-project-protects-you-from)
11. [Limitations](#11-limitations)

---

## 1. What is an A/B test? (in 60 seconds)

You want to know whether a change helps, say a new checkout button. Instead of guessing, you:

1. **Split your users at random** into two groups.
   - **Group A (control)** sees the current version.
   - **Group B (variant)** sees the new version.
2. **Measure** what share of each group does the thing you care about (buys, signs up, stays). This share is the **conversion rate**.
3. **Compare.** If B does better, is that because the new button really works, or just luck?

That last question is where statistics comes in. Even with two identical buttons, the two groups will never
convert at exactly the same rate; random noise always creates a small gap. An A/B test tells you whether
the gap you see is **bigger than noise** usually produces.

> **Example:** 10,000 people saw each version. 500 bought with A (5.0%), 570 bought with B (5.7%).
> Is B really better? The calculator says yes: a gap that big would be very unlikely if the buttons were the same.

---

## 2. What the calculator does

The app has three tabs, one for each stage of a test.

### 📐 Tab 1: Plan a test (*before* you start)

**Question it answers:** *"How many users do I need, and how long will the test take?"*

You enter:

| Input | What it means | Example |
|---|---|---|
| Baseline conversion rate | How your page converts today | 5% |
| Minimum detectable effect (MDE) | The smallest improvement worth finding | 10% better (relative) or +0.5 points (absolute) |
| Significance level (α) | How often you're willing to be fooled by luck | 0.05 = 1 in 20 |
| Power | How often you want to catch a real improvement | 80% |
| One- or two-sided | Check only "is B better?" or "is B better *or* worse?" | Two-sided (safer) |
| Number of arms | How many versions, including the original | 2 (A and B) |
| Daily traffic | Eligible visitors per day, all groups combined | 5,000 |

You get back:

- **Users per arm** and **total users** needed
- **Test duration** in days, rounded up to full weeks (so every weekday is included)
- A **power curve**: a chart showing how the number of users you need grows as the effect you want to detect gets smaller
- Warnings if the test is **under a week** (too short to cover weekly patterns) or **over 8 weeks** (results get muddied by seasonality and returning users)
- A short guide on **how to pick an MDE**

### 📊 Tab 2: Read results (*after* the test)

**Question it answers:** *"Did B really win?"*

You enter users and conversions for each group. You get:

- Each group's **conversion rate** and the **lift** (how much better or worse B did)
- The **p-value**, which tells you how likely a gap this big is from luck alone
- A **confidence interval**: a believable range for the true effect, shown as a chart
- A **plain-English verdict**, for example *"B beats A"*, *"B is worse"* or *"No significant difference, but that's not proof of no effect"*
- **Automatic warnings** if you're checking early (peeking) or if the traffic split looks broken

### ⚖️ Tab 3: SRM check (*during and after*)

**Question it answers:** *"Did the traffic split actually work?"*

If you planned 50/50 but got 10,000 vs 9,000 users, something is probably broken: a redirect bug, bots being filtered
unevenly, or tracking that fails on one version. This is called a **Sample Ratio Mismatch (SRM)**, and it makes
the test's result untrustworthy. The tab tests whether your observed split matches the plan and shows
expected vs. actual counts in a chart.

---

## 3. Key ideas in plain English

| Term | Plain meaning |
|---|---|
| **Control / Variant** | The current version (A) and the new version (B) |
| **Conversion rate** | Share of users who did the thing you care about: conversions ÷ users |
| **Baseline** | Your conversion rate today, before any change |
| **Lift** | How much better B did than A, as a percentage of A. 5% → 5.7% is a +14% lift |
| **Relative vs absolute** | 5% → 5.5% is **+10% relative** (10% of 5%) or **+0.5 percentage points (pp) absolute**. Always say which one you mean |
| **MDE (Minimum Detectable Effect)** | The smallest improvement you'd care about. Not what you *expect*, but what's *worth acting on* |
| **α (alpha) / significance level** | Your tolerance for false alarms. α = 0.05 means a 5% chance of declaring a winner when nothing changed |
| **Power** | Your chance of spotting a real improvement of MDE size. 80% power means you catch it 8 times out of 10 |
| **p-value** | "If B were no different from A, how likely is a gap at least this big?" Below α means the result is unlikely to be luck |
| **Statistically significant** | The p-value is below α |
| **Confidence interval (CI)** | A range that plausibly contains the true effect. If it includes zero, you can't rule out "no effect" |
| **One-sided / two-sided** | Two-sided checks for better *and* worse; one-sided only checks one direction (fewer users, but blind to harm) |
| **Arms** | The groups in a test. A/B = 2 arms, A/B/C = 3 |
| **Bonferroni correction** | With more variants there are more chances to get fooled by luck, so α is split between the comparisons |
| **SRM (Sample Ratio Mismatch)** | The groups didn't get the share of traffic you planned, a sign that something is broken |
| **Peeking** | Checking results before the planned sample is reached and stopping on the first "win". It greatly increases false alarms |
| **z-score** | How many "units of normal noise" the gap between A and B is. Bigger means less likely to be luck |
| **Standard error (SE)** | How much a number would wobble from chance alone. Bigger samples mean smaller wobble |

---

## 4. Part 2: the Waze case study

📓 **Notebook:** [`part 2/waze_nudge_ab_test.ipynb`](part%202/waze_nudge_ab_test.ipynb)

My earlier [Waze churn case study](https://github.com/danish13-stack/waze-churn-pm-case-study) found which
Waze users are likely to stop using the app (**churn**). Its recommended next step was an A/B test:
*send likely churners a cheap in-app nudge, keep a "holdout" group that gets nothing, and see if churn drops.*

Part 2 plans and analyses that experiment from start to finish, using the same maths as the calculator.

### What the notebook does, step by step

| Step | What happens | Why it matters |
|---|---|---|
| 1. Get the data | Downloads the Waze dataset (~15,000 users, one month) from Kaggle automatically | No manual download needed |
| 2. Check the data | Drops 700 users with no churn label; 14,299 left, 17.7% churned | Can't learn from users whose outcome is unknown |
| 3. Choose who gets the nudge | Simple rule: flag users who drove on **10 days or fewer**. It catches 73% of churners by flagging 44% of users | Defines who's in the test |
| 4. Find the true baseline | Churn among *flagged* users is **29%**, not 17.7% | Using the wrong baseline gives the wrong sample size |
| 5. Size the test | Detecting a 10% drop needs **3,680 users per group, ~35 days** | One month alone only gives 74% power |
| 6. Run the test (simulated) | Real flagged users, randomly split, with an *assumed* nudge effect | The dataset has no real experiment (see the note below) |
| 7. Check the split (SRM) | Passes. Then a fake logging bug is added, and SRM catches it | Shows why you check the split *before* the result |
| 8. Read the result | Churn 28.8% → 25.4%, **−12%** (95% CI −18% to −5%), p = 0.0009 | The full statistical readout |
| 9. Translate for the business | **~29 nudges per user kept** | Turns a p-value into a cost decision |
| 10. Show the danger of peeking | Checking daily and stopping early raises false alarms from **5% to 29%** | Why you commit to the planned sample |
| 11. Wrap up | PM decisions, limitations, summary and a draft LinkedIn post | Ready to share |

> **Important:** the dataset contains no real experiment, so the result in step 6 is **simulated**. It uses real
> flagged users plus one stated assumption: the nudge keeps 15% of users who would have churned. The goal is to
> show the *method* and the *decisions*, not to claim the nudge works.

Charts are saved to [`part 2/charts/`](part%202/charts/):

| Chart | Shows |
|---|---|
| `01_flagging_rule.png` | How many churners you catch vs. how many users you nudge |
| `02_power_curve.png` | Users needed for each effect size |
| `03_result_ci.png` | The result with its confidence interval |
| `04_peeking.png` | How the p-value wanders, and how peeking inflates false alarms |

---

## 5. Getting started (step by step)

### Step 1: Install Python

Download **Python 3.11 or newer** from [python.org](https://www.python.org/downloads/).
On Windows, tick **"Add Python to PATH"** during install. Check it worked:

```powershell
python --version
```

### Step 2: Get the code

```powershell
git clone https://github.com/danish13-stack/ab-test-calculator.git
cd ab-test-calculator
```

### Step 3: Create a virtual environment

A virtual environment keeps this project's packages separate from everything else on your computer.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

(On Mac/Linux: `source .venv/bin/activate`.) Your prompt should now start with `(.venv)`.

### Step 4: Install the packages

```powershell
pip install -r requirements-dev.txt
```

### Step 5: Run the calculator

```powershell
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. Change any input and the results update instantly.
Press `Ctrl+C` in the terminal to stop it.

### Step 6 (optional): Run the Part 2 notebook

```powershell
pip install -r "part 2/requirements.txt"
```

```powershell
jupyter notebook "part 2/waze_nudge_ab_test.ipynb"
```

In Jupyter, choose **Run → Run All Cells**. The first run downloads the dataset (~0.5 MB); no Kaggle account is needed.

---

## 6. How the project is organised

```
ab-test-calculator/
├── app.py                  ← the web app (screens, charts, warnings)
├── stats.py                ← all the statistics (sample size, tests, intervals)
├── tests/
│   ├── conftest.py         ← test setup
│   └── test_stats.py       ← checks stats.py against trusted libraries
├── part 2/
│   ├── waze_nudge_ab_test.ipynb   ← end-to-end case study notebook
│   ├── charts/             ← charts saved by the notebook
│   ├── data/               ← dataset, downloaded on first run (not in git)
│   ├── requirements.txt    ← packages for the notebook
│   └── README.md
├── .streamlit/config.toml  ← app theme and settings
├── requirements.txt        ← packages the app needs to run
└── requirements-dev.txt    ← extra packages for testing
```

**Why split `app.py` and `stats.py`?** `stats.py` only does maths: numbers in, numbers out. `app.py` only
handles what you see. Keeping them apart means the maths can be tested on its own, and the screens can
change without any risk of breaking a calculation.

---

## 7. How the maths works (short version)

All of it lives in [`stats.py`](stats.py). Each function has a comment explaining its formula.

| Function | What it answers | How, in one line |
|---|---|---|
| `sample_size_per_arm` | How many users per group? | Measures the gap between the baseline and target rates (Cohen's h), then n = 2 × ((z_α + z_β) ÷ h)² |
| `two_proportion_ztest` | Is the gap bigger than luck? | Gap ÷ expected noise = z, then the p-value from the bell curve |
| `diff_confidence_interval` | Plausible range for the gap in points | Gap ± 1.96 × noise (for 95%) |
| `relative_lift_ci` | Plausible range for the % lift | Same idea, calculated on a log scale because ratios are lopsided |
| `srm_check` | Does the split match the plan? | Chi-square test: adds up how far each group's count is from what was expected |

**The single most useful fact:** the number of users you need grows with **1 ÷ MDE²**.
Want to detect an effect half as big? You need about **four times** as many users. The power curve chart shows this.

All of these methods assume each user either converts or doesn't, users act independently, and there are
enough conversions in each group (at least ~10). That holds for most website and app tests.

---

## 8. Tests: how we know the maths is right

```powershell
pytest -v
```

The 46 tests in [`tests/test_stats.py`](tests/test_stats.py) compare every function in `stats.py` against
**statsmodels** and **scipy**, two widely trusted statistics libraries. They also check common-sense rules:

- A smaller MDE needs more users
- More power needs more users
- A one-sided test needs fewer users than a two-sided one
- Nonsense inputs (a 120% conversion rate, a zero MDE) are rejected with a clear error

If a function in `stats.py` is missing or unfinished, its tests are **skipped** instead of failing, so you
can build it one function at a time.

---

## 9. Deploying the app online

[Streamlit Community Cloud](https://share.streamlit.io) hosts Streamlit apps for free.

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**.
3. Choose your repo, your branch, and `app.py` as the main file.
4. Under **Advanced settings**, pick Python 3.11 or newer.
5. Click **Deploy**. You'll get a public link, and every push to the branch updates the app.

Streamlit Cloud only installs `requirements.txt`; the testing packages aren't needed to run the app.

---

## 10. Common mistakes this project protects you from

| Mistake | What goes wrong | How the project helps |
|---|---|---|
| **Stopping as soon as it looks significant** | Checking often and stopping on the first "win" can push false alarms from 5% to around 30% | Peeking warning in the app; simulation in Part 2 |
| **Ignoring a broken split** | Bugs that drop users from one group can fake a big win | SRM check in the app and in Part 2 |
| **Picking the MDE to fit your traffic** | You plan for a 20% lift because that's what your traffic allows, but real effects are smaller, so the test can't detect them | MDE guidance and power curve |
| **Using the wrong baseline** | Sizing on the overall rate when the test only includes a subgroup | Part 2 shows the overall rate (17.7%) vs. the test group's (29%) |
| **Reading "not significant" as "no effect"** | A small test can miss real effects | The verdict shows the confidence interval and says so explicitly |
| **Running for less than a week** | Weekday and weekend users behave differently | Duration warning |
| **Testing many variants without correction** | More variants means more chances of a lucky "winner" | Bonferroni correction for 3+ arms |

---

## 11. Limitations

- **Yes/no metrics only.** The calculator handles conversion-style metrics (did they buy or not). Metrics like
  revenue per user or time on page need different methods (e.g. a t-test).
- **Fixed-horizon tests.** The maths assumes you look at the result once, at the end. If you need to check
  continuously, use a sequential testing method.
- **Users, not sessions.** Each user should be counted once. Counting page views or sessions as if they were
  independent makes results look more certain than they are.
- **Part 2's outcome is simulated.** It shows the method on real users but an assumed nudge effect.
