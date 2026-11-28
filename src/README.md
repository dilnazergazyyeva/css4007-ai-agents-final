# Deadline Planner Agent (prototype)

A study planner for university students. It reads one student's courses and deadlines from a mock data file, asks an LLM for a study plan as JSON, and checks the answer with code before showing it.

There are no tools or agent loop yet. Those come in weeks 13 and 14.

## Setup

1. Create a virtual environment and install the packages:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Copy `_env.example` to `.env` and fill in the values:
   ```
   LLM_API_KEY=your key
   LLM_MODEL=model name
   LLM_BASE_URL=only if your provider needs it
   ```
   `.env` must never be committed. It is listed in `.gitignore`.

## Run

```
python -m src.main S001
python -m src.main S001 --dry-run
```

`--dry-run` prints the prompt and does not call the API.

Students in the mock data: S001, S002, S003. S003 has a course with no deadlines on purpose, so the program says there is nothing to plan and does not call the model.

## How it works

1. The data code loads the student's courses and sorts the deadlines.
2. The prompt gives the model today's date, the courses and the deadlines, and asks for JSON only.
3. The answer is parsed and checked (see below).
4. If the answer is wrong, the model gets the list of problems and one more try.
5. If it is still wrong, the program stops with an error and shows the problems. It never prints an unchecked plan.
6. Busy days (two or more deadlines on one day) are found by code, not by the model.

## What is checked

- Student id format and that the student exists.
- The answer is valid JSON with a summary and a non-empty plan.
- Every session has date, course, task and hours.
- The date is real, not in the past, and not after the last deadline of that course.
- The course exists and has deadlines.
- Hours are a number from 0 to 8, and not more than 8 hours in one day.
- Every course that has a deadline appears in the plan.
- No more than 20 sessions.

## Tests

```
python -m unittest discover -s tests
```

The planner tests use a fake model, so they do not need a key or internet.

## Files

- `src/main.py`: entry point and output.
- `src/planner.py`: prompt, JSON parsing, validation, repair attempt.
- `src/llm_client.py`: the only place that calls the API. Retries temporary errors (connection, rate limit) and stops on other errors.
- `src/data_loader.py`: reads the mock data, checks the student id, sorts deadlines.
- `src/data/mock_data.json`: students, courses, deadlines.
- `tests/`: unit tests.

## Decisions

- Dates and busy days are handled by normal code, because code does not make mistakes with dates.
- The model is not trusted: its JSON is validated against the real data.
- The model gets only one repair attempt, so a bad answer cannot cause an endless loop.
