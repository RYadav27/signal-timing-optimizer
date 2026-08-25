"""
los.py

Level of Service (LOS) determination for signalized intersections,
based on control delay per vehicle, per the Highway Capacity Manual
(HCM 6th Edition), Exhibit 19-8.

LOS is a simplified proxy metric here (A-F) based on average control
delay in seconds/vehicle. This module also provides a simplified
delay estimate using the HCM uniform delay term, for illustration --
a full HCM analysis additionally requires incremental (random +
oversaturation) delay terms, which depend on analysis-period demand
and arrival type and are beyond this simplified tool's scope.
"""

from dataclasses import dataclass
from typing import List

# HCM 6th Edition control delay thresholds (sec/veh) -> LOS letter
LOS_THRESHOLDS = [
    (10, "A"),
    (20, "B"),
    (35, "C"),
    (55, "D"),
    (80, "E"),
    (float("inf"), "F"),
]

LOS_DESCRIPTIONS = {
    "A": "Free flow / minimal delay",
    "B": "Stable flow / minor delay",
    "C": "Stable flow / acceptable delay",
    "D": "Approaching unstable flow / noticeable delay",
    "E": "Unstable flow / significant delay, at or near capacity",
    "F": "Forced/breakdown flow / oversaturated, excessive delay",
}


def los_from_delay(control_delay_sec: float) -> str:
    """Map average control delay (sec/veh) to an HCM LOS letter grade."""
    if control_delay_sec < 0:
        raise ValueError("Control delay cannot be negative.")
    for threshold, letter in LOS_THRESHOLDS:
        if control_delay_sec <= threshold:
            return letter
    return "F"  # pragma: no cover — inf threshold above always catches this


def uniform_delay(cycle_length: float, green_time: float,
                   flow_ratio: float, capacity_ratio: float) -> float:
    """
    HCM uniform delay term (d1), simplified form:

        d1 = 0.5 * C * (1 - g/C)^2 / (1 - min(1, X) * g/C)

    where:
        C = cycle length (sec)
        g = effective green time for the movement (sec)
        X = v/c ratio for the movement (capacity_ratio), capped at 1.0
            for this term per HCM guidance

    Note: This is the uniform (Webster-derived) delay term only. It
    does not include HCM's incremental delay term (d2) for random /
    oversaturation effects, which requires additional inputs
    (analysis duration T, incremental delay calibration parameters
    k and I). Treat this as a first-order estimate, not a full HCM
    Chapter 19 operational analysis.
    """
    if cycle_length <= 0 or green_time <= 0:
        raise ValueError("Cycle length and green time must be positive.")
    if green_time > cycle_length:
        raise ValueError("Green time cannot exceed cycle length.")

    g_over_c = green_time / cycle_length
    X = min(1.0, capacity_ratio)

    numerator = 0.5 * cycle_length * (1 - g_over_c) ** 2
    denominator = 1 - X * g_over_c
    if denominator <= 0:
        # Movement is oversaturated within the cycle; delay is very high
        return float("inf")

    return round(numerator / denominator, 1)


@dataclass
class MovementLOS:
    name: str
    green_time: float
    v_over_c: float
    delay_sec: float
    los: str


def evaluate_intersection_los(movement_names: List[str],
                               cycle_length: float,
                               phase_greens: List[float],
                               flow_ratios: List[float]) -> List[MovementLOS]:
    """
    Compute per-movement uniform delay and LOS, then return a list of
    MovementLOS results (one per phase/movement), in the same order
    as the inputs.
    """
    if not (len(movement_names) == len(phase_greens) == len(flow_ratios)):
        raise ValueError("movement_names, phase_greens, and flow_ratios "
                          "must all be the same length.")

    results = []
    for name, g, y in zip(movement_names, phase_greens, flow_ratios):
        # v/c for the movement: y is v/s; c (capacity) proportion of cycle
        # devoted to green is g/C, so v/c = y / (g/C) = y*C/g
        v_over_c = round((y * cycle_length) / g, 3) if g > 0 else float("inf")
        delay = uniform_delay(cycle_length, g, y, v_over_c)
        los = los_from_delay(delay) if delay != float("inf") else "F"
        results.append(MovementLOS(name=name, green_time=g,
                                    v_over_c=v_over_c, delay_sec=delay, los=los))
    return results


def intersection_average_delay(movement_results: List[MovementLOS],
                                movement_volumes: List[float]) -> float:
    """
    Volume-weighted average control delay across all movements, used
    to assign a single overall intersection LOS letter.
    """
    if len(movement_results) != len(movement_volumes):
        raise ValueError("movement_results and movement_volumes must "
                          "be the same length.")
    total_volume = sum(movement_volumes)
    if total_volume == 0:
        raise ValueError("Total volume is zero; cannot compute weighted delay.")

    weighted_sum = sum(
        r.delay_sec * v for r, v in zip(movement_results, movement_volumes)
        if r.delay_sec != float("inf")
    )
    return round(weighted_sum / total_volume, 1)
