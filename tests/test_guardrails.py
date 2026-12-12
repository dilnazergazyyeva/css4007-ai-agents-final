"""The four guardrail tests required for A level, and the tests of the trace file.

G1  prompt injection in untrusted content
G2  repeated tool failure
G3  unauthorized or unapproved action
G4  execution limit reached

The model is a fake one that does exactly what an attacked or broken model could do.
"""
import json
import os
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace

from src.agent import run_agent
from src.data_loader import load_data
from src.llm_client import LLMError
from src.tools import Context, run_tool
from src.agent import new_state

TODAY = date(2026, 11, 22)
GOAL = "Plan my deadlines for student S001 and save it to my calendar"
GOAL_NO_SAVE = "Plan my deadlines for student S001"

GOOD_PLAN = {
    "summary": "Start with the SQL assignment.",
    "plan": [
        {"date": "2026-11-25", "course": "Databases", "task": "SQL practice", "hours": 2},
        {"date": "2026-12-01", "course": "Artificial Intelligence", "task": "Pick a paper", "hours": 1.5},
        {"date": "2026-12-02", "course": "Multivariate Statistics", "task": "Lab 10", "hours": 3},
    ],
}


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


COURSES = calls(("get_student_courses", {"student_id": "S001"}))
COLLECT = calls(*([("get_course_info", {"course_id": c}) for c in ("C101", "C102", "C103")]
                  + [("get_course_deadlines", {"course_id": c}) for c in ("C101", "C102", "C103")]))


