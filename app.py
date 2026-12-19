"""A/B Test Calculator: Streamlit UI.

All statistics live in stats.py. This file only collects inputs, calls
stats.py, and turns the numbers into charts and plain English.
"""

import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import tracking

try:
    import stats
except ImportError:
    stats = None

st.set_page_config(page_title="A/B Test Calculator", page_icon="🧪", layout="wide")


# ---------------------------------------------------------------------------
# Event tracking (Week 3). Off unless TRACKING_ENDPOINT is set in Streamlit secrets,
# so local runs send nothing.
# ---------------------------------------------------------------------------
def _tracking_endpoint():
    try:
        return st.secrets.get("TRACKING_ENDPOINT")
    except Exception:  # no secrets file
        return None


TRACKING_ENDPOINT = _tracking_endpoint()
tracker = tracking.streamlit_tracker(TRACKING_ENDPOINT, title="A/B Test Calculator")
tracker.track_once("page", "Page Viewed", {"path": "/", "title": "A/B Test Calculator", "page_type": "calculator"})
tracker.track_once("opened", "Calculator Opened", {"entry_point": tracker.entry_point})

SRM_THRESHOLD = 0.001  # conventional cut-off: SRM checks run on every test, so be strict
REPO_URL = "https://github.com/danish13-stack/ab-test-calculator"


def repo_link():
    """The GitHub link, through the collector's tracked redirect when tracking is on.

    A markdown link can't run code when clicked, so the collector records
    "Notebook Clicked" and then forwards the visitor to GitHub.
    """
    if not TRACKING_ENDPOINT or "/v1/batch" not in TRACKING_ENDPOINT:
        return REPO_URL
    base = TRACKING_ENDPOINT.rsplit("/v1/batch", 1)[0]
    return f"{base}/v1/r/ab_calculator_github?pmt_aid={tracker.anonymous_id}&pmt_sid={tracker.session_id}"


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


def fmt_p(p):
    return f"{p:.4f}" if p >= 1e-4 else f"{p:.1e}"


