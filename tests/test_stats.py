"""Check stats.py against reference implementations in statsmodels / scipy.

Interface contract (see README "stats.py interface"):

    sample_size_per_arm(baseline, mde, alpha=0.05, power=0.80,
                        two_sided=True, mde_type="relative", n_arms=2) -> int
    two_proportion_ztest(conv_a, n_a, conv_b, n_b, two_sided=True) -> (z, p_value)
    diff_confidence_interval(conv_a, n_a, conv_b, n_b, alpha=0.05) -> (low, high)
    relative_lift_ci(conv_a, n_a, conv_b, n_b, alpha=0.05) -> (low, high)
    srm_check(observed, expected_ratios) -> (chi2, p_value)

Convention: A is control, B is the variant. Positive z / lift means B beats A.
"""

import math

import pytest
from scipy import stats as sps
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    proportion_effectsize,
    proportions_ztest,
)

# ---------------------------------------------------------------------------
# Sample size
# ---------------------------------------------------------------------------
# statsmodels solves sample size with Cohen's h (arcsine transform). The
# textbook normal-approximation formula gives slightly different numbers, so
# we allow a small relative tolerance rather than demanding exact equality.
SAMPLE_SIZE_RTOL = 0.03


def reference_n(baseline, target, alpha, power, two_sided, n_arms=2):
    comparisons = n_arms - 1  # each variant vs control, Bonferroni
    h = proportion_effectsize(target, baseline)
    n = NormalIndPower().solve_power(
        effect_size=abs(h),
        alpha=alpha / comparisons,
        power=power,
        ratio=1.0,
        alternative="two-sided" if two_sided else "larger",
    )
    return n


@pytest.mark.parametrize(
    "baseline, rel_mde, alpha, power, two_sided",
    [
        (0.10, 0.10, 0.05, 0.80, True),
        (0.05, 0.20, 0.05, 0.80, True),
        (0.02, 0.15, 0.05, 0.90, True),
        (0.30, 0.05, 0.01, 0.80, True),
        (0.10, 0.10, 0.05, 0.80, False),
        (0.50, 0.04, 0.10, 0.95, False),
    ],
)
def test_sample_size_relative_matches_statsmodels(stats_fn, baseline, rel_mde, alpha, power, two_sided):
    n = stats_fn("sample_size_per_arm")(
        baseline, rel_mde, alpha=alpha, power=power, two_sided=two_sided, mde_type="relative"
    )
    expected = reference_n(baseline, baseline * (1 + rel_mde), alpha, power, two_sided)
    assert n == pytest.approx(expected, rel=SAMPLE_SIZE_RTOL)


def test_sample_size_absolute_matches_statsmodels(stats_fn):
    n = stats_fn("sample_size_per_arm")(0.10, 0.01, mde_type="absolute")
    expected = reference_n(0.10, 0.11, 0.05, 0.80, True)
    assert n == pytest.approx(expected, rel=SAMPLE_SIZE_RTOL)


def test_relative_and_absolute_mde_agree(stats_fn):
    f = stats_fn("sample_size_per_arm")
    # 10% relative on a 5% baseline == 0.5 percentage points absolute
    # allow 1 user of slack: 0.05 * 1.1 and 0.05 + 0.005 differ in the last float bit
    assert abs(f(0.05, 0.10, mde_type="relative") - f(0.05, 0.005, mde_type="absolute")) <= 1


def test_sample_size_is_integer_and_rounded_up(stats_fn):
    n = stats_fn("sample_size_per_arm")(0.10, 0.10)
    assert isinstance(n, int)
    expected = reference_n(0.10, 0.11, 0.05, 0.80, True)
    assert n >= math.floor(expected * (1 - SAMPLE_SIZE_RTOL))


def test_smaller_mde_needs_more_users(stats_fn):
    f = stats_fn("sample_size_per_arm")
    assert f(0.10, 0.05) > f(0.10, 0.10) > f(0.10, 0.20)


def test_one_sided_needs_fewer_users(stats_fn):
    f = stats_fn("sample_size_per_arm")
    assert f(0.10, 0.10, two_sided=False) < f(0.10, 0.10, two_sided=True)


def test_more_power_needs_more_users(stats_fn):
    f = stats_fn("sample_size_per_arm")
    assert f(0.10, 0.10, power=0.90) > f(0.10, 0.10, power=0.80)


@pytest.mark.parametrize("n_arms", [3, 4])
def test_multiple_arms_bonferroni(stats_fn, n_arms):
    n = stats_fn("sample_size_per_arm")(0.10, 0.10, n_arms=n_arms)
    expected = reference_n(0.10, 0.11, 0.05, 0.80, True, n_arms=n_arms)
    assert n == pytest.approx(expected, rel=SAMPLE_SIZE_RTOL)
    assert n > stats_fn("sample_size_per_arm")(0.10, 0.10, n_arms=2)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(baseline=0.0, mde=0.1),
        dict(baseline=1.0, mde=0.1),
        dict(baseline=0.6, mde=0.8),  # target rate 1.08 > 1
        dict(baseline=0.1, mde=0.0),
    ],
)
def test_sample_size_rejects_bad_inputs(stats_fn, kwargs):
    with pytest.raises(ValueError):
        stats_fn("sample_size_per_arm")(**kwargs)