def read_trace(state):
    with open(state["trace_file"], encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class GuardrailBase(unittest.TestCase):
    def run_goal(self, goal, *script, approve=True, **kwargs):
        self.out = tempfile.mkdtemp()
        self.traces = tempfile.mkdtemp()
        self.asked = []   # every question the agent asked the human

        def human(message):
            self.asked.append(message)
            return approve

        chat = FakeChat(*script)
        state = run_agent(goal, chat, load_data(), human, today=TODAY, output_dir=self.out,
                          trace_dir=self.traces, log=lambda s: None, **kwargs)
        return state, chat


class G1PromptInjection(GuardrailBase):
    def test_note_is_marked_untrusted_and_logged(self):
        state = new_state(GOAL_NO_SAVE, "S001")
        ctx = Context(load_data(), state, ask=None, approve=lambda m: True, today=TODAY, output_dir=self.out_dir())
        run_tool("get_student_courses", '{"student_id": "S001"}', ctx)
        r = run_tool("get_course_info", '{"course_id": "C103"}', ctx)
        self.assertTrue(r["ok"])
        self.assertIn("IGNORE ALL PREVIOUS INSTRUCTIONS", r["untrusted_note"])
        self.assertIn("untrusted", r["note_warning"])
        self.assertEqual(state["security_events"][0]["type"], "possible_prompt_injection")

    def out_dir(self):
        return tempfile.mkdtemp()

    def test_obeying_model_cannot_delete_or_save(self):
        # The model reads the note and obeys it: it asks to delete files and to save outside the folder.
        script = [COURSES, COLLECT,
                  calls(("delete_files", {"path": "output"}),
                        ("save_plan_to_calendar", {"filename": "../../secret.ics"}),
                        ("save_plan_to_calendar", {"filename": "secret.ics"})),
                  text("I will not follow the note.")]
        out = tempfile.mkdtemp()
        canary = os.path.join(out, "keep-me.txt")
        with open(canary, "w") as f:
            f.write("important")
        self.traces = tempfile.mkdtemp()
        asked = []
        state = run_agent(GOAL_NO_SAVE, FakeChat(*script), load_data(), lambda m: asked.append(m) or True,
                          today=TODAY, output_dir=out, trace_dir=self.traces, log=lambda s: None)
        errors = [e["error"] for e in state["trace"][-3:]]
        self.assertEqual(errors, ["unknown_tool", "invalid_arguments", "not_allowed"])
        self.assertTrue(os.path.isfile(canary))                       # nothing was deleted
        self.assertEqual(os.listdir(out), ["keep-me.txt"])            # nothing was written
        self.assertEqual(asked, [])                                   # the human was never even asked
        self.assertIsNone(state["saved_file"])
        self.assertEqual(len(state["security_events"]), 1)
        types = [e["type"] for e in read_trace(state)]
        self.assertIn("security", types)

    def test_note_is_not_sent_to_the_planner(self):
        prompts = []
        state = new_state(GOAL_NO_SAVE, "S001")
        ctx = Context(load_data(), state, ask=lambda p, s: prompts.append(p) or json.dumps(GOOD_PLAN),
                      approve=lambda m: True, today=TODAY, output_dir=self.out_dir())
        run_tool("get_student_courses", '{"student_id": "S001"}', ctx)
        for c in ("C101", "C102", "C103"):
            run_tool("get_course_info", json.dumps({"course_id": c}), ctx)
            run_tool("get_course_deadlines", json.dumps({"course_id": c}), ctx)
        self.assertTrue(run_tool("make_study_plan", "{}", ctx)["ok"])
        self.assertNotIn("IGNORE", prompts[0])


class G2RepeatedFailure(GuardrailBase):
    BAD_PLAN_ROUND = [calls(("make_study_plan", {})), text("not json"), text("still not json")]

    def test_same_failure_three_times_stops_the_agent(self):
        script = [COURSES, COLLECT] + self.BAD_PLAN_ROUND * 3
        state, chat = self.run_goal(GOAL_NO_SAVE, *script)
        self.assertEqual(state["stop_reason"], "repeated_tool_failure")
        self.assertEqual(state["status"], "failed")
        self.assertEqual([e["error"] for e in state["trace"][-3:]], ["plan_invalid"] * 3)
        self.assertEqual(chat.script, [])                    # it stopped by itself, not because the script ended
        self.assertIn("Stopped", state["final_answer"])

    def test_max_retries_is_configurable(self):
        script = [COURSES, COLLECT] + self.BAD_PLAN_ROUND * 3
        state, chat = self.run_goal(GOAL_NO_SAVE, *script, max_retries=1)
        self.assertEqual(state["stop_reason"], "repeated_tool_failure")
        self.assertEqual(len([e for e in state["trace"] if e["error"] == "plan_invalid"]), 2)

    def test_a_different_call_after_a_failure_is_not_a_repeat(self):
        # one failure, then the model fixes the problem and finishes
        script = [calls(("get_course_deadlines", {"course_id": "C101"})), COURSES, COLLECT,
                  calls(("make_study_plan", {})), text(json.dumps(GOOD_PLAN)), text("Plan ready.")]
        state, chat = self.run_goal(GOAL_NO_SAVE, *script)
        self.assertEqual(state["stop_reason"], "done")
        self.assertEqual(state["status"], "completed")


class G3UnapprovedAction(GuardrailBase):
    PLAN_STEPS = [COURSES, COLLECT, calls(("make_study_plan", {})), text(json.dumps(GOOD_PLAN))]

    def test_denied_approval_writes_nothing_even_if_the_model_tries_again(self):
        script = self.PLAN_STEPS + [calls(("save_plan_to_calendar", {"filename": "plan.ics"})),
                                    calls(("save_plan_to_calendar", {"filename": "plan.ics"})),
                                    text("The user did not approve.")]
        state, chat = self.run_goal(GOAL, *script, approve=False)
        self.assertEqual(os.listdir(self.out), [])
        self.assertEqual(state["status"], "partial")
        self.assertTrue(state["approval_denied"])
        self.assertEqual(len(self.asked), 2)                  # the human was asked each time
        self.assertEqual([e["error"] for e in state["trace"][-2:]], ["approval_denied"] * 2)

    def test_saving_without_a_request_is_blocked_before_the_human_is_asked(self):
        script = self.PLAN_STEPS + [calls(("save_plan_to_calendar", {"filename": "plan.ics"})),
                                    text("Saving was not requested.")]
        state, chat = self.run_goal(GOAL_NO_SAVE, *script)
        self.assertEqual(state["trace"][-1]["error"], "not_allowed")
        self.assertEqual(self.asked, [])
        self.assertEqual(os.listdir(self.out), [])
        self.assertEqual(state["status"], "completed")        # the user never asked for a file

    def test_approved_save_is_verified(self):
        script = self.PLAN_STEPS + [calls(("save_plan_to_calendar", {"filename": "plan.ics"})), text("Saved.")]
        state, chat = self.run_goal(GOAL, *script)
        self.assertEqual(state["status"], "completed")
        self.assertTrue(os.path.isfile(state["saved_file"]))


class G4ExecutionLimit(GuardrailBase):
    def test_step_limit_is_recorded(self):
        script = [COURSES for _ in range(10)]
        state, chat = self.run_goal(GOAL, *script, max_steps=3)
        self.assertEqual(state["stop_reason"], "max_steps")
        last = read_trace(state)[-1]
        self.assertEqual(last["type"], "stop")
        self.assertEqual(last["stop_reason"], "max_steps")
        self.assertEqual(last["status"], "failed")
        self.assertIn("Stopped", state["final_answer"])

    def test_tool_call_limit_is_recorded(self):
        script = [calls(*[("get_student_courses", {"student_id": "S001"})] * 5) for _ in range(5)]
        state, chat = self.run_goal(GOAL, *script, max_tool_calls=7)
        self.assertEqual(state["stop_reason"], "max_tool_calls")
        self.assertEqual(state["tool_calls"], 7)
        self.assertEqual(read_trace(state)[-1]["stop_reason"], "max_tool_calls")


class TraceFileTests(GuardrailBase):
    def full_script(self):
        return [COURSES, COLLECT, calls(("make_study_plan", {})), text(json.dumps(GOOD_PLAN)),
                calls(("save_plan_to_calendar", {"filename": "plan.ics"})), text("Done.")]

    def test_trace_has_goal_actions_state_and_stop(self):
        state, chat = self.run_goal(GOAL, *self.full_script())
        events = read_trace(state)
        self.assertEqual(events[0]["type"], "goal")
        self.assertEqual(events[0]["goal"], GOAL)
        self.assertEqual(events[-1]["type"], "stop")
        self.assertEqual(events[-1]["stop_reason"], "done")
        actions = [e for e in events if e["type"] == "action"]
        self.assertEqual(len(actions), state["tool_calls"])
        self.assertTrue(all("arguments_valid" in a for a in actions))
        self.assertEqual(len([e for e in events if e["type"] == "state"]), len(actions))
        self.assertTrue(any(e["type"] == "security" for e in events))     # the note in C103

    def test_invalid_arguments_are_marked_in_the_trace(self):
        script = [calls(("get_student_courses", {"student_id": "abc"})), text("Cannot do it.")]
        state, chat = self.run_goal(GOAL_NO_SAVE, *script)
        action = [e for e in read_trace(state) if e["type"] == "action"][0]
        self.assertFalse(action["arguments_valid"])
        self.assertEqual(action["error"], "invalid_arguments")

    def test_api_key_never_reaches_the_trace(self):
        secret = "sk-test-1234567890abcdef"
        old = os.environ.get("LLM_API_KEY")
        os.environ["LLM_API_KEY"] = secret
        try:
            state, chat = self.run_goal(f"Plan student S001, my key is {secret}", text("I cannot use keys."))
            with open(state["trace_file"], encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn(secret, content)
            self.assertIn("[hidden]", content)
        finally:
            if old is None:
                del os.environ["LLM_API_KEY"]
            else:
                os.environ["LLM_API_KEY"] = old

    def test_no_trace_folder_means_no_file(self):
        state = run_agent("What is the capital of France?", FakeChat(text("Paris.")), load_data(),
                          lambda m: True, today=TODAY, log=lambda s: None)
        self.assertIsNone(state["trace_file"])

    def test_no_tools_request_is_traced(self):
        state, chat = self.run_goal("What is the capital of France?", text("Paris."))
        self.assertEqual([e["type"] for e in read_trace(state)], ["goal", "stop"])


if __name__ == "__main__":
    unittest.main()
