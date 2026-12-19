"""Unit tests for Singleton DatabaseManager and Strategy classes."""
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from database import DatabaseManager
from services.planner_service import calculate_gpa, detect_timetable_conflicts
from services.strategies import (
    BufferGapConflictStrategy,
    PassingOnlyGPAStrategy,
    StrictOverlapStrategy,
    WeightedGPAStrategy,
)


def test_database_manager_is_thread_safe_singleton():
    DatabaseManager.reset_instance()
    instances = []

    def grab():
        instances.append(DatabaseManager.get_instance())

    threads = [threading.Thread(target=grab) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(instances) == 8
    first = DatabaseManager()
    assert all(inst is first for inst in instances)


def test_gpa_strategies_diverge_on_failing_grades():
    records = [
        {"credits_earned": 3, "grade_points": 4.0},
        {"credits_earned": 3, "grade_points": 0.0},
    ]
    assert calculate_gpa(records, WeightedGPAStrategy()) == (2.0, 6)
    assert calculate_gpa(records, PassingOnlyGPAStrategy()) == (4.0, 3)


def test_conflict_strategies_handle_back_to_back_transition_gap():
    meetings = [
        {"section_id": 1, "section_code": "01", "course_code": "CSAI 201", "day": "Monday", "start_time": "09:00", "end_time": "10:30"},
        {"section_id": 2, "section_code": "01", "course_code": "MATH 205", "day": "Monday", "start_time": "10:35", "end_time": "12:00"},
    ]
    assert detect_timetable_conflicts(meetings, StrictOverlapStrategy()) == []
    gap_conflicts = detect_timetable_conflicts(meetings, BufferGapConflictStrategy(min_gap_minutes=10))
    assert len(gap_conflicts) == 1
    assert gap_conflicts[0]["overlap"] == "gap 5 min (< 10 min)"


def test_buffer_gap_strategy_rejects_negative_gap():
    with pytest.raises(ValueError):
        BufferGapConflictStrategy(min_gap_minutes=-1)
