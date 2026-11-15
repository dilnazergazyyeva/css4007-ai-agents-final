# Deadline Planner Agent (prototype)

A study planner for university students. Week 11 version: it reads one student's courses and deadlines from a mock data file, sorts the deadlines in code, and asks an LLM to write a short study plan.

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

`--dry-run` prints the prompt and does not call the API. It is useful for checking the prompt and for working without a key.

Students in the mock data: S001, S002, S003. S003 has one course with no deadlines on purpose.

## Tests

```
python -m unittest discover -s tests
```

## Files

- `src/main.py`: entry point, builds the prompt.
- `src/llm_client.py`: the only place that calls the API. Retries temporary errors (connection, rate limit) up to MAX_RETRIES times and stops on other errors.
- `src/data_loader.py`: reads the mock data, checks the student id, sorts deadlines.
- `src/data/mock_data.json`: students, courses, deadlines.
- `tests/test_data_loader.py`: tests for the data code.

## Decisions

- Dates are sorted by normal code, not by the LLM, because code does not make mistakes with dates.
- The system prompt tells the model to use only the given deadlines. In later weeks this will also be enforced in code.
