# Semester Week 14 Progress Report

## Completed Work

- Chose the research paper for the A-level requirement and filled in `reports/paper-selection.md`: "Beyond Single-Model Injection: A Threat Model and Defense Architecture for Prompt Injection in Multi-Agent Systems" (Paul and Nandy, arXiv:2609.22949, released 19 September 2026, inside the allowed window of 22 June–22 December 2026).
- Checked that the agent loop in `src/agent.py` meets the Week 14 goals: multi-step execution, explicit execution state (`new_state`: courses, deadlines, info, plan, saved file, steps, tool calls, trace, status) and clear stopping conditions.
- The loop stops for one of five named reasons: `done`, `no_tools_needed`, `max_steps`, `max_tool_calls` or `llm_error`. The reason is saved in the state and printed at the end.
- The final status is computed by code (`final_status`): completed, partial or failed. A saved file counts only if it really exists on disk.
- The agent adapts to tool errors. If the model asks for deadlines before the courses are loaded, the tool returns `not_allowed`, the model reads the error and calls the tools in the right order. A test covers this case.

## Important Commits

- Commit hash: TODO (run `git log --oneline -1` and paste the hash)
- Description: TODO (the commit message)
- Link: TODO (https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/HASH)

## Current Functionality

`python -m src.agent "Plan my deadlines for student S001 and save it to my calendar"` runs a multi-step workflow. The model chooses the tools, the code validates the arguments and checks permissions, and the result goes back to the model. The state is updated after every call. The agent asks the human for approval before it writes the `.ics` file, and it verifies the file after writing. A request without a student id is answered without tools. The agent stops when the model gives a final answer or when `MAX_STEPS` or `MAX_TOOL_CALLS` is reached. Each tool call is printed as one line and stored in `state["trace"]`.

## Problems Encountered

1. The first paper candidates I found for agent safety (January, April and mid-June 2026) were released before 22 June 2026, so they do not meet the six-month rule.
2. The trace is only printed and kept in memory. It is not saved to a file yet, and it does not record the stopping reason or state changes in one place.

## Solutions

1. I checked the original release date on arXiv for every candidate and kept only a paper released inside the window. I chose a paper about prompt injection and tool permissions, because it matches the guardrails in my project.
2. Not solved yet. It is the first task for next week (see below).

## What I Learned

The release date of a paper must be checked on its first version, not on later updates. I also learned from the paper's abstract that guardrails written only in the system prompt are not enough: the authors report that many agents still broke their scope with such guardrails, and that limiting the tools of each agent in code removes this risk. This is the same idea as my permission rules in `src/tools.py`.

## Next Week

- Read the whole paper and prepare the 5–7 minute presentation (problem, previous methods, method, experiments, results, limitations).
- Write the execution trace to a file (user goal, tool, validated arguments, outcome, errors, stopping reason) without API keys.
- Add the four guardrail tests: prompt injection in untrusted content, repeated tool failure, unapproved action, execution limit.
- Add a retry limit for failing tools (`MAX_RETRIES`) so a repeated failure stops the agent instead of looping.
