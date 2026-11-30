## Week 13 Progress Report

## Completed Work

- Made the data functions into 5 tools that the LLM can choose: `get_student_courses`, `get_course_deadlines`, `get_course_info`, `make_study_plan` and `save_plan_to_calendar`.
- Registered the tools with the model (tool calling) and wrote an agent loop: the model picks a tool, the program runs it, and the result goes back to the model.
- Added argument validation for every tool (wrong format, unknown or missing arguments are rejected before the tool runs).
- Wrote permission rules in code: the agent can read only the student from the request, only that student's courses, and it can write only after the user asked to save and approved it. The file can only be created in the `output/` folder.
- Added the execution state (courses, deadlines, plan, saved file, steps, tool calls) and limits for steps and tool calls.
- Added a simple trace: every tool call is printed with its result.
- Added 30 new tests with a fake model (tool permissions, bad arguments, approval, limits, a full workflow).
- Deadlines that are already over are now left out of the plan, and a demo date can be set with `PLANNER_TODAY`.
- Updated the documentation.

## Important Commits

- Commit hash: 03d123b
- Description: Add tools, permission rules and agent loop
- Link:https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/03d123b

## Current Functionality

`python -m src.agent "Plan my deadlines for student S001 and save it to my calendar"` makes the model collect the data with tools, build a checked plan, ask me for approval, and save a `.ics` file. A request without a student id is answered without tools. If a tool returns an error, the model sees it and can try another way. The agent stops when it is done or when a limit is reached, and reports completed, partial or failed.

## Problems Encountered

1. My .env had a placeholder text with Russian letters in the API key line, so the first run failed with an ascii encoding error.
2. The first real run of the agent failed with plan_invalid. A deadline in the test data was already in the past, and my plan check required a study session before it.

## Solutions

1. I checked the file for non-ASCII characters and put the real key in.
2. I made the planner ignore deadlines that have passed and added tests for it. I also added a PLANNER_TODAY setting so that I can run a demo with another date.

## What I Learned

Giving a model tools is easy. The hard part is deciding what each tool may do and enforcing it in code. A rule in the prompt is only a request, a rule in code is a real limit. I also learned that an error message from a tool is useful for the model, because it can read it and change what it does.

## Next Week

- Make the agent loop more robust: replanning when something is missing, clearer stopping conditions.
- Write the execution trace to a file.
- Choose the research paper and submit the selection.
