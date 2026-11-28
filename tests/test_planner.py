import json
import unittest
from datetime import date

from src.data_loader import get_student_courses, load_data, sort_deadlines
from src.planner import PlanError, find_busy_days, make_plan, parse_json, validate_plan

TODAY = date(2026, 11, 22)


def good_plan():
    return {
        "summary": "Start with the SQL assignment.",
        "plan": [
            {"date": "2026-11-25", "course": "Databases", "task": "SQL practice", "hours": 2},
            {"date": "2026-12-01", "course": "Artificial Intelligence", "task": "Pick a paper", "hours": 1.5},
            {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3},
        ],
    }


class FakeModel:
    """Returns the given answers one by one and counts the calls."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = 0

    def __call__(self, prompt, system):
        self.calls += 1
        return self.answers.pop(0)


class PlannerTests(unittest.TestCase):
    def setUp(self):
        data = load_data()
        self.courses = get_student_courses(data, "S001")
        self.deadlines = sort_deadlines(self.courses)

    def check(self, plan):
        return validate_plan(plan, self.courses, TODAY)

    def test_good_plan_has_no_problems(self):
        self.assertEqual(self.check(good_plan()), [])

    def test_unknown_course(self):
        p = good_plan()
        p["plan"][0]["course"] = "Underwater Basket Weaving"
        self.assertTrue(any("unknown course" in x for x in self.check(p)))

    def test_date_after_deadline(self):
        p = good_plan()
        p["plan"][0]["date"] = "2026-12-30"
        self.assertTrue(any("after the last deadline" in x for x in self.check(p)))

    def test_date_in_the_past(self):
        p = good_plan()
        p["plan"][0]["date"] = "2026-11-01"
        self.assertTrue(any("past" in x for x in self.check(p)))

    def test_bad_hours(self):
        for bad in [0, -1, 12, "two", True]:
            p = good_plan()
            p["plan"][0]["hours"] = bad
            self.assertTrue(any("hours" in x for x in self.check(p)), bad)

    def test_missing_course_in_plan(self):
        p = good_plan()
        p["plan"].pop()
        self.assertTrue(any("No session" in x for x in self.check(p)))

    def test_too_many_hours_in_one_day(self):
        p = good_plan()
        p["plan"][0].update(date="2026-11-25", hours=6)
        p["plan"][1].update(date="2026-11-25", hours=4)
        self.assertTrue(any("per day" in x for x in self.check(p)))

    def test_parse_json_with_code_fence(self):
        text = "```json\n" + json.dumps(good_plan()) + "\n```"
        self.assertEqual(parse_json(text)["summary"], good_plan()["summary"])

    def test_busy_days_come_from_code(self):
        self.assertEqual(list(find_busy_days(self.deadlines)), ["2026-12-05"])

    def test_make_plan_good_answer(self):
        model = FakeModel(json.dumps(good_plan()))
        plan = make_plan("S001", self.courses, self.deadlines, model, today=TODAY)
        self.assertEqual(len(plan["plan"]), 3)
        self.assertEqual(model.calls, 1)

    def test_make_plan_repairs_bad_json(self):
        model = FakeModel("Sure! Here is your plan", json.dumps(good_plan()))
        plan = make_plan("S001", self.courses, self.deadlines, model, today=TODAY)
        self.assertEqual(model.calls, 2)
        self.assertIn("plan", plan)

    def test_make_plan_gives_up_after_repair(self):
        model = FakeModel("nonsense", "still nonsense")
        with self.assertRaises(PlanError) as ctx:
            make_plan("S001", self.courses, self.deadlines, model, today=TODAY)
        self.assertEqual(model.calls, 2)
        self.assertTrue(ctx.exception.problems)


if __name__ == "__main__":
    unittest.main()
