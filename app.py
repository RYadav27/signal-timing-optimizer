"""
app.py

Streamlit UI for the Traffic Signal Timing Optimizer.

Run with:
    streamlit run app.py
"""

import streamlit as st
import matplotlib.pyplot as plt

from webster import Movement, run_webster_analysis
from los import evaluate_intersection_los, intersection_average_delay, \
    los_from_delay, LOS_DESCRIPTIONS

st.set_page_config(page_title="Signal Timing Optimizer", layout="centered")

st.title("🚦 Traffic Signal Timing Optimizer")
st.caption("Webster's Method + simplified HCM Level of Service estimate")

st.markdown(
    """
    Enter the critical movement volumes for each phase of a signalized
    intersection. This tool computes the optimal cycle length and
    green-time splits using **Webster's Method**, then estimates
    delay and Level of Service (LOS) per the **Highway Capacity
    Manual (HCM 6th Ed.)** framework.
    """
)

with st.sidebar:
    st.header("Global Inputs")
    n_phases = st.number_input("Number of critical phases", min_value=2,
                                max_value=8, value=4, step=1)
    lost_time = st.number_input("Lost time per phase (sec)", min_value=1.0,
                                 value=4.0, step=0.5)
    default_sat_flow = st.number_input("Default saturation flow (veh/hr/lane)",
                                        min_value=1000, value=1800, step=50)
    default_phf = st.slider("Peak Hour Factor (PHF)", 0.70, 1.00, 0.92, 0.01)

st.header("Phase / Movement Inputs")

movements = []
cols_header = st.columns([2, 2, 2, 1])
cols_header[0].markdown("**Movement name**")
cols_header[1].markdown("**Volume (veh/hr)**")
cols_header[2].markdown("**Lanes**")
cols_header[3].markdown("**Sat. flow**")

for i in range(int(n_phases)):
    c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
    name = c1.text_input(f"name_{i}", value=f"Phase {i+1}", label_visibility="collapsed")
    volume = c2.number_input(f"vol_{i}", min_value=0, value=400, step=25,
                              label_visibility="collapsed")
    lanes = c3.number_input(f"lanes_{i}", min_value=1, value=1, step=1,
                             label_visibility="collapsed")
    sat_flow = c4.number_input(f"sat_{i}", min_value=1000, value=default_sat_flow,
                                step=50, label_visibility="collapsed")
    movements.append(Movement(name=name, volume=volume, saturation_flow=sat_flow,
                               lanes=lanes, phf=default_phf))

if st.button("Calculate Signal Timing", type="primary"):
    try:
        result = run_webster_analysis(movements, lost_time_per_phase=lost_time)
    except ValueError as e:
        st.error(str(e))
    else:
        st.success(f"Optimal Cycle Length: **{result.cycle_length} sec**")

        c1, c2 = st.columns(2)
        c1.metric("Total Lost Time (L)", f"{result.total_lost_time} sec")
        c2.metric("Sum of Critical Flow Ratios (Y)",
                   f"{result.sum_critical_flow_ratios}")

        st.subheader("Phase Green Times")
        for m, g in zip(result.movements, result.phase_greens):
            st.write(f"**{m.name}**: {g} sec green "
                     f"(v/s = {round(m.flow_ratio, 3)})")

        # Phase diagram
        fig, ax = plt.subplots(figsize=(8, 1.5))
        start = 0
        for m, g in zip(result.movements, result.phase_greens):
            ax.barh(0, g, left=start, height=0.5, edgecolor="black")
            ax.text(start + g / 2, 0, m.name, ha="center", va="center", fontsize=8)
            start += g + lost_time
        ax.set_xlim(0, result.cycle_length)
        ax.set_yticks([])
        ax.set_xlabel("Time (sec)")
        ax.set_title("Phase Diagram")
        st.pyplot(fig)

        # LOS analysis
        st.subheader("Level of Service (simplified HCM estimate)")
        names = [m.name for m in result.movements]
        ratios = [m.flow_ratio for m in result.movements]
        volumes = [m.volume for m in result.movements]

        los_results = evaluate_intersection_los(
            names, result.cycle_length, result.phase_greens, ratios
        )

        for r in los_results:
            delay_display = "∞ (oversaturated)" if r.delay_sec == float("inf") else f"{r.delay_sec} sec"
            st.write(
                f"**{r.name}** — v/c: {r.v_over_c} | delay: {delay_display} "
                f"| LOS: **{r.los}** ({LOS_DESCRIPTIONS[r.los]})"
            )

        try:
            avg_delay = intersection_average_delay(los_results, volumes)
            overall_los = los_from_delay(avg_delay)
            st.info(
                f"**Intersection average delay:** {avg_delay} sec/veh — "
                f"**Overall LOS: {overall_los}** ({LOS_DESCRIPTIONS[overall_los]})"
            )
        except ValueError as e:
            st.warning(f"Could not compute overall intersection LOS: {e}")

        if result.intersection_capacity_ratio >= 1:
            st.error(
                f"⚠ Intersection capacity ratio Xc = "
                f"{result.intersection_capacity_ratio} — intersection is "
                "operating at or beyond capacity."
            )

st.markdown("---")
st.caption(
    "Method: Webster, F.V. (1958), *Traffic Signal Settings*, Road Research "
    "Technical Paper No. 39. LOS thresholds: HCM 6th Edition, Exhibit 19-8. "
    "This tool provides a simplified educational estimate and should not "
    "replace a full HCM Chapter 19 operational analysis for design purposes."
)
