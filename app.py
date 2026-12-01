"""A/B Test Calculator: Streamlit UI.

All statistics live in stats.py. This file only collects inputs, calls
stats.py, and turns the numbers into charts and plain English.
"""

import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st

try:
    import stats
except ImportError:
    stats = None

st.set_page_config(page_title="A/B Test Calculator", page_icon="🧪", layout="wide")

SRM_THRESHOLD = 0.001  # conventional cut-off: SRM checks run on every test, so be strict


class NotReady(Exception):
    """A stats.py function hasn't been written yet."""


def call(name, *args, **kwargs):
    fn = getattr(stats, name, None) if stats else None
    if fn is None:
        raise NotReady(f"`{name}()` isn't in stats.py yet.")
    try:
        return fn(*args, **kwargs)
    except NotImplementedError:
        raise NotReady(f"`{name}()` in stats.py still raises NotImplementedError.")


def fmt_int(n):
    return f"{n:,.0f}"


def fmt_pct(x, digits=2, signed=False):
    return f"{x * 100:+.{digits}f}%" if signed else f"{x * 100:.{digits}f}%"


# ---------------------------------------------------------------------------
st.title("🧪 A/B Test Calculator")
st.caption("Plan a test, read the result, and check the traffic split, with guardrails for PMs.")

plan_tab, results_tab, srm_tab = st.tabs(["📐 Plan a test", "📊 Read results", "⚖️ SRM check"])

# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------
with plan_tab:
    left, right = st.columns([1, 2], gap="large")

    with left:
        baseline = st.number_input(
            "Baseline conversion rate (%)", min_value=0.01, max_value=99.99, value=5.0, step=0.1
        ) / 100
        mde_type = st.radio(
            "MDE is…",
            ["relative", "absolute"],
            horizontal=True,
            format_func=lambda s: "Relative lift (%)" if s == "relative" else "Absolute (pp)",
        )
        if mde_type == "relative":
            mde = st.number_input(
                "Minimum detectable effect (% relative lift)",
                min_value=0.1, max_value=500.0, value=10.0, step=0.5,
            ) / 100
            target = baseline * (1 + mde)
        else:
            mde = st.number_input(
                "Minimum detectable effect (percentage points)",
                min_value=0.01, max_value=50.0, value=0.5, step=0.05,
            ) / 100
            target = baseline + mde

        alpha = st.select_slider("Significance level (α)", [0.01, 0.025, 0.05, 0.10], value=0.05)
        power = st.select_slider("Power (1 − β)", [0.70, 0.80, 0.85, 0.90, 0.95], value=0.80)
        two_sided = st.radio("Hypothesis", ["Two-sided", "One-sided"], horizontal=True) == "Two-sided"
        n_arms = st.number_input("Number of arms (incl. control)", min_value=2, max_value=8, value=2)
        daily_traffic = st.number_input(
            "Eligible users per day (all arms combined)", min_value=1, value=5_000, step=500
        )

    with right:
        st.markdown(
            f"Detecting a move from **{fmt_pct(baseline)}** to **{fmt_pct(target)}** "
            f"({fmt_pct(target / baseline - 1, 1, signed=True)} relative, "
            f"{(target - baseline) * 100:+.2f} pp absolute)."
        )
        try:
            n_per_arm = call(
                "sample_size_per_arm", baseline, mde, alpha=alpha, power=power,
                two_sided=two_sided, mde_type=mde_type, n_arms=int(n_arms),
            )
        except NotReady as e:
            st.info(f"{e} Implement it to see the sample size and power curve.")
            n_per_arm = None
        except ValueError as e:
            st.error(f"Invalid inputs: {e}")
            n_per_arm = None

        if n_per_arm is not None:
            total = n_per_arm * n_arms
            days = math.ceil(total / daily_traffic)
            weeks = math.ceil(days / 7)

            m1, m2, m3 = st.columns(3)
            m1.metric("Users per arm", fmt_int(n_per_arm))
            m2.metric("Total users", fmt_int(total))
            m3.metric("Test duration", f"{days} days", f"≈ {weeks} full week{'s' if weeks != 1 else ''}",
                      delta_color="off")

            if n_arms > 2:
                st.caption(
                    f"With {n_arms - 1} variants vs control, α is split across comparisons "
                    f"(Bonferroni: α = {alpha / (n_arms - 1):.4f} per comparison)."
                )
            if days < 7:
                st.warning(
                    "Under a week. Run for at least one full week anyway so every weekday is "
                    "represented. Weekend users often behave differently."
                )
            elif days > 56:
                st.warning(
                    "Longer than 8 weeks. Expect cookie churn, seasonality and stakeholder "
                    "impatience. Consider a bigger MDE, a higher-traffic page, or a more "
                    "sensitive metric."
                )

            # --- Power curve: how sample size responds to the MDE you pick ---
            lo, hi = mde * 0.4, mde * 3
            if mde_type == "relative":
                hi = min(hi, (1 - baseline) / baseline * 0.99)
            else:
                hi = min(hi, (1 - baseline) * 0.99)
            grid = np.linspace(lo, hi, 40)
            xs, ys = [], []
            for m in grid:
                try:
                    ys.append(call(
                        "sample_size_per_arm", baseline, float(m), alpha=alpha, power=power,
                        two_sided=two_sided, mde_type=mde_type, n_arms=int(n_arms),
                    ))
                    xs.append(m * 100)
                except (ValueError, NotReady):
                    continue

            if xs:
                ys_arr = np.array(ys)
                days_arr = np.ceil(ys_arr * n_arms / daily_traffic)
                x_label = "MDE (% relative lift)" if mde_type == "relative" else "MDE (percentage points)"
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=xs, y=ys_arr, mode="lines", name="Users per arm",
                    line=dict(width=3, color="#4C6FFF"),
                    customdata=days_arr,
                    hovertemplate="MDE %{x:.2f}<br>%{y:,.0f} users/arm<br>%{customdata:.0f} days<extra></extra>",
                ))
                fig.add_trace(go.Scatter(
                    x=[mde * 100], y=[n_per_arm], mode="markers", name="Your plan",
                    marker=dict(size=12, color="#FF6B4C"),
                    hovertemplate="Your plan<br>%{y:,.0f} users/arm<extra></extra>",
                ))
                fig.update_layout(
                    title="Power curve: smaller effects cost a lot more traffic",
                    xaxis_title=x_label, yaxis_title="Users per arm", yaxis_type="log",
                    height=420, margin=dict(l=10, r=10, t=50, b=10),
                    legend=dict(orientation="h", y=-0.2),
                )
                st.plotly_chart(fig, use_container_width=True)
                st.caption("Halving the MDE roughly quadruples the sample size (n ∝ 1/MDE²).")

    with st.expander("🎯 How to pick an MDE"):
        st.markdown(
            """
- **The MDE isn't the effect you expect. It's the smallest effect worth acting on.**
  Ask: *what's the smallest lift that pays for building, shipping and maintaining this?*
- **Work backwards from traffic.** If the test can only run 4 weeks, read the power curve
  to see the smallest MDE you can afford. If that's bigger than any realistic effect,
  the test isn't worth running as designed.
- **Be honest about typical effects.** Mature products rarely see >5% relative lifts from
  UI changes. Planning for 20% because it fits the traffic budget just gives you
  an underpowered test.
- **Relative vs absolute:** a 10% relative lift on a 2% baseline is only 0.2 pp. Say which
  one you mean when you share the plan.
"""
        )

# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
def results_panel(n_a, conv_a, n_b, conv_b, r_alpha, r_two_sided, planned_n, planned_split_b):
    if conv_a > n_a or conv_b > n_b:
        st.error("Conversions can't exceed users.")
        return

    p_a, p_b = conv_a / n_a, conv_b / n_b
    lift = p_b / p_a - 1 if p_a > 0 else float("nan")

    # Peeking guardrail comes first: it changes how to read everything below.
    if planned_n and min(n_a, n_b) < planned_n:
        pct_done = min(n_a, n_b) / planned_n
        st.warning(
            f"**You're peeking.** Only {pct_done:.0%} of the planned sample is in. "
            "Checking early and stopping on the first significant result inflates the false-"
            "positive rate well above α (several peeks can push 5% to 20%+). Use this "
            "readout for sanity checks, not decisions, or switch to a sequential test."
        )

    # SRM guardrail: a broken split invalidates the comparison.
    try:
        _, srm_p = call("srm_check", [n_a, n_b], [1 - planned_split_b, planned_split_b])
        if srm_p < SRM_THRESHOLD:
            st.error(
                f"**Sample ratio mismatch** (p = {srm_p:.2g}). The traffic split doesn't match "
                "the plan, so assignment or logging is probably broken. Don't trust the "
                "result below until you've found out why."
            )
    except NotReady:
        pass

    m1, m2, m3 = st.columns(3)
    m1.metric("Control rate", fmt_pct(p_a))
    m2.metric("Variant rate", fmt_pct(p_b))
    m3.metric("Relative lift", fmt_pct(lift, 1, signed=True) if p_a > 0 else "n/a")

    try:
        z, p_value = call("two_proportion_ztest", conv_a, n_a, conv_b, n_b, two_sided=r_two_sided)
    except NotReady as e:
        st.info(f"{e} Implement it to see significance.")
        return
    except ValueError as e:
        st.error(str(e))
        return

    ci_level = 1 - r_alpha
    abs_ci = rel_ci = None
    try:
        abs_ci = call("diff_confidence_interval", conv_a, n_a, conv_b, n_b, alpha=r_alpha)
    except (NotReady, ValueError) as e:
        st.info(str(e))
    try:
        rel_ci = call("relative_lift_ci", conv_a, n_a, conv_b, n_b, alpha=r_alpha)
    except (NotReady, ValueError) as e:
        st.info(str(e))

    m4, m5, m6 = st.columns(3)
    m4.metric("z-score", f"{z:.3f}")
    m5.metric("p-value", f"{p_value:.4f}" if p_value >= 1e-4 else f"{p_value:.1e}")
    if rel_ci:
        m6.metric(f"{ci_level:.0%} CI on lift",
                  f"{fmt_pct(rel_ci[0], 1, True)} to {fmt_pct(rel_ci[1], 1, True)}")

    # --- Plain-English verdict ---
    significant = p_value < r_alpha
    ci_text = (
        f" The true relative lift is plausibly between **{fmt_pct(rel_ci[0], 1, True)}** and "
        f"**{fmt_pct(rel_ci[1], 1, True)}**." if rel_ci else ""
    )
    if significant and lift > 0:
        st.success(
            f"**B beats A.** The variant converts at {fmt_pct(p_b)} vs {fmt_pct(p_a)} "
            f"(p = {p_value:.4f} < α = {r_alpha}).{ci_text}"
        )
    elif significant and lift < 0:
        st.error(
            f"**B is worse than A.** The variant converts at {fmt_pct(p_b)} vs {fmt_pct(p_a)} "
            f"(p = {p_value:.4f} < α = {r_alpha}).{ci_text}"
        )
    else:
        st.info(
            f"**No significant difference** (p = {p_value:.4f} ≥ α = {r_alpha}). That's not "
            f"proof there's no effect: the test may just be too small to see it.{ci_text} "
            "If that range includes lifts you'd care about, the test was underpowered."
        )

    # --- CI chart ---
    if rel_ci:
        fig = go.Figure()
        colour = "#2E9E5B" if rel_ci[0] > 0 else "#D64545" if rel_ci[1] < 0 else "#8A8FA3"
        fig.add_trace(go.Scatter(
            x=[lift * 100], y=["B vs A"], mode="markers",
            marker=dict(size=14, color=colour),
            error_x=dict(type="data", symmetric=False,
                         array=[(rel_ci[1] - lift) * 100], arrayminus=[(lift - rel_ci[0]) * 100],
                         thickness=3, width=10, color=colour),
            hovertemplate="Lift %{x:.2f}%<extra></extra>",
        ))
        fig.add_vline(x=0, line_dash="dash", line_color="#555")
        fig.update_layout(
            title=f"Relative lift with {ci_level:.0%} confidence interval",
            xaxis_title="Relative lift (%)", height=220, showlegend=False,
            margin=dict(l=10, r=10, t=50, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)
    if abs_ci:
        st.caption(
            f"Absolute difference: {(p_b - p_a) * 100:+.2f} pp "
            f"({ci_level:.0%} CI {abs_ci[0] * 100:+.2f} to {abs_ci[1] * 100:+.2f} pp)."
        )


with results_tab:
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.markdown("**Control (A)**")
        a1, a2 = st.columns(2)
        n_a = a1.number_input("Users", min_value=1, value=10_000, key="n_a")
        conv_a = a2.number_input("Conversions", min_value=0, value=500, key="conv_a")
        st.markdown("**Variant (B)**")
        b1, b2 = st.columns(2)
        n_b = b1.number_input("Users", min_value=1, value=10_000, key="n_b")
        conv_b = b2.number_input("Conversions", min_value=0, value=570, key="conv_b")

        r_alpha = st.select_slider("Significance level (α)", [0.01, 0.025, 0.05, 0.10], value=0.05,
                                   key="r_alpha")
        r_two_sided = st.radio("Hypothesis", ["Two-sided", "One-sided (B > A)"], horizontal=True,
                               key="r_sided") == "Two-sided"
        planned_n = st.number_input(
            "Planned users per arm (0 if unknown)", min_value=0, value=0, step=1_000,
            help="From the Plan tab. Used to warn you about peeking.",
        )
        planned_split_b = st.number_input(
            "Planned % of traffic to B", min_value=1.0, max_value=99.0, value=50.0, step=1.0
        ) / 100

    with right:
        results_panel(n_a, conv_a, n_b, conv_b, r_alpha, r_two_sided, planned_n, planned_split_b)


# ---------------------------------------------------------------------------
# SRM
# ---------------------------------------------------------------------------
with srm_tab:
    st.markdown(
        "A **sample ratio mismatch** means the arms got a different share of traffic than "
        "planned. It's a sign of bugs in assignment, redirects, bot filtering or logging, and "
        "it invalidates the test. Check it before you look at conversion."
    )
    k = st.number_input("Number of arms", min_value=2, max_value=8, value=2, key="srm_k")
    cols = st.columns(int(k))
    observed, planned = [], []
    for i, col in enumerate(cols):
        label = "Control" if i == 0 else f"Variant {chr(ord('A') + i)}"
        with col:
            st.markdown(f"**{label}**")
            planned.append(st.number_input("Planned share (%)", min_value=0.1, max_value=100.0,
                                           value=round(100 / k, 2), key=f"srm_plan_{i}"))
            observed.append(st.number_input("Observed users", min_value=0,
                                            value=10_000 + (150 if i == 1 else 0), key=f"srm_obs_{i}"))

    if abs(sum(planned) - 100) > 0.5:
        st.caption(f"Planned shares sum to {sum(planned):.1f}%; they'll be normalised to 100%.")

    try:
        chi2, srm_p = call("srm_check", observed, planned)
    except NotReady as e:
        st.info(f"{e} Implement it to run the check.")
    except ValueError as e:
        st.error(str(e))
    else:
        c1, c2 = st.columns(2)
        c1.metric("χ² statistic", f"{chi2:.3f}")
        c2.metric("p-value", f"{srm_p:.4f}" if srm_p >= 1e-4 else f"{srm_p:.1e}")
        if srm_p < SRM_THRESHOLD:
            st.error(
                f"**SRM detected** (p < {SRM_THRESHOLD}). The split is very unlikely to be chance. "
                "Investigate before reading any results."
            )
        else:
            st.success(f"**No SRM** (p ≥ {SRM_THRESHOLD}). The observed split is consistent with the plan.")

        total = sum(observed)
        expected = [p / sum(planned) * total for p in planned]
        names = ["Control"] + [f"Variant {chr(ord('A') + i)}" for i in range(1, int(k))]
        fig = go.Figure([
            go.Bar(name="Expected", x=names, y=expected, marker_color="#C9D1FF"),
            go.Bar(name="Observed", x=names, y=observed, marker_color="#4C6FFF"),
        ])
        fig.update_layout(barmode="group", height=320, yaxis_title="Users",
                          margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Strict threshold (p < {SRM_THRESHOLD}) because SRM checks run on every test; "
                   "a 0.05 cut-off would cry wolf too often.")
