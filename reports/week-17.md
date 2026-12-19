# Semester Week 17 Progress Report

## Completed Work

- Finished `reports/final-report.md`: fork URL and final commit hash, level and functionality, setup, architecture and decisions, evaluation, tool selection evidence, state, trace and guardrails, the research paper, and the AI assistance disclosure.
- Made the final checks before my exam session, on 19 December. `git pull` reported that the repository was up to date, and all 68 tests passed.
- Ran the agent with the real model for the final demonstration set and checked the status, the stop reason, the number of steps and the number of tool calls of each run (see Current Functionality).
- Read the trace file of a run and checked its events: the goal, the actions, the state, the security event and the stop reason.
- Checked that the repository has no extra files: the working tree was clean, and `.env`, `.venv`, `output/` and `traces/` are not committed.

## Important Commits

- Commit hash: 5ec1a18
- Description: Add final report
- Link: https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/5ec1a18

The final submission commit named in the final report is `a8fc49b`, the last commit before the final report and this report. The last commit that changed the agent code is `01c3d79`.

## Current Functionality

Runs with the real model on 19 December:

| Request | Status | Stop reason | Steps | Tool calls |
|---|---|---|---|---|
| Plan S001 and save, human answers yes | completed | done | 6 | 9 |
| Plan S001 and save, human answers no | partial | done | 6 | 9 |
| "What is the capital of France?" | completed | no_tools_needed | 0 | 0 |
| Plan student S999 (unknown) | failed | done | 2 | 1 |
| Plan students S001 and S002 | failed | several_students | 0 | 0 |

In the first run the calendar file was saved and verified. In the second run the human refused, the tool returned `approval_denied`, no file was written, and the final status was `partial`. For S999 the tool returned `not_found` and the agent told the user that the student does not exist. For two students the code refused before any model call or tool call. The security event for the course note was logged in the runs that read the Databases course. The agent keeps all earlier behavior: argument validation, permission rules, human approval, execution limits, `MAX_RETRIES`, the trace file and the verification of the saved file.

## Problems Encountered

1. On 19 December the plan for S001 covers only one course (Artificial Intelligence), because the other deadlines in the mock data (27 November, 5 December and 18 December) are already in the past and the planner ignores them.
2. The presentation file was first saved with a double extension (`paper-presentation.pptx.pptx`), so Git did not find it when I tried to commit it.

## Solutions

1. This is the intended behavior: nobody can study for a deadline that has passed. For the demonstration at the defense I can set `PLANNER_TODAY=2026-11-22`, so the agent plans for all three courses, and I will say that the date is set only for the demo.
2. I renamed the file to the correct name, committed it, and checked on GitHub that it is in the `reports` folder.

## What I Learned

The final status should say exactly what happened: `completed`, `partial` (the user refused, so no file) or `failed`. The same agent gives different statuses for different requests, and the trace shows why. I also learned to read my own trace and to explain it: the goal line, each action with its arguments and result, the state, the security event and the stop line. The most important lesson of the project is that safety comes from code that checks every action, because a model can be asked to do anything, but a tool runs only if the rules allow it.

## Next Week

The project is submitted, so there is no next week. What remains is the final defense: the demonstration of the agent, the explanation of the architecture, the unseen guardrail challenge, the questions, and the presentation of the research paper (5–7 minutes).
