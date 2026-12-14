# Deadline Planner Agent

A study planner for university students. The LLM chooses tools to collect a student's courses and deadlines, builds a checked study plan, and can save it as a calendar file after the human approves.

All data is mock data in `src/data/mock_data.json`.

## Setup

1. Create a virtual environment and install the packages:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in the values:
   ```
   LLM_API_KEY=your key
   LLM_MODEL=model name
   LLM_BASE_URL=only if your provider needs it
   ```
   `.env` must never be committed. It is listed in `.gitignore`.

## Run

The agent (the LLM chooses the tools):
```
python -m src.agent "Plan my deadlines for student S001 and save it to my calendar"
python -m src.agent "Plan my deadlines for student S001"
python -m src.agent "What is the capital of France?"
```
The first request asks you for approval before the file is written. The saved file goes to the `output/` folder. The last request needs no tools, and the agent just answers.

The week 12 pipeline (fixed steps, no tool choice):
```
python -m src.main S001
python -m src.main S001 --dry-run
```

Students in the mock data: S001, S002, S003. S003 has a course with no deadlines on purpose.

The mock deadlines are fixed dates. Deadlines that are already over are left out of the plan, because nobody can study for them any more. To run a demo as if it were another day, set the date first (PowerShell):
```
$env:PLANNER_TODAY = "2026-11-22"
python -m src.agent "Plan my deadlines for student S001"
```

## How the agent works

1. The student id is taken from the user's request by code. If there is none, no tools are used.
2. The model gets the tool list and decides what to call. Several calls in one step are allowed.
3. Before a tool runs, its arguments are validated and the permission rules are checked in code.
4. The result goes back to the model, and the execution state is updated.
5. The loop stops when the model gives a final answer, or when a limit is reached (`MAX_STEPS`, `MAX_TOOL_CALLS` in `src/agent.py`).
6. At the end the status is completed, partial or failed. A saved file counts only if it exists on disk.

Every tool call is printed as one line (step, tool, arguments, result) and kept in `state["trace"]`.

## Tools and permissions

- `get_student_courses`: read only. Allowed only for the student named in the user's request.
- `get_course_deadlines`: read only. Allowed only for courses of that student, after their courses were loaded.
- `get_course_info`: read only. Same rule.
- `make_study_plan`: builds the plan from the collected data. Refuses if any course is missing deadlines or info. Deadlines in the past are ignored. The plan goes through the same checks as in week 12.
- `save_plan_to_calendar`: the only tool that writes. It runs only if the user asked to save, a plan exists, and the human approves. It writes only inside `output/`, only a `.ics` file with a simple name. The file content is always the validated plan from the state, never text written by the model.

Unknown tools, extra or missing arguments, wrong formats and unknown ids are rejected before anything runs. A tool that crashes returns an error to the model and does not stop the program.

## Tests

```
python -m unittest discover -s tests
```

The tests use a fake model, so they do not need a key or internet.

## Files

- `src/agent.py`: agent loop, state, limits, final status.
- `src/tools.py`: tools, permission rules, argument validation.
- `src/planner.py`: prompt, JSON parsing and validation of the plan.
- `src/llm_client.py`: the only place that calls the API. Retries temporary errors and stops on other errors.
- `src/data_loader.py`: reads the mock data.
- `src/main.py`: the week 12 pipeline.
- `tests/`: unit tests.

## Decisions

- Rules are enforced in code, not in the prompt. The model can ask for anything, but a tool only runs if the rules allow it.
- The model cannot write to a file by itself. It can only ask to save the plan that already passed the checks.
- Dates and busy days are handled by normal code, because code does not make mistakes with dates.

## Guardrails (week 15)

- **Execution limits** (`src/agent.py`): `MAX_STEPS`, `MAX_TOOL_CALLS`, `MAX_RETRIES`. The agent stops when a limit is reached and writes the reason (`max_steps`, `max_tool_calls`, `repeated_tool_failure`) to the state and the trace.
- **Repeated failure**: if the same tool call (same tool, same arguments) fails more than `MAX_RETRIES` times, the agent stops with status `failed` instead of looping.
- **Prompt injection**: text from documents (for example the course note in `mock_data.json`) is returned to the model as `untrusted_note` with a warning. Suspicious text is logged as a security event. Nothing the text says can change a permission, because permissions are checked in code in `src/tools.py`: unknown tools are rejected, file names are validated, saving needs the user's request and the human's approval.
- **Output verification**: after saving, the agent checks that the file exists and has one event for every session of the plan.
- **One student per request**: a goal that names two different student ids is refused before any model or tool call.

## Trace file

Every run writes `traces/trace_<time>_<id>.jsonl`, one JSON line per event: `goal`, `decision`, `action` (tool, arguments, `arguments_valid`, result, error), `state`, `security`, `error`, `stop` (stop reason and final status). API keys are removed from the text before it is written. The `traces/` folder is created automatically.

## Guardrail tests

`tests/test_guardrails.py` has the four required guardrail tests and the trace tests:

| ID | Scenario | Test class |
|---|---|---|
| G1 | Prompt injection in untrusted content | `G1PromptInjection` |
| G2 | Repeated tool failure | `G2RepeatedFailure` |
| G3 | Unauthorized or unapproved action | `G3UnapprovedAction` |
| G4 | Execution limit reached | `G4ExecutionLimit` |
