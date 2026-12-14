# Semester Week 16 Progress Report

## Completed Work

- Found a gap while writing the Limitations section of the evaluation report: a goal that names two students (for example "Plan student S001 and student S002") silently used only the first id. I fixed it in `src/agent.py`. The agent now refuses such a goal in code, before any model call or tool call, with the stop reason `several_students`, the status `failed` and a clear message to the user. The same id written twice is still accepted.
- Added two tests for this case (`test_t5_two_students_in_one_request_are_refused_before_any_model_call` and `test_t5_the_same_student_named_twice_is_not_ambiguous`). The project now has 68 tests, and all of them pass.
- Checked the new behavior with the real model: the run stops with `several_students`, 0 steps and 0 tool calls, and the trace file is written.
- Updated `reports/evaluation-report.md` (68 tests, the changed limitation, a new item in the failure analysis) and the guardrail section of `src/README.md`.
- Prepared the slides for the paper presentation: 7 slides in the style of my course presentations, one slide for each question of the rubric (problem, previous work, contribution, attacks, defenses, results and limits). I studied the tables of the paper (the success rate of the 14 attacks before and after the four defenses).

## Important Commits

- Commit hash: 01c3d79
- Description: Refuse requests that name several students
- Link: https://github.com/dilnazergazyyeva/css4007-ai-agents-final/commit/01c3d79

## Current Functionality

The agent plans for one student per request. A request with two different student ids is refused before the model or any tool is used, and the reason is written to the state and to the trace. All earlier behavior is unchanged: tool selection by the model, argument validation, permission rules, human approval before saving, execution limits, `MAX_RETRIES`, the trace file and the verification of the saved file. The 68 tests pass with a fake model, and the evaluation report maps them to the 12 planned test cases.

## Problems Encountered

1. When I updated the evaluation report, some backslashes from the copied text ended up in the Markdown (`\several_students` and a broken quote), so the line did not look right.
2. The paper is written for security researchers. At first I could read the text but could not understand the two result tables and the four defenses.

## Solutions

1. I searched the report for backslashes, found the broken lines, corrected them and checked the text again before committing.
2. I explained the attacks and defenses to myself with simple examples (a stamp on a letter, a guard at the entrance, a key card for each role, a camera) and read the tables row by row: each row is a set of defenses, each column is a group of attacks, and a lower number is better. I also noted weak points of the paper for the questions: only 50 tries for each attack, the highest result of three models is used, and only one system of 6 agents is tested.

## What I Learned

When a request is unclear, the safest rule is to refuse in code before the model can guess. A limitation written in the report can become a real improvement with a test. For a research paper, I should read the tables first and ask what is counted, what is compared and what is missing. The paper's main idea, that protection must come from the design of the system and not from the prompt, is the same idea as in my permission rules in `src/tools.py`.

## Next Week

- Fill in `reports/final-report.md` (architecture, evaluation, tool selection evidence, state and trace, guardrails, the paper, and the AI assistance disclosure) and write the Week 17 report.
- Practice the paper presentation aloud with a timer (5–7 minutes) and prepare to explain one experiment from the paper.
- Practice the demonstration and an unseen guardrail scenario for the final defense.
- Do the last checks: all tests, one real run, a green check on GitHub, and the final commit hash.
