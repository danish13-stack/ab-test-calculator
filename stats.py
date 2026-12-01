"""Statistics for the A/B test calculator.

Conventions: A = control, B = variant. Rates and MDEs are fractions (0.05, not 5).
A positive z or lift means B beats A.

Sample size uses the same method as the Waze churn case study
(statsmodels' proportion_effectsize + NormalIndPower, i.e. Cohen's h), written
out with scipy so tests/ can check it against statsmodels independently.
"""

import math

from scipy import stats as sps


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------
def _check_rate(name, p):
    if not 0 < p < 1:
        raise ValueError(f"{name} must be between 0 and 1 (exclusive), got {p:g}")


def _check_counts(label, conv, n):
    if n <= 0:
        raise ValueError(f"{label}: users must be positive")
    if not 0 <= conv <= n:
        raise ValueError(f"{label}: conversions must be between 0 and users")


# ---------------------------------------------------------------------------
# Sample size
# ---------------------------------------------------------------------------
def cohens_h(p1, p2):
    """Effect size between two proportions on the arcsine scale.

    h = 2·asin(√p1) − 2·asin(√p2). The arcsine transform makes the variance of a
    proportion roughly 1/(4n) whatever p is, so one formula works for any baseline.
    """
    return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))


def sample_size_per_arm(baseline, mde, alpha=0.05, power=0.80, two_sided=True,
                        mde_type="relative", n_arms=2):
    """Users needed in each arm to detect `mde` with the given α and power.

    mde_type="relative": target = baseline × (1 + mde), e.g. 0.10 = +10% lift.
    mde_type="absolute": target = baseline + mde, e.g. 0.005 = +0.5 pp.
    A negative mde (e.g. a 10% *drop* in churn) works too: only its size matters.

    With n_arms > 2, each variant is compared with control, so α is split
    across the (n_arms − 1) comparisons (Bonferroni).

    n per arm = 2 · ((z_α + z_β) / h)²,  rounded up.
    """
    _check_rate("baseline", baseline)
    if mde == 0:
        raise ValueError("MDE can't be 0: no test can detect a zero effect")
    if mde_type == "relative":
        target = baseline * (1 + mde)
    elif mde_type == "absolute":
        target = baseline + mde
    else:
        raise ValueError(f"mde_type must be 'relative' or 'absolute', got {mde_type!r}")
    _check_rate("target rate (baseline + MDE)", target)
    _check_rate("alpha", alpha)
    _check_rate("power", power)
    if n_arms < 2:
        raise ValueError("need at least 2 arms")

    alpha_per_comparison = alpha / (n_arms - 1)
    tail = alpha_per_comparison / 2 if two_sided else alpha_per_comparison
    z_alpha = sps.norm.ppf(1 - tail)
    z_beta = sps.norm.ppf(power)

    h = abs(cohens_h(target, baseline))
    n = 2 * ((z_alpha + z_beta) / h) ** 2
    return int(math.ceil(n))


# ---------------------------------------------------------------------------
# Reading results
# ---------------------------------------------------------------------------
def two_proportion_ztest(conv_a, n_a, conv_b, n_b, two_sided=True):
    """Two-proportion z-test with pooled SE. Returns (z, p_value).

    Under H0 both arms share one rate, so the SE uses the pooled rate:
        z = (p_b − p_a) / √(p̄(1 − p̄)(1/n_a + 1/n_b))
    One-sided tests H1: B > A.
    """
    _check_counts("Control", conv_a, n_a)
    _check_counts("Variant", conv_b, n_b)
    p_a, p_b = conv_a / n_a, conv_b / n_b
    pooled = (conv_a + conv_b) / (n_a + n_b)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    if se == 0:
        raise ValueError("Every user (or no user) converted in both arms, so there's nothing to test")
    z = (p_b - p_a) / se
    p_value = 2 * sps.norm.sf(abs(z)) if two_sided else sps.norm.sf(z)
    return z, p_value


def diff_confidence_interval(conv_a, n_a, conv_b, n_b, alpha=0.05):
    """CI for the absolute difference p_b − p_a (unpooled Wald).

    No H0 is assumed here, so each arm keeps its own variance:
        SE = √(p_a(1 − p_a)/n_a + p_b(1 − p_b)/n_b)
    """
    _check_counts("Control", conv_a, n_a)
    _check_counts("Variant", conv_b, n_b)
    p_a, p_b = conv_a / n_a, conv_b / n_b
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    z = sps.norm.ppf(1 - alpha / 2)
    diff = p_b - p_a
    return diff - z * se, diff + z * se


def relative_lift_ci(conv_a, n_a, conv_b, n_b, alpha=0.05):
    """CI for the relative lift p_b / p_a − 1 (log-ratio, delta method).

    A ratio's sampling distribution is skewed, so build the CI on log(p_b / p_a)
    and transform back:
        Var(log ratio) ≈ 1/conv_b − 1/n_b + 1/conv_a − 1/n_a
    """
    _check_counts("Control", conv_a, n_a)
    _check_counts("Variant", conv_b, n_b)
    if conv_a == 0 or conv_b == 0:
        raise ValueError("Relative lift needs at least one conversion in each arm")
    log_ratio = math.log((conv_b / n_b) / (conv_a / n_a))
    se = math.sqrt(1 / conv_b - 1 / n_b + 1 / conv_a - 1 / n_a)
    z = sps.norm.ppf(1 - alpha / 2)
    return math.exp(log_ratio - z * se) - 1, math.exp(log_ratio + z * se) - 1


# ---------------------------------------------------------------------------
# Sample ratio mismatch
# ---------------------------------------------------------------------------
def srm_check(observed, expected_ratios):
    """Chi-square goodness-of-fit: does the traffic split match the plan?

    expected_ratios can be shares in any units (0.5/0.5, 50/50, 90/10); they're
    normalised. Returns (chi2, p_value) with k − 1 degrees of freedom.
    """
    if len(observed) != len(expected_ratios):
        raise ValueError("observed and expected_ratios need one entry per arm")
    if len(observed) < 2:
        raise ValueError("need at least 2 arms")
    if any(r <= 0 for r in expected_ratios):
        raise ValueError("planned shares must be positive")
    if any(o < 0 for o in observed):
        raise ValueError("observed counts can't be negative")
    total = sum(observed)
    if total == 0:
        raise ValueError("no users observed")

    ratio_sum = sum(expected_ratios)
    expected = [r / ratio_sum * total for r in expected_ratios]
    chi2 = sum((o - e) ** 2 / e for o, e in zip(observed, expected))
    p_value = sps.chi2.sf(chi2, df=len(observed) - 1)
    return chi2, p_value