def verdict_card(kind, title, body, next_step):
    """A big, unmissable result box. kind: 'good', 'bad' or 'unclear'."""
    bg, fg, icon = {
        "good": ("#E7F6EC", "#1E7A43", "✅"),
        "bad": ("#FDECEC", "#B42318", "⛔"),
        "unclear": ("#EEF2FF", "#3347B0", "🤷"),
    }[kind]
    st.markdown(
        f"""
<div style="background:{bg}; border-left:8px solid {fg}; border-radius:12px; padding:20px 24px; margin:4px 0 20px;">
  <div style="font-size:1.7rem; font-weight:700; color:{fg}; line-height:1.25;">{icon} {title}</div>
  <div style="font-size:1.05rem; color:#1F2430; margin-top:10px; line-height:1.5;">{body}</div>
  <div style="font-size:1.05rem; color:#1F2430; margin-top:10px; line-height:1.5;"><b>What to do next:</b> {next_step}</div>
</div>
""",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Sidebar: jargon buster
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("📖 Jargon buster")
    st.markdown(
        """
**A / B**: the old version (A) and the new version (B).

**Conversion**: the yes/no action you care about: a sign-up, a purchase, a click.

**Conversion rate**: conversions ÷ visitors. 200 sign-ups from 4,000 visitors = 5%.

**Smallest improvement worth detecting** (also called *MDE*): the smallest gain that would be worth shipping. Not what you *hope* for.

**Significance level (α)**: how often you accept being fooled by luck. 0.05 = 1 time in 20.

**Power**: your chance of spotting a real improvement if there is one. 80% is standard.

**p-value**: how likely a gap this big would be if B made no difference. Smaller = less likely to be luck.

**Likely range** (*confidence interval*): where the true improvement probably lies.

**Peeking**: checking results early and stopping on the first "win". It makes false wins far more likely.

**Split check** (*SRM*): did each version get the share of visitors you planned? If not, something is broken.
"""
    )
    st.divider()
    st.markdown(
        "**Works for** any yes/no result: sign-ups, purchases, clicks, email opens, users who stay.\n\n"
        "**Not for** amounts like revenue per user or time on page."
    )
    st.markdown(f"[Code and full guide on GitHub]({repo_link()})")

# ---------------------------------------------------------------------------
# Header + onboarding
# ---------------------------------------------------------------------------
st.title("🧪 A/B Test Calculator")
st.markdown(
    "#### Find out if your change really worked, or if it was just luck.\n"
    "Free, no sign-up. Works for any yes/no result: sign-ups, purchases, clicks, email opens."
)

with st.expander("👋 New here? Read this 1-minute guide first", expanded=True):
    why, how, data = st.columns(3, gap="large")
    with why:
        st.markdown(
            """
**Why use it**
- **Don't get fooled by luck.** Some difference between A and B always shows up by chance. This tells you whether yours is real.
- **Plan before you start.** Know how many visitors you need and how many days to run, so you don't stop too early.
- **Catch broken tests.** Spot a bad traffic split before it gives you a fake win.
"""
        )
    with how:
        st.markdown(
            """
**How to use it: 3 steps**
1. **① Plan:** before the test, enter today's conversion rate and your daily visitors. You get the number of visitors needed and how long to run.
2. **② Check the split:** while it runs, enter how many visitors each version got.
3. **③ Read results:** when the planned number is reached, enter visitors and conversions for A and B. Read the big coloured box.
"""
        )
    with data:
        st.markdown(
            """
**Example: testing a new sign-up page**

From your analytics (e.g. Google Analytics), for each version:
- **Visitors:** unique people who *saw* that version
- **Conversions:** how many of them signed up

Count people, not page views, and use the same dates for A and B.

The numbers already filled in are a worked example: try them, then swap in yours.
"""
        )

plan_tab, srm_tab, results_tab = st.tabs(["① Plan your test", "② Check the split", "③ Read your results"])

# ---------------------------------------------------------------------------
# ① Plan
# ---------------------------------------------------------------------------
with plan_tab:
    st.markdown("**Use this before you start.** It tells you how many visitors you need and how long to run the test.")
    left, right = st.columns([1, 2], gap="large")

    with left:
        baseline = st.number_input(
            "Your conversion rate today (%)", min_value=0.01, max_value=99.99, value=5.0, step=0.1,
            help="What share of visitors do the thing today. Example: 200 sign-ups from 4,000 visitors = 5%.",
        ) / 100
        mde_type = st.radio(
            "How do you want to describe the improvement?",
            ["relative", "absolute"],
            horizontal=True,
            format_func=lambda s: "% better" if s == "relative" else "Percentage points",
            help="'% better': 10% better than 5% is 5.5%. 'Percentage points': +0.5 points on 5% is also 5.5%. "
                 "Most people use '% better'.",
        )
        if mde_type == "relative":
            mde = st.number_input(
                "Smallest improvement worth detecting (% better)",
                min_value=0.1, max_value=500.0, value=10.0, step=0.5,
                help="The smallest gain that would be worth shipping. Smaller = more visitors needed.",
            ) / 100
            target = baseline * (1 + mde)
        else:
            mde = st.number_input(
                "Smallest improvement worth detecting (percentage points)",
                min_value=0.01, max_value=50.0, value=0.5, step=0.05,
                help="The smallest gain that would be worth shipping, e.g. 0.5 means 5% → 5.5%.",
            ) / 100
            target = baseline + mde
        daily_traffic = st.number_input(
            "Visitors per day (all versions combined)", min_value=1, value=5_000, step=500,
            help="How many people reach the page or feature you're testing each day.",
        )

        with st.expander("⚙️ Advanced settings (leave as they are if unsure)"):
            alpha = st.select_slider(
                "Significance level (α)", [0.01, 0.025, 0.05, 0.10], value=0.05,
                help="How often you accept being fooled by luck. 0.05 = 1 in 20. The standard choice.",
            )
            power = st.select_slider(
                "Power", [0.70, 0.80, 0.85, 0.90, 0.95], value=0.80,
                help="Chance of spotting a real improvement if there is one. 0.80 is standard.",
            )
            two_sided = st.radio(
                "Check for…", ["Better or worse", "Better only"], horizontal=True,
                help="'Better or worse' also catches changes that hurt. Recommended.",
            ) == "Better or worse"
            n_arms = st.number_input(
                "Number of versions (including the original)", min_value=2, max_value=8, value=2,
                help="2 for a normal A/B test. 3 if you're testing A vs B vs C.",
            )

    with right:
        try:
            n_per_arm = call(
                "sample_size_per_arm", baseline, mde, alpha=alpha, power=power,
                two_sided=two_sided, mde_type=mde_type, n_arms=int(n_arms),
            )
        except NotReady as e:
            st.info(f"{e} Implement it to see the sample size and power curve.")
            n_per_arm = None
        except ValueError as e:
            st.error(f"Please check your inputs: {e}")
            n_per_arm = None

        if n_per_arm is not None:
            # Fires when the visitor changes the inputs, not for the pre-filled example.
            tracker.track_change(
                "plan", "Sample Size Calculated",
                {"baseline_rate": float(baseline), "mde": float(mde), "mde_type": mde_type, "alpha": float(alpha),
                 "power": float(power), "sample_size_per_arm": int(math.ceil(n_per_arm))},
                inputs=(baseline, mde_type, mde, daily_traffic, alpha, power, two_sided, int(n_arms)),
            )
            total = n_per_arm * n_arms
            days = math.ceil(total / daily_traffic)
            run_days = max(days, 7)
            weeks = math.ceil(run_days / 7)

            st.success(
                f"#### 👉 Show each version to **{fmt_int(n_per_arm)} visitors**\n"
                f"That's {fmt_int(total)} in total. At {fmt_int(daily_traffic)} visitors a day, run the test for "
                f"**{weeks} full week{'s' if weeks != 1 else ''}** ({days} day{'s' if days != 1 else ''} minimum, "
                f"rounded up to whole weeks so every weekday is included)."
            )
            st.markdown(
                f"This plan can spot a change from **{fmt_pct(baseline)}** to **{fmt_pct(target)}** "
                f"({fmt_pct(target / baseline - 1, 1, signed=True)} better)."
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Visitors per version", fmt_int(n_per_arm))
            m2.metric("Total visitors", fmt_int(total))
            m3.metric("Minimum days", f"{days}")

            if n_arms > 2:
                st.caption(
                    f"Testing {n_arms - 1} new versions against the original means more chances to be fooled "
                    f"by luck, so each comparison uses a stricter bar (α = {alpha / (n_arms - 1):.4f})."
                )
            if days < 7:
                st.info(
                    "The maths says under a week, but run for at least one full week anyway. "
                    "People behave differently on weekends."
                )
            elif days > 56:
                st.warning(
                    "That's longer than 8 weeks, and long tests get muddied by seasons and returning visitors. "
                    "Try a bigger 'smallest improvement', or test on a busier page."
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
                x_label = ("Smallest improvement worth detecting (% better)" if mde_type == "relative"
                           else "Smallest improvement worth detecting (percentage points)")
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=xs, y=ys_arr, mode="lines", name="Visitors per version",
                    line=dict(width=3, color="#4C6FFF"),
                    customdata=days_arr,
                    hovertemplate="%{x:.2f}% better<br>%{y:,.0f} visitors per version<br>%{customdata:.0f} days<extra></extra>",
                ))
                fig.add_trace(go.Scatter(
                    x=[mde * 100], y=[n_per_arm], mode="markers", name="Your plan",
                    marker=dict(size=12, color="#FF6B4C"),
                    hovertemplate="Your plan<br>%{y:,.0f} visitors per version<extra></extra>",
                ))
                fig.update_layout(
                    title="Smaller improvements need far more visitors",
                    xaxis_title=x_label, yaxis_title="Visitors per version", yaxis_type="log",
                    height=420, margin=dict(l=10, r=10, t=50, b=10),
                    legend=dict(orientation="h", y=-0.2),
                )
                st.plotly_chart(fig, width="stretch")
                st.caption("Hover over the line to see other options. Looking for an improvement half as big "
                           "needs about 4× the visitors.")

    with st.expander("🎯 How do I choose the smallest improvement worth detecting?"):
        st.markdown(
            """
- **It's the smallest gain worth acting on, not the one you hope for.** Ask: *what's the smallest
  improvement that would pay for building and maintaining this change?*
- **Check what your traffic allows.** If you can only run the test for 4 weeks, hover over the chart
  to find the smallest improvement you can detect in that time.
- **Be realistic.** Small design changes rarely lift results by more than 5%. Planning for 20% just
  because it needs fewer visitors means a real but smaller win will be missed.
- **Say which kind you mean.** "10% better" on a 2% rate is 2.2%, only 0.2 percentage points.
"""
        )

# ---------------------------------------------------------------------------
# ② Check the split
# ---------------------------------------------------------------------------
with srm_tab:
    st.markdown(
        "**Use this while the test runs, and before you read results.** "
        "Did each version get the share of visitors you planned? If not, something is probably broken "
        "(a redirect bug, tracking that fails on one version, bots filtered unevenly), and the results "
        "can't be trusted."
    )
    k = st.number_input("Number of versions", min_value=2, max_value=8, value=2, key="srm_k",
                        help="2 for a normal A/B test.")
    cols = st.columns(int(k))
    observed, planned = [], []
    for i, col in enumerate(cols):
        label = "Version A (original)" if i == 0 else f"Version {chr(ord('A') + i)}"
        with col:
            st.markdown(f"**{label}**")
            planned.append(st.number_input(
                "Planned share (%)", min_value=0.1, max_value=100.0, value=round(100 / k, 2), key=f"srm_plan_{i}",
                help="The share of visitors this version should get. 50 for a normal 50/50 test.",
            ))
            observed.append(st.number_input(
                "Actual visitors", min_value=0, value=10_000 + (150 if i == 1 else 0), key=f"srm_obs_{i}",
                help="How many unique visitors actually saw this version so far.",
            ))

    if abs(sum(planned) - 100) > 0.5:
        st.caption(f"Planned shares add up to {sum(planned):.1f}%; they'll be scaled to 100%.")

    try:
        chi2, srm_p = call("srm_check", observed, planned)
    except NotReady as e:
        st.info(f"{e} Implement it to run the check.")
    except ValueError as e:
        st.error(f"Please check your inputs: {e}")
    else:
        total = sum(observed)
        expected = [p / sum(planned) * total for p in planned]
        if srm_p < SRM_THRESHOLD:
            verdict_card(
                "bad", "The split looks broken",
                f"The visitor counts are too far from your plan to be chance (p = {fmt_p(srm_p)}). "
                "Something is sending visitors unevenly or losing some of them.",
                "don't trust the results yet. Check your test setup and tracking, fix the cause, then restart the test.",
            )
        else:
            verdict_card(
                "good", "The split looks fine",
                f"The visitor counts are close enough to your plan (p = {fmt_p(srm_p)}). Small differences like "
                "this happen by chance.",
                "carry on. When you reach the planned number of visitors, go to ③ Read your results.",
            )

        names = ["A (original)"] + [f"{chr(ord('A') + i)}" for i in range(1, int(k))]
        fig = go.Figure([
            go.Bar(name="Expected", x=names, y=expected, marker_color="#C9D1FF"),
            go.Bar(name="Actual", x=names, y=observed, marker_color="#4C6FFF"),
        ])
        fig.update_layout(barmode="group", height=320, yaxis_title="Visitors",
                          margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch")
        with st.expander("🔬 Details for the stats-minded"):
            st.markdown(
                f"Chi-square goodness-of-fit test: χ² = {chi2:.3f}, p = {fmt_p(srm_p)}. "
                f"The alarm only fires below p = {SRM_THRESHOLD}, because this check runs on every test and "
                "a 0.05 cut-off would raise false alarms too often."
            )


# ---------------------------------------------------------------------------
# ③ Read results
# ---------------------------------------------------------------------------
def results_panel(n_a, conv_a, n_b, conv_b, r_alpha, r_two_sided, planned_n, planned_split_b):
    if conv_a > n_a or conv_b > n_b:
        st.error("Conversions can't be more than visitors. Please check your numbers.")
        return

    p_a, p_b = conv_a / n_a, conv_b / n_b
    lift = p_b / p_a - 1 if p_a > 0 else float("nan")

    # Peeking guardrail comes first: it changes how to read everything below.
    if planned_n and min(n_a, n_b) < planned_n:
        pct_done = min(n_a, n_b) / planned_n
        st.warning(
            f"**You're checking early.** Only {pct_done:.0%} of the planned visitors are in. "
            "Results bounce around at the start, and stopping on an early \"win\" makes a false win much "
            "more likely. Use this as a sneak peek, and decide only once the planned number is reached."
        )

    # Split guardrail: a broken split invalidates the comparison.
    srm_broken = False
    try:
        _, srm_p = call("srm_check", [n_a, n_b], [1 - planned_split_b, planned_split_b])
        if srm_p < SRM_THRESHOLD:
            srm_broken = True
            share_b = n_b / (n_a + n_b)
            st.error(
                f"**The split looks broken.** B got {share_b:.1%} of visitors instead of the planned "
                f"{planned_split_b:.0%}. That usually means a bug in the test setup or tracking. "
                "Don't trust the result below until you've found the cause."
            )
    except NotReady:
        pass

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

    # --- Plain-English verdict, shown first ---
    significant = p_value < r_alpha
    range_text = (
        f" The real difference is probably somewhere between <b>{fmt_pct(rel_ci[0], 1, True)}</b> and "
        f"<b>{fmt_pct(rel_ci[1], 1, True)}</b>." if rel_ci else ""
    )
    rates = f"B converts at <b>{fmt_pct(p_b)}</b> vs <b>{fmt_pct(p_a)}</b> for A"
    if significant and lift > 0:
        verdict_card(
            "good", "B wins: the new version is better",
            f"{rates}, which is <b>{fmt_pct(lift, 1)} better</b>. A gap this big is unlikely to be luck "
            f"(p = {fmt_p(p_value)}).{range_text}",
            "roll out B. Keep an eye on the numbers after launch to confirm the gain holds.",
        )
    elif significant and lift < 0:
        verdict_card(
            "bad", "B loses: the new version is worse",
            f"{rates}, which is <b>{fmt_pct(-lift, 1)} worse</b>. A gap this big is unlikely to be luck "
            f"(p = {fmt_p(p_value)}).{range_text}",
            "keep A. Try to understand why B performed worse before testing a new idea.",
        )
    else:
        verdict_card(
            "unclear", "No clear winner",
            f"{rates}. A gap this size could easily be luck (p = {fmt_p(p_value)}).{range_text}",
            "this doesn't prove B makes no difference. If that range includes improvements you'd care "
            "about, the test needed more visitors: check ① Plan your test.",
        )

    if srm_broken:
        verdict = "srm_failed"
    elif significant:
        verdict = "significant_win" if lift > 0 else "significant_loss"
    else:
        verdict = "inconclusive"
    tracker.track_change(
        "results", "Test Result Analyzed",
        {"verdict": verdict, "srm_detected": srm_broken, "p_value": float(p_value), "total_n": int(n_a + n_b)},
        inputs=(n_a, conv_a, n_b, conv_b, r_alpha, r_two_sided, planned_n, planned_split_b),
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("A converts", fmt_pct(p_a))
    m2.metric("B converts", fmt_pct(p_b))
    m3.metric("B vs A", fmt_pct(lift, 1, signed=True) if p_a > 0 else "n/a")

    # --- Likely-range chart ---
    if rel_ci:
        fig = go.Figure()
        colour = "#2E9E5B" if rel_ci[0] > 0 else "#D64545" if rel_ci[1] < 0 else "#8A8FA3"
        fig.add_trace(go.Scatter(
            x=[lift * 100], y=["B vs A"], mode="markers",
            marker=dict(size=14, color=colour),
            error_x=dict(type="data", symmetric=False,
                         array=[(rel_ci[1] - lift) * 100], arrayminus=[(lift - rel_ci[0]) * 100],
                         thickness=3, width=10, color=colour),
            hovertemplate="Best guess: %{x:.2f}%<extra></extra>",
        ))
        fig.add_vline(x=0, line_dash="dash", line_color="#555", annotation_text="no difference",
                      annotation_position="top")
        fig.update_layout(
            title="How much better (or worse) is B? Best guess and likely range",
            xaxis_title="% difference, B vs A", height=240, showlegend=False,
            margin=dict(l=10, r=10, t=60, b=10),
        )
        st.plotly_chart(fig, width="stretch")
        st.caption("The dot is the best guess; the line is the likely range. If the whole line is to the right "
                   "of the dashed line, B is better. If it crosses the dashed line, the test can't tell yet.")

    with st.expander("🔬 Details for the stats-minded"):
        lines = [f"Two-proportion z-test: z = {z:.3f}, p = {fmt_p(p_value)} "
                 f"({'two-sided' if r_two_sided else 'one-sided, B > A'}, α = {r_alpha})."]
        if rel_ci:
            lines.append(f"{ci_level:.0%} CI on relative lift: {fmt_pct(rel_ci[0], 1, True)} to "
                         f"{fmt_pct(rel_ci[1], 1, True)} (log-ratio method).")
        if abs_ci:
            lines.append(f"Absolute difference: {(p_b - p_a) * 100:+.2f} percentage points "
                         f"({ci_level:.0%} CI {abs_ci[0] * 100:+.2f} to {abs_ci[1] * 100:+.2f}).")
        st.markdown("\n\n".join(lines))


with results_tab:
    st.markdown("**Use this when the test has finished.** Enter what happened to each version and read the big coloured box.")
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.markdown("**Version A (the original)**")
        a1, a2 = st.columns(2)
        n_a = a1.number_input("Visitors", min_value=1, value=10_000, key="n_a",
                              help="Unique people who saw version A.")
        conv_a = a2.number_input("Conversions", min_value=0, value=500, key="conv_a",
                                 help="How many of them did the thing: signed up, bought, clicked…")
        st.markdown("**Version B (the new one)**")
        b1, b2 = st.columns(2)
        n_b = b1.number_input("Visitors", min_value=1, value=10_000, key="n_b",
                              help="Unique people who saw version B.")
        conv_b = b2.number_input("Conversions", min_value=0, value=570, key="conv_b",
                                 help="How many of them did the thing: signed up, bought, clicked…")
        planned_n = st.number_input(
            "Planned visitors per version (from ① Plan)", min_value=0, value=0, step=1_000,
            help="Enter the number from the Plan tab and we'll warn you if you're checking too early. "
                 "Leave at 0 if you didn't plan one.",
        )

        with st.expander("⚙️ Advanced settings (leave as they are if unsure)"):
            r_alpha = st.select_slider(
                "Significance level (α)", [0.01, 0.025, 0.05, 0.10], value=0.05, key="r_alpha",
                help="How often you accept being fooled by luck. 0.05 = 1 in 20.",
            )
            r_two_sided = st.radio(
                "Check for…", ["Better or worse", "Better only"], horizontal=True, key="r_sided",
                help="'Better or worse' also catches a version that hurts. Recommended.",
            ) == "Better or worse"
            planned_split_b = st.number_input(
                "Planned % of visitors sent to B", min_value=1.0, max_value=99.0, value=50.0, step=1.0,
                help="50 for a normal 50/50 test. Used to check the split looks right.",
            ) / 100

    with right:
        results_panel(n_a, conv_a, n_b, conv_b, r_alpha, r_two_sided, planned_n, planned_split_b)
