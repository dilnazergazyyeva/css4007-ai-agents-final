## Week 11 Progress Report

## Completed Work

- Set up the Python environment (virtual environment, requirements, `.env` for the key).
- Made the mock data: 3 students, 5 courses, deadlines (one course has none, two deadlines fall on the same day).
- Connected the LLM API in `src/llm_client.py`, with a timeout and retries for temporary errors.
- Built the first working request: the program takes a student id, sorts the deadlines in code, and asks the model for a short study plan.
- Added basic documentation (`src/README.md`) and 5 unit tests for the data code.

## Important Commits

- Commit hash: 6e5b753
- Description: Add LLM client and first study plan request
- Link: https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/6e5b753

## Current Functionality

`python -m src.main S001` prints a study plan from the model. Wrong student ids and missing data give a clear error message. API errors are caught and do not crash the program. `--dry-run` shows the prompt without calling the API. There are no tools or agent loop yet.

## Problems Encountered

1. PowerShell would not let me activate the virtual environment. It said that running scripts is disabled on this computer.
2. My `.env` file used different variable names than my code (`OPENAI_API_KEY` and `MODEL_NAME` instead of `LLM_API_KEY` and `LLM_MODEL`), so the program could not find my key.
3. The first run failed with `No module named 'openai'`. I had installed the packages before activating the environment, so the new environment was empty.

## Solutions

1. I changed the execution policy for my user only (`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`) and activated the environment again.
2. I renamed the variables in `.env` to match `_env.example`. Now the code reads the key and the model name from the same names that the course template uses.
3. I ran `pip install -r requirements.txt` again while the environment was active. After that the first request to the model worked.

## What I Learned

An LLM call is a normal network request, and it can fail. The program has to handle this (timeout, retries, a clear error). I also learned to keep the API key in `.env` and out of the repository. Sorting dates is better done in code, because the model can make mistakes with it.

## Next Week

- Move the planner into clear functions and ask the model for structured output (JSON).
- Validate the model answer against the mock data.
- Add input validation and more tests.
