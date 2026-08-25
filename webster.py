def webster_cycle_length(critical_flow_ratios, lost_time_per_phase, n_phases):
    """
    Webster's optimal cycle length formula:
    C0 = (1.5*L + 5) / (1 - Y)
    """
    L = lost_time_per_phase * n_phases          # total lost time
    Y = sum(critical_flow_ratios)                 # sum of critical v/s ratios
    if Y >= 1:
        raise ValueError("Sum of critical flow ratios must be < 1 (oversaturated).")
    C0 = (1.5 * L + 5) / (1 - Y)
    return round(C0, 1)

def phase_green_splits(cycle_length, lost_time_per_phase, critical_flow_ratios):
    """Allocate effective green time proportional to each phase's flow ratio."""
    L = lost_time_per_phase * len(critical_flow_ratios)
    effective_green_total = cycle_length - L
    Y = sum(critical_flow_ratios)
    greens = [(y / Y) * effective_green_total for y in critical_flow_ratios]
    return [round(g, 1) for g in greens]

def volume_to_flow_ratio(volume, phf, saturation_flow):
    """v/s ratio for one movement."""
    adjusted_volume = volume / phf
    return adjusted_volume / saturation_flow
