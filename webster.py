"""
webster.py

Implements Webster's Method for optimal traffic signal timing at a
signalized intersection.

Reference:
    Webster, F.V. (1958). "Traffic Signal Settings." Road Research
    Technical Paper No. 39, Road Research Laboratory, UK.
    Also summarized in FHWA's Traffic Signal Timing Manual (2008),
    Chapter 5.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Movement:
    """A single critical movement / phase input."""
    name: str
    volume: float          # veh/hr
    saturation_flow: float  # veh/hr/lane (pcphgpl), typically 1700-1900
    lanes: int = 1
    phf: float = 0.92       # peak hour factor

    @property
    def adjusted_volume(self) -> float:
        """Volume adjusted for peak hour factor."""
        return self.volume / self.phf

    @property
    def capacity(self) -> float:
        """Total saturation flow across all lanes for this movement."""
        return self.saturation_flow * self.lanes

    @property
    def flow_ratio(self) -> float:
        """v/s ratio for this movement."""
        return self.adjusted_volume / self.capacity


@dataclass
class SignalTimingResult:
    cycle_length: float
    total_lost_time: float
    sum_critical_flow_ratios: float
    intersection_capacity_ratio: float  # Xc
    phase_greens: List[float] = field(default_factory=list)
    movements: List[Movement] = field(default_factory=list)


def webster_cycle_length(critical_flow_ratios: List[float],
                          lost_time_per_phase: float,
                          n_phases: int) -> float:
    """
    Webster's optimal cycle length:

        C0 = (1.5 * L + 5) / (1 - Y)

    where:
        L = total lost time per cycle (sec) = lost_time_per_phase * n_phases
        Y = sum of critical flow ratios (v/s) across all phases

    Raises:
        ValueError if Y >= 1 (intersection is oversaturated; no cycle
        length can serve demand under Webster's assumptions).
    """
    if n_phases <= 0:
        raise ValueError("n_phases must be positive.")
    if any(y < 0 for y in critical_flow_ratios):
        raise ValueError("Flow ratios cannot be negative.")

    L = lost_time_per_phase * n_phases
    Y = sum(critical_flow_ratios)

    if Y >= 1:
        raise ValueError(
            f"Sum of critical flow ratios (Y={Y:.3f}) must be < 1. "
            "Intersection is oversaturated under these inputs."
        )

    C0 = (1.5 * L + 5) / (1 - Y)
    return round(C0, 1)


def phase_green_splits(cycle_length: float,
                        lost_time_per_phase: float,
                        critical_flow_ratios: List[float]) -> List[float]:
    """
    Allocate effective green time to each phase proportional to its
    flow ratio (standard Webster's green-split allocation):

        g_i = (y_i / Y) * (C - L)
    """
    n_phases = len(critical_flow_ratios)
    L = lost_time_per_phase * n_phases
    effective_green_total = cycle_length - L

    if effective_green_total <= 0:
        raise ValueError(
            "Cycle length is too short to cover total lost time."
        )

    Y = sum(critical_flow_ratios)
    if Y == 0:
        raise ValueError("Sum of flow ratios is zero; check input volumes.")

    greens = [(y / Y) * effective_green_total for y in critical_flow_ratios]
    return [round(g, 1) for g in greens]


def intersection_capacity_ratio(critical_flow_ratios: List[float],
                                 cycle_length: float,
                                 lost_time_per_phase: float,
                                 n_phases: int) -> float:
    """
    Xc = Y * C / (C - L)  -- a measure of overall intersection
    degree of saturation. Xc < 1 indicates the intersection is
    theoretically under capacity; values approaching or exceeding 1
    indicate an oversaturated / failing intersection.
    """
    L = lost_time_per_phase * n_phases
    Y = sum(critical_flow_ratios)
    return round(Y * cycle_length / (cycle_length - L), 3)


def run_webster_analysis(movements: List[Movement],
                          lost_time_per_phase: float = 4.0) -> SignalTimingResult:
    """
    Convenience wrapper: takes a list of Movement objects (one per
    critical phase) and returns a full SignalTimingResult.
    """
    if not movements:
        raise ValueError("At least one movement/phase is required.")

    n_phases = len(movements)
    ratios = [m.flow_ratio for m in movements]

    cycle = webster_cycle_length(ratios, lost_time_per_phase, n_phases)
    greens = phase_green_splits(cycle, lost_time_per_phase, ratios)
    xc = intersection_capacity_ratio(ratios, cycle, lost_time_per_phase, n_phases)

    return SignalTimingResult(
        cycle_length=cycle,
        total_lost_time=lost_time_per_phase * n_phases,
        sum_critical_flow_ratios=round(sum(ratios), 3),
        intersection_capacity_ratio=xc,
        phase_greens=greens,
        movements=movements,
    )
