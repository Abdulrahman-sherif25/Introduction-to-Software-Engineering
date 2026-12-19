"""Business rules for academic planning, GPA, and timetable validation."""
from collections import defaultdict

GRADE_SCALE = {
    "A+": 4.0,
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "C-": 1.7,
    "D+": 1.3,
    "D": 1.0,
    "F": 0.0,
}
DAYS_ORDER = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def parse_time_to_minutes(hhmm: str) -> int:
    try:
        hours, minutes = map(int, hhmm.strip().split(":"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("Time must use HH:MM format") from exc
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError("Time is outside the valid 24-hour range")
    return hours * 60 + minutes


def intervals_overlap(start_a: str, end_a: str, start_b: str, end_b: str) -> bool:
    a0, a1 = parse_time_to_minutes(start_a), parse_time_to_minutes(end_a)
    b0, b1 = parse_time_to_minutes(start_b), parse_time_to_minutes(end_b)
    if a0 >= a1 or b0 >= b1:
        raise ValueError("Meeting start time must be before end time")
    return max(a0, b0) < min(a1, b1)


def validate_prerequisites(course_repo, user_repo, student_id: int, course_id: int) -> list[str]:
    prereqs = course_repo.get_prerequisites_for_course(course_id)
    if not prereqs:
        return []
    records = user_repo.get_academic_records(student_id)
    best = {}
    for rec in records:
        cid, pts = rec["course_id"], float(rec["grade_points"])
        best[cid] = max(best.get(cid, float("-inf")), pts)
    missing = []
    for pr in prereqs:
        cid = pr["prerequisite_course_id"]
        if cid not in best:
            missing.append(f"{pr['code']} ({pr['title']}) - not completed")
        else:
            minimum = (pr["min_grade"] or "").strip().upper()
            if minimum in GRADE_SCALE:
                if best[cid] < GRADE_SCALE[minimum]:
                    missing.append(f"{pr['code']} - requires minimum grade {minimum}")
            elif best[cid] <= 0.0:
                missing.append(f"{pr['code']} ({pr['title']}) - passing grade required")
    return missing


def check_section_capacity(section_repo, section_id: int) -> tuple[bool, int, int]:
    section = section_repo.get_by_id(section_id)
    if not section:
        return False, 0, 0
    enrolled = section_repo.count_enrolled(section_id)
    capacity = int(section["capacity"])
    return enrolled < capacity, enrolled, capacity


def detect_timetable_conflicts(meetings: list[dict]) -> list[dict]:
    conflicts = []
    for i, a in enumerate(meetings):
        for b in meetings[i + 1:]:
            if a["section_id"] == b["section_id"] or a["day"] != b["day"]:
                continue
            if intervals_overlap(a["start_time"], a["end_time"], b["start_time"], b["end_time"]):
                a_start = parse_time_to_minutes(a["start_time"])
                a_end = parse_time_to_minutes(a["end_time"])
                b_start = parse_time_to_minutes(b["start_time"])
                b_end = parse_time_to_minutes(b["end_time"])
                start = a["start_time"] if a_start >= b_start else b["start_time"]
                end = a["end_time"] if a_end <= b_end else b["end_time"]
                conflicts.append({
                    "day": a["day"],
                    "section_a": a.get("section_code", ""),
                    "course_a": a.get("course_code", ""),
                    "section_b": b.get("section_code", ""),
                    "course_b": b.get("course_code", ""),
                    "overlap": f"{start} - {end}",
                })
    return conflicts


def build_weekly_timetable(meetings: list[dict]) -> dict[str, list[dict]]:
    grid = {day: [] for day in DAYS_ORDER}
    for meeting in meetings:
        grid.setdefault(meeting["day"], []).append(meeting)
    for day in grid:
        grid[day].sort(key=lambda item: parse_time_to_minutes(item["start_time"]))
    return grid


def calculate_gpa(records: list[dict]) -> tuple[float | None, int]:
    credits_total, weighted_total = 0, 0.0
    for record in records:
        credits = int(record["credits_earned"])
        if credits <= 0:
            continue
        credits_total += credits
        weighted_total += credits * float(record["grade_points"])
    return (round(weighted_total / credits_total, 2), credits_total) if credits_total else (None, 0)


def has_prerequisite_cycle(course_repo, course_id: int, prereq_id: int) -> bool:
    """Return true if adding course_id -> prereq_id would create a cycle."""
    if course_id == prereq_id:
        return True
    rows = course_repo.get_all_prerequisite_edges()
    graph = defaultdict(list)
    for row in rows:
        graph[row["course_id"]].append(row["prerequisite_course_id"])
    # A cycle forms if prereq_id already reaches course_id transitively.
    stack, visited = [prereq_id], set()
    while stack:
        node = stack.pop()
        if node == course_id:
            return True
        if node not in visited:
            visited.add(node)
            stack.extend(graph[node])
    return False


def validate_semester_publication(section_repo, semester: str) -> list[str]:
    sections = section_repo.list_by_semester(semester)
    issues = []
    for section in sections:
        meetings = section_repo.get_meetings(section["id"])
        if not meetings:
            issues.append(f"{section['course_code']} section {section['section_code']}: no meetings defined")
        if int(section["capacity"]) <= 0:
            issues.append(f"{section['course_code']} section {section['section_code']}: capacity must be positive")
        for meeting in meetings:
            try:
                if parse_time_to_minutes(meeting["start_time"]) >= parse_time_to_minutes(meeting["end_time"]):
                    issues.append(f"{section['course_code']} section {section['section_code']}: invalid meeting time")
            except ValueError:
                issues.append(f"{section['course_code']} section {section['section_code']}: invalid meeting time")
    return issues
