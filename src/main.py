"""First prototype: ask the LLM for a study plan from one student's deadlines.

Run:  python -m src.main S001
Test without the API:  python -m src.main S001 --dry-run
"""
import sys

from src.data_loader import DataError, get_student_courses, load_data, sort_deadlines

SYSTEM_PROMPT = (
    "You are a study planner for a university student. "
    "Use only the deadlines given in the message. Do not invent dates or courses. "
    "If a course has no deadlines, say so. Keep the answer short and practical."
)


def build_prompt(student_id, courses, deadlines):
    lines = [f"Student: {student_id}", "", "Courses (credits):"]
    for c in courses:
        lines.append(f"- {c['title']} ({c['credits']} credits)")
    lines.append("")
    lines.append("Deadlines, earliest first:")
    if deadlines:
        for d in deadlines:
            lines.append(f"- {d['date']}: {d['title']} [{d['course']}]")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("Make a short study plan: what to work on first, and which days look busy.")
    return "\n".join(lines)


def main(argv):
    if len(argv) < 2:
        print("Usage: python -m src.main S001 [--dry-run]")
        return 2
    student_id = argv[1]
    dry_run = "--dry-run" in argv
    try:
        data = load_data()
        courses = get_student_courses(data, student_id)
        deadlines = sort_deadlines(courses)
        prompt = build_prompt(student_id, courses, deadlines)
        if dry_run:
            print(prompt)
            return 0
        from src.llm_client import LLMError, ask_llm
        try:
            print(ask_llm(prompt, system=SYSTEM_PROMPT))
        except LLMError as e:
            print(f"Error: {e}")
            return 1
    except DataError as e:
        print(f"Error: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
