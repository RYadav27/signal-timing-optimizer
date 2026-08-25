"""
tests/test_webster.py

Unit tests for webster.py.

Run with:
    pytest tests/
"""

import sys
import os
import pytest

# Allow running `pytest` from the project root without packaging
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from webster import (
    Movement,
    webster_cycle_length,
    phase_green_splits,
    intersection_capacity_ratio,
    run_webster_analysis,
)


class TestMovement:
    def test_adjusted_volume(self):
        m = Movement(name="EB", volume=500, saturation_flow=1800, lanes=1, phf=0.9)
        assert m.adjusted_volume == pytest.approx(555.56, rel=1e-3)

    def test_capacity(self):
        m = Movement(name="EB", volume=500, saturation_flow=1800, lanes=2, phf=0.9)
        assert m.capacity == 3600

    def test_flow_ratio(self):
        m = Movement(name="EB", volume=900, saturation_flow=1800, lanes=1, phf=1.0)
        assert m.flow_ratio == pytest.approx(0.5)


class TestWebsterCycleLength:
    def test_basic_case(self):
        # Classic textbook example: Y = 0.5, L = 16 -> C0 = (1.5*16+5)/(1-0.5) = 58
        cycle = webster_cycle_length([0.2, 0.3], lost_time_per_phase=8, n_phases=2)
        assert cycle == pytest.approx(58.0)

    def test_oversaturated_raises(self):
        with pytest.raises(ValueError, match="oversaturated"):
            webster_cycle_length([0.6, 0.5], lost_time_per_phase=4, n_phases=2)

    def test_negative_ratio_raises(self):
        with pytest.raises(ValueError, match="negative"):
            webster_cycle_length([-0.1, 0.3], lost_time_per_phase=4, n_phases=2)

    def test_zero_phases_raises(self):
        with pytest.raises(ValueError, match="positive"):
            webster_cycle_length([0.3], lost_time_per_phase=4, n_phases=0)


class TestPhaseGreenSplits:
    def test_splits_sum_to_effective_green(self):
        ratios = [0.2, 0.3]
        cycle = 58.0
        lost_time = 8
        greens = phase_green_splits(cycle, lost_time, ratios)
        n_phases = len(ratios)
        expected_total = cycle - lost_time * n_phases
        assert sum(greens) == pytest.approx(expected_total, abs=0.2)

    def test_proportional_allocation(self):
        # Equal ratios should give equal green times
        ratios = [0.25, 0.25]
        greens = phase_green_splits(60, 5, ratios)
        assert greens[0] == pytest.approx(greens[1])

    def test_cycle_too_short_raises(self):
        with pytest.raises(ValueError, match="too short"):
            phase_green_splits(10, 8, [0.2, 0.3])

    def test_zero_sum_ratios_raises(self):
        with pytest.raises(ValueError, match="zero"):
            phase_green_splits(60, 4, [0.0, 0.0])


class TestIntersectionCapacityRatio:
    def test_capacity_ratio_calculation(self):
        xc = intersection_capacity_ratio([0.2, 0.3], cycle_length=58,
                                          lost_time_per_phase=8, n_phases=2)
        # Y=0.5, C=58, L=16 -> Xc = 0.5*58/(58-16) = 0.690...
        assert xc == pytest.approx(0.690, abs=0.005)


class TestRunWebsterAnalysis:
    def test_full_pipeline(self):
        movements = [
            Movement(name="NB", volume=500, saturation_flow=1800, lanes=1, phf=0.92),
            Movement(name="EB", volume=400, saturation_flow=1800, lanes=1, phf=0.92),
        ]
        result = run_webster_analysis(movements, lost_time_per_phase=4.0)

        assert result.cycle_length > 0
        assert len(result.phase_greens) == 2
        assert result.sum_critical_flow_ratios > 0
        assert result.intersection_capacity_ratio > 0

    def test_empty_movements_raises(self):
        with pytest.raises(ValueError, match="At least one"):
            run_webster_analysis([], lost_time_per_phase=4.0)