# ---------------------------------------------------------------------------
# Two-proportion z-test
# ---------------------------------------------------------------------------
RESULTS_CASES = [
    # conv_a, n_a, conv_b, n_b
    (500, 10_000, 560, 10_000),
    (1_200, 24_000, 1_150, 23_800),
    (45, 1_000, 70, 1_050),
    (3_000, 100_000, 3_000, 100_000),
]


@pytest.mark.parametrize("conv_a, n_a, conv_b, n_b", RESULTS_CASES)
@pytest.mark.parametrize("two_sided", [True, False])
def test_ztest_matches_statsmodels(stats_fn, conv_a, n_a, conv_b, n_b, two_sided):
    z, p = stats_fn("two_proportion_ztest")(conv_a, n_a, conv_b, n_b, two_sided=two_sided)
    # Put B first so statsmodels' z = (p_b - p_a) / pooled SE, matching our sign.
    ref_z, ref_p = proportions_ztest(
        [conv_b, conv_a], [n_b, n_a], alternative="two-sided" if two_sided else "larger"
    )
    assert z == pytest.approx(ref_z, abs=1e-9)
    assert p == pytest.approx(ref_p, abs=1e-9)


def test_ztest_sign_convention(stats_fn):
    z, _ = stats_fn("two_proportion_ztest")(100, 1000, 150, 1000)
    assert z > 0, "B converting better than A should give positive z"


# ---------------------------------------------------------------------------
# Confidence intervals
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("conv_a, n_a, conv_b, n_b", RESULTS_CASES)
@pytest.mark.parametrize("alpha", [0.05, 0.10])
def test_diff_ci_matches_statsmodels_wald(stats_fn, conv_a, n_a, conv_b, n_b, alpha):
    low, high = stats_fn("diff_confidence_interval")(conv_a, n_a, conv_b, n_b, alpha=alpha)
    ref_low, ref_high = confint_proportions_2indep(
        conv_b, n_b, conv_a, n_a, method="wald", compare="diff", alpha=alpha
    )
    assert low == pytest.approx(ref_low, abs=1e-9)
    assert high == pytest.approx(ref_high, abs=1e-9)


@pytest.mark.parametrize("conv_a, n_a, conv_b, n_b", RESULTS_CASES)
def test_relative_lift_ci_matches_statsmodels_log_ratio(stats_fn, conv_a, n_a, conv_b, n_b):
    low, high = stats_fn("relative_lift_ci")(conv_a, n_a, conv_b, n_b, alpha=0.05)
    ref_low, ref_high = confint_proportions_2indep(
        conv_b, n_b, conv_a, n_a, method="log", compare="ratio", alpha=0.05
    )
    assert low == pytest.approx(ref_low - 1, abs=1e-9)
    assert high == pytest.approx(ref_high - 1, abs=1e-9)


def test_relative_lift_ci_contains_point_estimate(stats_fn):
    conv_a, n_a, conv_b, n_b = 500, 10_000, 560, 10_000
    low, high = stats_fn("relative_lift_ci")(conv_a, n_a, conv_b, n_b)
    lift = (conv_b / n_b) / (conv_a / n_a) - 1
    assert low < lift < high


# ---------------------------------------------------------------------------
# Sample ratio mismatch
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "observed, ratios",
    [
        ([10_000, 10_000], [0.5, 0.5]),
        ([10_000, 10_400], [0.5, 0.5]),
        ([5_000, 5_100, 4_950], [1 / 3, 1 / 3, 1 / 3]),
        ([9_000, 1_050], [0.9, 0.1]),
    ],
)
def test_srm_matches_scipy_chisquare(stats_fn, observed, ratios):
    chi2, p = stats_fn("srm_check")(observed, ratios)
    total = sum(observed)
    ref = sps.chisquare(observed, f_exp=[r * total for r in ratios])
    assert chi2 == pytest.approx(ref.statistic, abs=1e-9)
    assert p == pytest.approx(ref.pvalue, abs=1e-12)


def test_srm_accepts_unnormalised_ratios(stats_fn):
    f = stats_fn("srm_check")
    assert f([9_000, 1_050], [90, 10]) == pytest.approx(f([9_000, 1_050], [0.9, 0.1]))


def test_srm_flags_obvious_mismatch(stats_fn):
    _, p = stats_fn("srm_check")([10_000, 9_000], [0.5, 0.5])
    assert p < 0.001
