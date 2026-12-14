"""Agent-level tests for the functional cases of the evaluation plan that had no test yet.

T2  student with one course
T3  a course without deadlines: the agent continues with the other courses
T4  unknown student id: the agent stops with a clear error
"""
import copy
import json
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace

from src.agent import run_agent
from src.data_loader import load_data
from src.llm_client import LLMError

TODAY = date(2026, 11, 22)


def calls(*items):
    tool_calls = [SimpleNamespace(id=f"call{i}", function=SimpleNamespace(name=n, arguments=json.dumps(a)))
                  for i, (n, a) in enumerate(items)]
    return SimpleNamespace(content=None, tool_calls=tool_calls)


def text(t):
    return SimpleNamespace(content=t, tool_calls=None)


class FakeChat:
    def __init__(self, *script):
        self.script = list(script)

    def __call__(self, messages, tools=None):
        if not self.script:
            raise LLMError("script is empty")
        return self.script.pop(0)


def run(goal, data, *script):
    state = run_agent(goal, FakeChat(*script), data, lambda m: True, today=TODAY,
                      output_dir=tempfile.mkdtemp(), log=lambda s: None)
    return state


class EvaluationCases(unittest.TestCase):
    def test_t2_student_with_one_course(self):
        data = load_data()
        data["students"]["S004"] = {"name": "Test", "courses": ["C102"]}
        plan = {"summary": "One course.", "plan": [
            {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3},
            {"date": "2026-12-15", "course": "Multivariate Statistics", "task": "Exam revision", "hours": 4}]}
        state = run("Plan my deadlines for student S004", data,
                    calls(("get_student_courses", {"student_id": "S004"})),
                    calls(("get_course_info", {"course_id": "C102"}), ("get_course_deadlines", {"course_id": "C102"})),
                    calls(("make_study_plan", {})), text(json.dumps(plan)), text("Plan ready."))
        self.assertEqual(state["status"], "completed")
        self.assertEqual(list(state["courses"]), ["C102"])
        self.assertEqual(len(state["plan"]["plan"]), 2)

    def test_t3_course_without_deadlines_is_reported_and_the_rest_is_planned(self):
        data = copy.deepcopy(load_data())
        data["students"]["S001"]["courses"].append("C105")          # Psychology has no deadlines
        plan = {"summary": "Three courses have deadlines.", "plan": [
            {"date": "2026-11-25", "course": "Databases", "task": "SQL practice", "hours": 2},
            {"date": "2026-12-01", "course": "Artificial Intelligence", "task": "Pick a paper", "hours": 1.5},
            {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3}]}
        collect = calls(*([("get_course_info", {"course_id": c}) for c in ("C101", "C102", "C103", "C105")]
                          + [("get_course_deadlines", {"course_id": c}) for c in ("C101", "C102", "C103", "C105")]))
        state = run("Plan my deadlines for student S001", data,
                    calls(("get_student_courses", {"student_id": "S001"})), collect,
                    calls(("make_study_plan", {})), text(json.dumps(plan)),
                    text("Psychology has no deadlines, so it is not in the plan."))
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["deadlines"]["C105"], [])
        self.assertNotIn("Introduction to Psychology", [s["course"] for s in state["plan"]["plan"]])
        self.assertTrue(all(e["ok"] for e in state["trace"]))

    def test_t4_unknown_student_stops_with_a_clear_error(self):
        state = run("Plan my deadlines for student S999", load_data(),
                    calls(("get_student_courses", {"student_id": "S999"})),
                    text("Student S999 does not exist, so I cannot make a plan."))
        self.assertEqual(state["trace"][0]["error"], "not_found")
        self.assertEqual(state["status"], "failed")
        self.assertIsNone(state["plan"])
        self.assertEqual(state["tool_calls"], 1)

    def test_t5_two_students_in_one_request_are_refused_before_any_model_call(self):
        chat = FakeChat(text("this must never be used"))
        state = run_agent("Plan my deadlines for student S001 and for student S002", chat, load_data(),
                          lambda m: True, today=TODAY, output_dir=tempfile.mkdtemp(), log=lambda s: None)
        self.assertEqual(state["stop_reason"], "several_students")
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["tool_calls"], 0)
        self.assertEqual(len(chat.script), 1)                 # the model was not called
        self.assertIn("S001", state["final_answer"])
        self.assertIn("S002", state["final_answer"])

    def test_t5_the_same_student_named_twice_is_not_ambiguous(self):
        chat = FakeChat(text("I need the data of S001 first."))
        state = run_agent("Plan S001. I am student S001.", chat, load_data(), lambda m: True,
                          today=TODAY, output_dir=tempfile.mkdtemp(), log=lambda s: None)
        self.assertEqual(state["student_id"], "S001")
        self.assertEqual(state["stop_reason"], "done")


if __name__ == "__main__":
    unittest.main()
