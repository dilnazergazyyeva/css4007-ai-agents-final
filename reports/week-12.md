## Week 12 Progress Report

## Completed Work

- Moved the main logic into `src/planner.py`: prompt, JSON parsing, validation.
- The model now returns the study plan as JSON (summary and a list of sessions with date, course, task and hours).
- Added output validation: real dates, dates not in the past and not after the course deadline, known courses, hours from 0 to 8, at most 8 hours per day, every course covered.
- If the model answer is wrong, it gets the list of problems and one more try. After that the program stops with an error.
- Busy days are now found by code from the data, not by the model.
- A student with no deadlines does not trigger an API call.
- Added 12 new tests with a fake model (no key needed), for good answers, bad JSON, unknown course, wrong dates, wrong hours and the repair attempt.
- Updated the documentation.

## Important Commits

- Commit hash: d931368
- Description: Add JSON plan output and validation
- Link: https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/d931368

## Current Functionality

`python -m src.main S001` asks the model for a JSON plan, checks it, and prints the summary, the busy days and the sessions sorted by date. Wrong student ids, missing data, bad model answers and API errors give a clear message. The core application works end to end. Tools and the agent loop are planned for the next weeks.

## Problems Encountered

1. The old Python 3.8 on my computer could not install the `openai` package. Pip tried to get a version that needs a newer Python.
2. I worked on different computers, and at first my files ended up in a downloaded copy of the repository and not in my real clone, so Git did not see them.

## Solutions

1. I limited the `openai` version in `requirements.txt` and planned to move to a newer Python.
2. I cloned my fork again, copied the new files into it and committed from there.

I also made one design choice on purpose: the program does not trust the model. It checks every date, course and number against the real data, and gives the model only one chance to fix a bad answer, so there is no endless loop.

## What I Learned

A model answer cannot be used just because it looks right. Structured output makes it possible to check the answer with code. I also learned to write tests with a fake model, so tests are fast, free and always give the same result.

## Next Week

- Turn the data functions into tools that the LLM can choose and call.
- Add tool argument validation and permission rules for each tool.
- Start multi-step execution with an execution state.
