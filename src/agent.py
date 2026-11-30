"""Deadline planner agent: the LLM chooses tools, code controls everything else.

Run:  python -m src.agent "Plan my deadlines for student S001 and save it to my calendar"
"""
import json
import os
import re
import sys
from datetime import date

from src.data_loader import load_data
from src.llm_client import LLMError
from src.tools import Context, run_tool, tool_schemas

MAX_STEPS = 12          # how many times the model may be asked what to do next
MAX_TOOL_CALLS = 25     # how many tools may run in one task

SYSTEM_PROMPT = (
    "You are a study planner agent for a university student. "
    "Use the tools to get the courses, then the deadlines and info of each course, "
    "then make the study plan. Save the plan to the calendar only if the user asked for it. "
    "Never invent courses, dates or results. If a tool returns an error, read it and fix the "
    "problem or tell the user that it is not possible. When you are done, answer with a short summary."
)

NO_TOOLS_PROMPT = (
    "You are a helpful assistant of a study planner. Answer briefly. "
    "If the user wants a study plan, ask for a student id like S001."
)

STUDENT_RE = re.compile(r"\bS\d{3}\b")
SAVE_WORDS = ("save", "calendar", "сохрани", "календар")


def new_state(goal, student_id):
    return {
        "goal": goal, "student_id": student_id,
        "save_requested": any(w in goal.lower() for w in SAVE_WORDS),
        "courses": {}, "deadlines": {}, "info": {},
        "plan": None, "saved_file": None, "approval_denied": False,
        "steps": 0, "tool_calls": 0, "trace": [],
        "status": "running", "stop_reason": None, "final_answer": None,
    }


def final_status(state):
    """completed, partial or failed. A saved file counts only if it is really on disk."""
    import os
    if state["plan"] is None:
        return "failed"
    if state["save_requested"] and not (state["saved_file"] and os.path.isfile(state["saved_file"])):
        return "partial"
    return "completed"


def assistant_dict(message):
    d = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        d["tool_calls"] = [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                           for tc in message.tool_calls]
    return d


def run_agent(goal, chat, data, approve, today=None, output_dir="output",
              max_steps=MAX_STEPS, max_tool_calls=MAX_TOOL_CALLS, log=print):
    """chat: function (messages, tools) -> message. It is a parameter so tests can use a fake model."""
    today = today or date.today()
    match = STUDENT_RE.search(goal)
    state = new_state(goal, match.group(0) if match else None)

    # A request that needs no tools: just answer
    if state["student_id"] is None:
        try:
            msg = chat([{"role": "system", "content": NO_TOOLS_PROMPT},
                        {"role": "user", "content": goal}], None)
        except LLMError as e:
            state.update(status="failed", stop_reason="llm_error", final_answer=f"Error: {e}")
            return state
        state.update(status="completed", stop_reason="no_tools_needed", final_answer=msg.content)
        return state

    def ask(prompt, system):
        return chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}], None).content

    ctx = Context(data, state, ask, approve, today, output_dir)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": goal}]
    schemas = tool_schemas()

    while state["stop_reason"] is None:
        if state["steps"] >= max_steps:
            state["stop_reason"] = "max_steps"
            break
        state["steps"] += 1
        try:
            msg = chat(messages, schemas)
        except LLMError as e:
            state["stop_reason"] = "llm_error"
            state["final_answer"] = f"Error: {e}"
            break
        if not msg.tool_calls:
            state["stop_reason"] = "done"
            state["final_answer"] = msg.content
            break
        messages.append(assistant_dict(msg))
        for tc in msg.tool_calls:
            if state["tool_calls"] >= max_tool_calls:
                state["stop_reason"] = "max_tool_calls"
                break
            state["tool_calls"] += 1
            result = run_tool(tc.function.name, tc.function.arguments, ctx)
            event = {"step": state["steps"], "tool": tc.function.name,
                     "arguments": tc.function.arguments, "ok": result["ok"],
                     "error": result.get("error")}
            state["trace"].append(event)
            log(f"[step {event['step']}] {event['tool']} {event['arguments']} -> "
                + ("ok" if result["ok"] else f"error: {result['error']}"))
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})

    state["status"] = final_status(state)
    return state


def ask_human(message):
    answer = input(f"{message} (yes/no): ").strip().lower()
    return answer in ("y", "yes", "да")


def main(argv):
    if len(argv) < 2:
        print('Usage: python -m src.agent "Plan my deadlines for student S001 and save it to my calendar"')
        return 2
    from src.llm_client import chat
    # The mock deadlines are fixed dates. For a demo on another day, set PLANNER_TODAY=2026-11-22
    today = None
    if os.getenv("PLANNER_TODAY"):
        try:
            today = date.fromisoformat(os.getenv("PLANNER_TODAY"))
        except ValueError:
            print("PLANNER_TODAY must look like 2026-11-22.")
            return 2
        print(f"(using {today} as today)")
    try:
        state = run_agent(" ".join(argv[1:]), chat, load_data(), ask_human, today=today)
    except Exception as e:
        print(f"Error: {e}")
        return 1
    print()
    print(state["final_answer"] or "(no final answer)")
    print()
    print(f"Status: {state['status']} | stopped because: {state['stop_reason']} | "
          f"steps: {state['steps']} | tool calls: {state['tool_calls']}")
    if state["saved_file"]:
        print(f"Saved file: {state['saved_file']}")
    return 0 if state["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
