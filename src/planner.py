"""Core logic: ask the LLM for a plan as JSON, then check the answer with code.

The model is not trusted. Everything it returns is checked against the real data
before the program shows it.
"""
import json
from datetime import date

MAX_REPAIRS = 1             # how many times we ask the model to fix a bad answer
MAX_SESSIONS = 20           # longest plan we accept
MAX_HOURS_PER_SESSION = 8
MAX_HOURS_PER_DAY = 8

SYSTEM_PROMPT = (
    "You are a study planner for a university student. "
    "Use only the courses and deadlines given in the message. Never invent dates or courses. "
    "Answer with JSON only, no text before or after it, in this exact form:\n"
    '{"summary": "one or two sentences", '
    '"plan": [{"date": "YYYY-MM-DD", "course": "course title exactly as given", '
    '"task": "what to do", "hours": 1.5}]}\n'
    "Every study session must be on a date from today until the last deadline of that course. "
    "Cover every course that has a deadline."
)


class PlanError(Exception):
    """The model could not give a plan that passes the checks."""

    def __init__(self, message, problems=None):
        super().__init__(message)
        self.problems = problems or []


def upcoming(deadlines, today):
    """Keeps only deadlines that are today or later. A passed deadline cannot be planned for."""
    return [d for d in deadlines if d["date"] >= today.isoformat()]


def find_busy_days(deadlines):
    """Days with two or more deadlines. Plain code, the model is not needed for this."""
    by_day = {}
    for d in deadlines:
        by_day.setdefault(d["date"], []).append(d["title"])
    return {day: titles for day, titles in sorted(by_day.items()) if len(titles) > 1}


def build_prompt(student_id, courses, deadlines, today):
    lines = [f"Today: {today.isoformat()}", f"Student: {student_id}", "", "Courses (credits):"]
    active = {d["course"] for d in deadlines}
    for c in courses:
        if c["title"] in active:
            lines.append(f"- {c['title']} ({c['credits']} credits)")
    lines += ["", "Deadlines, earliest first:"]
    for d in deadlines:
        lines.append(f"- {d['date']}: {d['title']} [{d['course']}]")
    lines += ["", "Make the study plan as JSON."]
    return "\n".join(lines)


def parse_json(text):
    """Turns the model answer into a Python object. Accepts ```json fences."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def validate_plan(plan, courses, today):
    """Returns a list of problems. An empty list means the plan is fine."""
    problems = []
    if not isinstance(plan, dict):
        return ["The answer must be a JSON object."]
    if not isinstance(plan.get("summary"), str) or not plan["summary"].strip():
        problems.append("Missing 'summary'.")
    sessions = plan.get("plan")
    if not isinstance(sessions, list) or not sessions:
        return problems + ["'plan' must be a non-empty list."]
    if len(sessions) > MAX_SESSIONS:
        problems.append(f"Too many sessions (more than {MAX_SESSIONS}).")

    last_deadline = {}   # only courses that still have an upcoming deadline
    for c in courses:
        dates = [d["date"] for d in c["deadlines"] if d["date"] >= today.isoformat()]
        if dates:
            last_deadline[c["title"]] = max(dates)

    hours_per_day = {}
    covered = set()
    for i, s in enumerate(sessions, start=1):
        if not isinstance(s, dict) or not {"date", "course", "task", "hours"} <= set(s):
            problems.append(f"Session {i}: must have date, course, task and hours.")
            continue
        try:
            day = date.fromisoformat(s["date"])
        except (TypeError, ValueError):
            problems.append(f"Session {i}: date must look like 2026-12-05.")
            continue
        if s["course"] not in last_deadline:
            problems.append(f"Session {i}: unknown course or course without deadlines: {s['course']!r}.")
            continue
        covered.add(s["course"])
        if day < today:
            problems.append(f"Session {i}: date is in the past.")
        if day.isoformat() > last_deadline[s["course"]]:
            problems.append(f"Session {i}: date is after the last deadline of {s['course']}.")
        if not isinstance(s["task"], str) or not s["task"].strip():
            problems.append(f"Session {i}: task is empty.")
        h = s["hours"]
        if isinstance(h, bool) or not isinstance(h, (int, float)) or not 0 < h <= MAX_HOURS_PER_SESSION:
            problems.append(f"Session {i}: hours must be a number from 0 to {MAX_HOURS_PER_SESSION}.")
        else:
            hours_per_day[day.isoformat()] = hours_per_day.get(day.isoformat(), 0) + h

    for day, total in hours_per_day.items():
        if total > MAX_HOURS_PER_DAY:
            problems.append(f"{day}: {total} hours planned, the limit is {MAX_HOURS_PER_DAY} per day.")
    for title in last_deadline:
        if title not in covered:
            problems.append(f"No session for the course {title!r}.")
    return problems


def make_plan(student_id, courses, deadlines, ask, today=None):
    """Asks the model, checks the answer, asks again once if it is wrong.

    ask is a function (prompt, system) -> text. It is a parameter so that tests
    can use a fake model.
    """
    today = today or date.today()
    deadlines = upcoming(deadlines, today)
    if not deadlines:
        raise PlanError("There are no upcoming deadlines to plan.")
    prompt = build_prompt(student_id, courses, deadlines, today)
    problems = []
    for attempt in range(MAX_REPAIRS + 1):
        text = ask(prompt, SYSTEM_PROMPT)
        try:
            plan = parse_json(text)
            problems = validate_plan(plan, courses, today)
        except ValueError:
            plan, problems = None, ["The answer is not valid JSON."]
        if not problems:
            return plan
        prompt = (build_prompt(student_id, courses, deadlines, today)
                  + "\n\nYour previous answer had these problems:\n- " + "\n- ".join(problems[:8])
                  + "\nReturn corrected JSON only.")
    raise PlanError("The model did not give a valid plan.", problems)
