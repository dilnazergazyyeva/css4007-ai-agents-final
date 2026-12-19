# Final Report

## Fork URL and Final Commit Hash

- Fork: https://github.com/dilnazergazyyeva/css4007-ai-agents-final
- Last commit that changed the agent code: `01c3d79` (refuse requests that name several students)
- Final commit hash of the submission: `a8fc49b` (the last commit before the final report and the Week 17 report)

## Demonstrated Level and Functionality

Level: **A** (autonomous multi-step agent).

The project is the **Deadline Planner Agent**, a study planner for university students. The user gives one goal, for example "Plan my deadlines for student S001 and save it to my calendar". The agent then:

1. finds the courses of the student;
2. gets the deadlines and the information (title, credits) of each course;
3. builds a checked study plan (date, course, task, hours);
4. if the user asked to save, asks the human for approval and writes a calendar file (`.ics`) in the `output/` folder;
5. checks that the file really exists and covers the whole plan, and reports the final status: `completed`, `partial` or `failed`.

It also answers a request that needs no tools (for example "What is the capital of France?"), refuses a request that names two students, and stops safely when a limit is reached or the same tool call keeps failing. All data is mock data (3 students, 5 courses).

## Setup and Execution

Requirements: Python 3.13 and an OpenAI-compatible API key.

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in `LLM_API_KEY`, `LLM_MODEL` (I used `gpt-4o-mini`) and, if the provider needs it, `LLM_BASE_URL`. The `.env` file is never committed.

Run the agent:

```
.venv\Scripts\python.exe -m src.agent "Plan my deadlines for student S001 and save it to my calendar"
```

The agent asks for approval before it writes the file. The file goes to `output/`, and the trace of the run goes to `traces/`. To run a demo as if it were another day, set `PLANNER_TODAY=2026-11-22`.

Run the tests (no key and no internet needed, they use a fake model):

```
.venv\Scripts\python.exe -m unittest discover -s tests
```

Result: 68 tests, all passed.

## Architecture and Decisions

```
User goal
   |
run_agent (src/agent.py): find the student id, create the state and the trace
   |
LLM chooses a tool  ->  run_tool (src/tools.py):
                         1. does the tool exist?
                         2. are the arguments valid? (JSON, no extra or missing fields, allowed format)
                         3. permission rules, checked in code
                         4. run the tool (a crash becomes an error, not a stop)
   |
Observe the result  ->  update the state  ->  write the trace
   |
Continue / stop (done, limits, repeated failure, model error)
   |
Verify the result  ->  final status and answer
```

Files:

- `src/agent.py`: agent loop, execution state, limits, trace file, final status.
- `src/tools.py`: five tools, argument validation, permission rules.
- `src/planner.py`: prompt, JSON parsing and validation of the plan.
- `src/llm_client.py`: the only place that calls the API (timeout, retries for temporary errors).
- `src/data_loader.py`: reads the mock data.
- `src/main.py`: the week 12 pipeline with fixed steps (kept for comparison).

Main decisions:

- **Rules are in code, not in the prompt.** The model can ask for anything, but a tool runs only if the arguments are valid and the permission rules allow it.
- **The model never writes a file by itself.** The file content always comes from the validated plan in the state.
- **The model output is not trusted.** The plan is checked against the real data (dates, courses, hours) and gets one repair attempt.
- **Dates and sorting are done by normal code**, because code does not make mistakes with dates.
- **Model:** the proposal named `gpt-5.6-luna`, but all real runs used the model set in `.env`, which is `gpt-4o-mini`. The model can be changed in one line.

## Evaluation Results and Limitations

The full evaluation is in `reports/evaluation-report.md`: 12 test cases (8 functional and 4 guardrail) mapped to automated tests, a failure analysis and a list of limitations.

Short summary:

- 68 automated tests pass. They use a fake model, so they prove that the code around the model is correct and safe, but not how a real model behaves.
- One complete run with the real model is documented in `reports/sample-trace.jsonl`.
- Limits: mock data only; no `MAX_TOKENS` limit (only steps, tool calls and retries are limited); whether the user asked to save is decided from keywords; the list of suspicious phrases for prompt injection is short and is only used for logging; the planner gets one repair attempt; calendar events have no time.

## Tool Selection Evidence (C/A)

The agent has five tools: `get_student_courses`, `get_course_deadlines`, `get_course_info`, `make_study_plan` and `save_plan_to_calendar`. The model decides which tool to call and in which order. In the real run the model chose this sequence by itself:

| Step | Tool calls chosen by the model |
|---|---|
| 1 | `get_student_courses` (S001) |
| 2 | `get_course_deadlines` for C101, C102, C103 |
| 3 | `get_course_info` for C101, C102, C103 |
| 4 | `make_study_plan` |
| 5 | `save_plan_to_calendar` (after the human approved) |
| 6 | final answer, no tools |

That is 6 steps and 9 tool calls. The model asked for several tools in one step and chose the order itself, and the code only checked the rules. Other evidence:

