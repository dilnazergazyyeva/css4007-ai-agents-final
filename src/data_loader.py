"""Reads the mock study data. Plain code, no LLM here."""
import json
import re
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "mock_data.json"


class DataError(Exception):
    """Raised when the input or the data is not usable."""


def validate_student_id(student_id):
    if not isinstance(student_id, str) or not re.fullmatch(r"S\d{3}", student_id):
        raise DataError("Student id must look like S001.")
    return student_id


def load_data(path=DATA_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise DataError(f"Could not read the data file: {e}")


def get_student_courses(data, student_id):
    validate_student_id(student_id)
    student = data["students"].get(student_id)
    if student is None:
        raise DataError(f"Student {student_id} was not found.")
    courses = []
    for course_id in student["courses"]:
        course = data["courses"].get(course_id)
        if course is not None:
            courses.append({"id": course_id, **course})
    return courses


def sort_deadlines(courses):
    """Puts all deadlines of all courses into one list, earliest first."""
    items = []
    for course in courses:
        for d in course["deadlines"]:
            items.append({"date": d["date"], "title": d["title"],
                          "course": course["title"], "credits": course["credits"]})
    return sorted(items, key=lambda x: x["date"])
