import json
import os
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace

from src.agent import final_status, new_state, run_agent
from src.data_loader import load_data
from src.llm_client import LLMError
from src.tools import Context, build_ics, run_tool, tool_schemas

TODAY = date(2026, 11, 22)
GOAL = "Plan my deadlines for student S001 and save it to my calendar"

GOOD_PLAN = {
    "summary": "Start with the SQL assignment.",
    "plan": [
        {"date": "2026-11-25", "course": "Databases", "task": "SQL practice", "hours": 2},
        {"date": "2026-12-01", "course": "Artificial Intelligence", "task": "Pick a paper", "hours": 1.5},
        {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3},
    ],
}


def calls(*items):
    """A fake model message that asks for tools. items: (name, args_dict)."""
    tool_calls = [SimpleNamespace(id=f"call{i}", function=SimpleNamespace(name=n, arguments=json.dumps(a)))
                  for i, (n, a) in enumerate(items)]
    return SimpleNamespace(content=None, tool_calls=tool_calls)


def text(t):
    return SimpleNamespace(content=t, tool_calls=None)


class FakeChat:
    """Gives the scripted messages one by one and remembers how it was called."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls = []

    def __call__(self, messages, tools=None):
        self.calls.append(tools)
        if not self.script:
            raise LLMError("script is empty")
        return self.script.pop(0)


COLLECT = calls(*([("get_course_info", {"course_id": c}) for c in ("C101", "C102", "C103")]
                  + [("get_course_deadlines", {"course_id": c}) for c in ("C101", "C102", "C103")]))


def make_ctx(student="S001", save=True, approve=True, out=None):
    goal = f"Plan student {student}" + (" and save it" if save else "")
    state = new_state(goal, student)
    return Context(load_data(), state, ask=lambda p, s: json.dumps(GOOD_PLAN),
                   approve=lambda m: approve, today=TODAY, output_dir=out or tempfile.mkdtemp())


def load_courses(ctx):
    run_tool("get_student_courses", '{"student_id": "S001"}', ctx)
    for c in ("C101", "C102", "C103"):
        run_tool("get_course_info", json.dumps({"course_id": c}), ctx)
        run_tool("get_course_deadlines", json.dumps({"course_id": c}), ctx)


class ToolTests(unittest.TestCase):
    def test_schemas_have_five_tools(self):
        names = [s["function"]["name"] for s in tool_schemas()]
        self.assertEqual(len(names), 5)
        self.assertIn("save_plan_to_calendar", names)

    def test_bad_arguments_are_rejected(self):
        ctx = make_ctx()
        for name, raw in [("get_student_courses", '{"student_id": "abc"}'),
                          ("get_student_courses", '{"student_id": "S001", "extra": 1}'),
                          ("get_student_courses", '{}'),
                          ("get_student_courses", 'not json'),
                          ("get_student_courses", '{"student_id": 5}'),
                          ("get_course_deadlines", '{"course_id": "../../etc"}')]:
            r = run_tool(name, raw, ctx)
            self.assertEqual(r["error"], "invalid_arguments", raw)

    def test_unknown_tool(self):
        self.assertEqual(run_tool("delete_everything", "{}", make_ctx())["error"], "unknown_tool")

    def test_other_student_is_blocked(self):
        r = run_tool("get_student_courses", '{"student_id": "S002"}', make_ctx("S001"))
        self.assertEqual(r["error"], "not_allowed")

    def test_course_of_another_student_is_blocked(self):
        ctx = make_ctx("S001")
        run_tool("get_student_courses", '{"student_id": "S001"}', ctx)
        r = run_tool("get_course_deadlines", '{"course_id": "C104"}', ctx)  # belongs to S002
        self.assertEqual(r["error"], "not_allowed")

    def test_deadlines_need_courses_first(self):
        r = run_tool("get_course_deadlines", '{"course_id": "C101"}', make_ctx())
        self.assertEqual(r["error"], "not_allowed")

    def test_plan_needs_data_first(self):
        ctx = make_ctx()
        self.assertEqual(run_tool("make_study_plan", "{}", ctx)["error"], "missing_data")
        run_tool("get_student_courses", '{"student_id": "S001"}', ctx)
        self.assertEqual(run_tool("make_study_plan", "{}", ctx)["error"], "missing_data")

    def test_save_needs_plan(self):
        r = run_tool("save_plan_to_calendar", '{"filename": "plan.ics"}', make_ctx())
        self.assertEqual(r["error"], "missing_data")

    def test_save_blocked_if_user_did_not_ask(self):
        ctx = make_ctx(save=False)
        load_courses(ctx)
        run_tool("make_study_plan", "{}", ctx)
        r = run_tool("save_plan_to_calendar", '{"filename": "plan.ics"}', ctx)
        self.assertEqual(r["error"], "not_allowed")

    def test_save_blocked_without_approval(self):
        out = tempfile.mkdtemp()
        ctx = make_ctx(approve=False, out=out)
        load_courses(ctx)
        run_tool("make_study_plan", "{}", ctx)
        r = run_tool("save_plan_to_calendar", '{"filename": "plan.ics"}', ctx)
        self.assertEqual(r["error"], "approval_denied")
        self.assertEqual(os.listdir(out), [])

    def test_filename_cannot_leave_output_folder(self):
        ctx = make_ctx()
        load_courses(ctx)
        run_tool("make_study_plan", "{}", ctx)
        for bad in ["../plan.ics", "..\\plan.ics", "plan.txt", "/etc/plan.ics", "a/b.ics"]:
            r = run_tool("save_plan_to_calendar", json.dumps({"filename": bad}), ctx)
            self.assertEqual(r["error"], "invalid_arguments", bad)

    def test_save_works_and_is_verified(self):
        out = tempfile.mkdtemp()
        ctx = make_ctx(out=out)
        load_courses(ctx)
        self.assertTrue(run_tool("make_study_plan", "{}", ctx)["ok"])
        r = run_tool("save_plan_to_calendar", '{"filename": "plan.ics"}', ctx)
        self.assertTrue(r["ok"])
        with open(r["saved_file"], encoding="utf-8") as f:
            content = f.read()
        self.assertIn("BEGIN:VCALENDAR", content)
        self.assertEqual(content.count("BEGIN:VEVENT"), 3)

    def test_ics_escapes_text(self):
        plan = {"plan": [{"date": "2026-12-01", "course": "A", "task": "x,y;z\nBEGIN:VEVENT", "hours": 1}]}
        lines = build_ics(plan).split("\r\n")
        # text from the model must not be able to start a new line (a new event) in the file
        self.assertEqual(lines.count("BEGIN:VEVENT"), 1)
        self.assertTrue(any(l.startswith("SUMMARY:") and "\\n" in l for l in lines))


class AgentTests(unittest.TestCase):
    def run_goal(self, goal, *script, approve=True, **kwargs):
        chat = FakeChat(*script)
        out = tempfile.mkdtemp()
        state = run_agent(goal, chat, load_data(), lambda m: approve, today=TODAY,
                          output_dir=out, log=lambda s: None, **kwargs)
        return state, chat, out

    def full_script(self):
        return [calls(("get_student_courses", {"student_id": "S001"})), COLLECT,
                calls(("make_study_plan", {})), text(json.dumps(GOOD_PLAN)),
                calls(("save_plan_to_calendar", {"filename": "plan.ics"})), text("Done.")]

    def test_full_workflow(self):
        state, chat, out = self.run_goal(GOAL, *self.full_script())
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["stop_reason"], "done")
        self.assertEqual(state["steps"], 5)
        self.assertEqual(state["tool_calls"], 9)
        self.assertTrue(os.path.isfile(os.path.join(out, "plan.ics")))
        self.assertTrue(all(e["ok"] for e in state["trace"]))

    def test_denied_approval_gives_partial(self):
        script = self.full_script()
        state, chat, out = self.run_goal(GOAL, *script, approve=False)
        self.assertEqual(state["status"], "partial")
        self.assertTrue(state["approval_denied"])
        self.assertEqual(os.listdir(out), [])

    def test_plan_without_save_request_is_completed(self):
        script = self.full_script()[:4] + [text("Here is your plan.")]
        state, chat, out = self.run_goal("Plan my deadlines for student S001", *script)
        self.assertEqual(state["status"], "completed")
        self.assertIsNone(state["saved_file"])

    def test_agent_adapts_to_an_error(self):
        # the model asks for deadlines too early, sees the error, and then does it in the right order
        script = [calls(("get_course_deadlines", {"course_id": "C101"})),
                  calls(("get_student_courses", {"student_id": "S001"})), COLLECT,
                  calls(("make_study_plan", {})), text(json.dumps(GOOD_PLAN)), text("Plan ready.")]
        state, chat, out = self.run_goal("Plan my deadlines for student S001", *script)
        self.assertEqual(state["trace"][0]["error"], "not_allowed")
        self.assertEqual(state["status"], "completed")

    def test_workflow_after_a_deadline_has_passed(self):
        # on 30 Nov the Databases deadline (27 Nov) is over, the plan covers the other two courses
        plan = {"summary": "Two courses left.", "plan": [
            {"date": "2026-12-01", "course": "Artificial Intelligence", "task": "Pick a paper", "hours": 2},
            {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3}]}
        chat = FakeChat(calls(("get_student_courses", {"student_id": "S001"})), COLLECT,
                        calls(("make_study_plan", {})), text(json.dumps(plan)), text("Plan ready."))
        state = run_agent("Plan my deadlines for student S001", chat, load_data(), lambda m: True,
                          today=date(2026, 11, 30), output_dir=tempfile.mkdtemp(), log=lambda s: None)
        self.assertEqual(state["status"], "completed")

    def test_max_steps_stops_the_agent(self):
        loop = [calls(("get_student_courses", {"student_id": "S001"})) for _ in range(10)]
        state, chat, out = self.run_goal(GOAL, *loop, max_steps=3)
        self.assertEqual(state["stop_reason"], "max_steps")
        self.assertEqual(state["steps"], 3)
        self.assertEqual(state["status"], "failed")

    def test_max_tool_calls_stops_the_agent(self):
        loop = [calls(*[("get_student_courses", {"student_id": "S001"})] * 5) for _ in range(5)]
        state, chat, out = self.run_goal(GOAL, *loop, max_tool_calls=7)
        self.assertEqual(state["stop_reason"], "max_tool_calls")
        self.assertEqual(state["tool_calls"], 7)

    def test_llm_error_stops_safely(self):
        state, chat, out = self.run_goal(GOAL)  # empty script raises LLMError
        self.assertEqual(state["stop_reason"], "llm_error")
        self.assertEqual(state["status"], "failed")

    def test_request_without_tools(self):
        state, chat, out = self.run_goal("What is the capital of France?", text("Paris."))
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["stop_reason"], "no_tools_needed")
        self.assertEqual(chat.calls, [None])  # no tools were offered

    def test_student_without_deadlines(self):
        script = [calls(("get_student_courses", {"student_id": "S003"})),
                  calls(("get_course_info", {"course_id": "C105"}), ("get_course_deadlines", {"course_id": "C105"})),
                  calls(("make_study_plan", {})), text("S003 has no deadlines, so there is nothing to plan.")]
        state, chat, out = self.run_goal("Plan student S003", *script)
        self.assertEqual(state["trace"][-1]["error"], "nothing_to_plan")
        self.assertEqual(state["status"], "failed")

    def test_final_status_checks_the_file_on_disk(self):
        state = new_state(GOAL, "S001")
        state["plan"] = GOOD_PLAN
        state["saved_file"] = "does-not-exist.ics"
        self.assertEqual(final_status(state), "partial")


if __name__ == "__main__":
    unittest.main()