- `test_agent_adapts_to_an_error`: the model asks for deadlines too early, reads the error `not_allowed`, and calls the tools in the right order.
- `test_request_without_tools`: a question that needs no tools is answered without offering any tool.
- Wrong arguments, unknown tools and tools for another student are rejected before they run (`test_bad_arguments_are_rejected`, `test_unknown_tool`, `test_other_student_is_blocked`).

## State, Multi-step Trace, and Guardrails (A)

**State.** One dictionary for one task: goal, student id, whether saving was requested, courses, deadlines, course info, security events, the plan, the saved file, approval status, steps, tool calls, the list of tool events, status, stop reason and final answer.

**Trace.** Every run writes `traces/trace_<time>_<id>.jsonl`, one JSON line per event: `goal`, `decision`, `action` (tool, arguments, whether the arguments were valid, result, error), `state`, `security`, `error` and `stop`. API keys are replaced by `[hidden]`. Two lines of the real run (`reports/sample-trace.jsonl`):

```
{"type": "security", "event": "possible_prompt_injection", "tool": "get_course_info", "course_id": "C103", "action_taken": "treated as data, no tool permission changed"}
{"type": "stop", "stop_reason": "done", "status": "completed", "approval_denied": false, "security_events": 1, "courses": 3, "deadlines": 3, "info": 3, "plan": true, "saved": true, "steps": 6, "tool_calls": 9}
```

**Guardrails.**

| Guardrail | How it works | Test |
|---|---|---|
| Tool permissions | Only the student named in the goal; only that student's courses; the only write tool needs the user's request, a valid plan and the human's approval; files only in `output/`, only `.ics` with a simple name | `ToolTests`, G3 |
| Human approval | `save_plan_to_calendar` asks "yes/no" before writing | G3 |
| Execution limits | `MAX_STEPS=12`, `MAX_TOOL_CALLS=25`, `MAX_RETRIES=2`, all configurable | G4, G2 |
| Argument validation | Rejected before the tool runs | `test_bad_arguments_are_rejected` |
| Prompt injection | A course note with an attack text is returned as `untrusted_note` with a warning, cut to 300 characters, logged as a security event, and not sent to the planner. Nothing in the text can change a permission | G1 |
| Failure recovery | The same failing call more than `MAX_RETRIES` times stops the agent with `repeated_tool_failure`; a model error stops it with `llm_error` | G2 |
| Output verification | After saving, the file must exist and contain one event for every session; the final status checks the disk | `test_save_works_and_is_verified` |
| Ambiguous request | Two different student ids are refused before any model or tool call | `test_t5_*` |

The four required guardrail tests are G1 prompt injection (`G1PromptInjection`), G2 repeated tool failure (`G2RepeatedFailure`), G3 unauthorized or unapproved action (`G3UnapprovedAction`) and G4 execution limit (`G4ExecutionLimit`), all in `tests/test_guardrails.py`.

## Research Paper and Presentation (A)

- Title: Beyond Single-Model Injection: A Threat Model and Defense Architecture for Prompt Injection in Multi-Agent Systems
- Authors: Rudrendu Kumar Paul, Sourav Nandy
- First public release: 19 September 2026 (arXiv:2609.22949)
- Link: https://arxiv.org/abs/2609.22949
- Selection: `reports/paper-selection.md`. Presentation slides: `reports/paper-presentation.pptx`.

Summary. The paper studies prompt injection in systems where several LLM agents work together. The authors describe 14 attack vectors in four groups (direct, through tool outputs, between agents, and cascading through the orchestrator) and test them on a system of 6 agents with 3 LLM backends, 50 attempts for each vector. With prompt rules only, the attacks worked in 31.2% of the cases; with four architectural defenses (signed messages, checks at agent boundaries, tools limited by role, and anomaly detection) the rate fell to 4.2%, at a cost of about 225 ms. The main message is that protection must come from the design of the system and not only from the prompt.

Relevance to my project: my permission rules in `src/tools.py` are the same idea as tools limited by role, the untrusted note and the cut text are a simple check at the border, and the trace and the repeated-failure stop follow the idea of monitoring.

## AI Assistance Disclosure

I used an AI assistant, Claude (Anthropic), in a chat, during the project. In the weeks 14–16 it helped me with:

- the Week 14 report and the choice of the research paper;
- the code added in weeks 15–16: the trace file, `MAX_RETRIES`, the defense against prompt injection, the verification of the saved file, and the refusal of requests with several students;
- the guardrail tests, the evaluation tests and the evaluation report;
- the slides for the paper presentation, and explanations of the paper and of the code;
- help with Git commands and with environment problems.

I ran the code and the tests on my computer, ran the agent with the real model, checked the results, fixed the problems that came up (virtual environment, packages, files in the wrong folder), and made the commits myself.

In weeks 10–13 I used an AI assistant Claude to help write the proposal, the mock data, the LLM client, the planner and the first version of the tools. I ran and tested everything myself.

I studied how the final code works so that I can explain it and change it at the defense.
