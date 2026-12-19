"""Interchangeable calculation strategies for GPA and schedule conflicts."""
from abc import ABC, abstractmethod


def parse_time_to_minutes(hhmm: str) -> int:
    try:
        hours, minutes = map(int, hhmm.strip().split(":"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("Time must use HH:MM format") from exc
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError("Time is outside the valid 24-hour range")
    return hours * 60 + minutes


class GPAStrategy(ABC):
    @abstractmethod
    def compute(self, records: list[dict]) -> tuple[float | None, int]:
        raise NotImplementedError


class WeightedGPAStrategy(GPAStrategy):
    """Standard credit-weighted GPA across all graded courses with positive credits."""

    def compute(self, records: list[dict]) -> tuple[float | None, int]:
        credits_total, weighted_total = 0, 0.0
        for record in records:
            credits = int(record["credits_earned"])
            if credits <= 0:
                continue
            credits_total += credits
            weighted_total += credits * float(record["grade_points"])
        return (round(weighted_total / credits_total, 2), credits_total) if credits_total else (None, 0)


class PassingOnlyGPAStrategy(GPAStrategy):
    """GPA strategy that ignores failed (0.0 grade point) rows when reporting passing standing."""

    def compute(self, records: list[dict]) -> tuple[float | None, int]:
        passing = [r for r in records if float(r["grade_points"]) > 0.0]
        return WeightedGPAStrategy().compute(passing)


class ConflictDetectionStrategy(ABC):
    @abstractmethod
    def find_conflicts(self, meetings: list[dict]) -> list[dict]:
        raise NotImplementedError


class StrictOverlapStrategy(ConflictDetectionStrategy):
    """Flags any two distinct sections whose meeting times overlap on the same day."""

    def find_conflicts(self, meetings: list[dict]) -> list[dict]:
        conflicts = []
        for i, first in enumerate(meetings):
            for second in meetings[i + 1:]:
                if first["section_id"] == second["section_id"] or first["day"] != second["day"]:
                    continue
                a0, a1 = parse_time_to_minutes(first["start_time"]), parse_time_to_minutes(first["end_time"])
                b0, b1 = parse_time_to_minutes(second["start_time"]), parse_time_to_minutes(second["end_time"])
                if a0 >= a1 or b0 >= b1:
                    raise ValueError("Meeting start time must be before end time")
                if max(a0, b0) < min(a1, b1):
                    start = first["start_time"] if a0 >= b0 else second["start_time"]
                    end = first["end_time"] if a1 <= b1 else second["end_time"]
                    conflicts.append({
                        "day": first["day"],
                        "section_a": first.get("section_code", ""),
                        "course_a": first.get("course_code", ""),
                        "section_b": second.get("section_code", ""),
                        "course_b": second.get("course_code", ""),
                        "overlap": f"{start} - {end}",
                    })
        return conflicts


class BufferGapConflictStrategy(ConflictDetectionStrategy):
    """Flags overlapping meetings and back-to-back gaps shorter than min_gap_minutes."""

    def __init__(self, min_gap_minutes: int = 10):
        if min_gap_minutes < 0:
            raise ValueError("min_gap_minutes cannot be negative")
        self.min_gap_minutes = min_gap_minutes

    def find_conflicts(self, meetings: list[dict]) -> list[dict]:
        conflicts = []
        for i, first in enumerate(meetings):
            for second in meetings[i + 1:]:
                if first["section_id"] == second["section_id"] or first["day"] != second["day"]:
                    continue
                a0, a1 = parse_time_to_minutes(first["start_time"]), parse_time_to_minutes(first["end_time"])
                b0, b1 = parse_time_to_minutes(second["start_time"]), parse_time_to_minutes(second["end_time"])
                if a0 >= a1 or b0 >= b1:
                    raise ValueError("Meeting start time must be before end time")
                gap = max(a0, b0) - min(a1, b1)
                if gap < self.min_gap_minutes:
                    label = (
                        f"{first['start_time'] if a0 >= b0 else second['start_time']} - "
                        f"{first['end_time'] if a1 <= b1 else second['end_time']}"
                        if gap < 0
                        else f"gap {gap} min (< {self.min_gap_minutes} min)"
                    )
                    conflicts.append({
                        "day": first["day"],
                        "section_a": first.get("section_code", ""),
                        "course_a": first.get("course_code", ""),
                        "section_b": second.get("section_code", ""),
                        "course_b": second.get("course_code", ""),
                        "overlap": label,
                    })
        return conflicts
