import streamlit as st
from webster import webster_cycle_length, phase_green_splits, volume_to_flow_ratio

st.title("Traffic Signal Timing Optimizer (Webster's Method)")

n_phases = st.number_input("Number of phases", min_value=2, max_value=8, value=4)
lost_time = st.number_input("Lost time per phase (sec)", value=4.0)
phf = st.slider("Peak Hour Factor", 0.70, 1.0, 0.92)
sat_flow = st.number_input("Saturation flow rate (pcphgpl)", value=1800)

volumes = []
st.subheader("Critical Movement Volumes")
for i in range(n_phases):
    v = st.number_input(f"Phase {i+1} critical volume (veh/hr)", min_value=0, value=400, key=i)
    volumes.append(v)

if st.button("Calculate"):
    ratios = [volume_to_flow_ratio(v, phf, sat_flow) for v in volumes]
    cycle = webster_cycle_length(ratios, lost_time, n_phases)
    greens = phase_green_splits(cycle, lost_time, ratios)

    st.success(f"Optimal Cycle Length: {cycle} sec")
    for i, g in enumerate(greens):
        st.write(f"Phase {i+1} green time: {g} sec")
