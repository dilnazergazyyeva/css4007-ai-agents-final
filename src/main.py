"""Deadline planner, week 12 version.

Run:  python -m src.main S001
Test without the API:  python -m src.main S001 --dry-run
"""
import sys
from datetime import date

from src.data_loader import DataError, get_student_courses, load_data, sort_deadlines
from src.planner import PlanError, build_prompt, find_busy_days, make_plan, upcoming


def show_plan(student_id, plan, deadlines):
    print(f"Study plan for {student_id}")
    print(f"Summary: {plan['summary']}")
    busy = find_busy_days(deadlines)
    if busy:
        print("Busy days (from the data):")
        for day, titles in busy.items():
            print(f"  {day}: {', '.join(titles)}")
    print("Sessions:")
    for s in sorted(plan["plan"], key=lambda x: x["date"]):
        print(f"  {s['date']}  {s['course']}  {s['hours']}h  {s['task']}")


def main(argv):
    if len(argv) < 2:
        print("Usage: python -m src.main S001 [--dry-run]")
        return 2
    student_id = argv[1]
    dry_run = "--dry-run" in argv
    try:
        data = load_data()
        courses = get_student_courses(data, student_id)
        deadlines = upcoming(sort_deadlines(courses), date.today())
        if not deadlines:
            print(f"{student_id} has no upcoming deadlines, so there is nothing to plan.")
            return 0
        if dry_run:
            print(build_prompt(student_id, courses, deadlines, date.today()))
            return 0
        from src.llm_client import LLMError, ask_llm
        try:
            plan = make_plan(student_id, courses, deadlines,
                             ask=lambda prompt, system: ask_llm(prompt, system=system))
        except LLMError as e:
            print(f"Error: {e}")
            return 1
        except PlanError as e:
            print(f"Error: {e}")
            for p in e.problems:
                print(f"  - {p}")
            return 1
        show_plan(student_id, plan, deadlines)
    except DataError as e:
        print(f"Error: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
