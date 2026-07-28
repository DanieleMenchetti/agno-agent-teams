# Agno Agent Teams

Example of Claude Code's [agent teams pattern](https://code.claude.com/docs/en/agent-teams)
reimplemented with [Agno](https://docs.agno.com/) and Gemini 2.5 Flash.

Unlike a subagents pipeline, where a lead hands off one focused sub-task at a
time, agent teams work from a **shared, dependency-aware task list**: the
lead decomposes the goal into tasks, independent tasks run concurrently, and
dependent tasks wait until their prerequisite completes. This uses Agno's
built-in `mode="tasks"` Team, which backs that behavior with a real task
list (`create_task` / `execute_task` / `execute_tasks_parallel` /
`mark_all_complete`) instead of anything hand-rolled.

Three teammates own a feature end to end:

| Teammate      | Owns                                         |
|---------------|-----------------------------------------------|
| `Backend Dev` | Implements the function in `calculator.py`    |
| `Test Writer` | Writes unit tests (depends on the implementation) |
| `Docs Writer` | Adds a README usage example (depends on the implementation, runs in parallel with tests) |

The lead runs the implementation task first, then fires the test and docs
tasks together with `execute_tasks_parallel` once their dependency clears,
and calls `mark_all_complete` when the task list is fully resolved.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell/cmd)
# source .venv/bin/activate    # macOS/Linux

pip install -r requirements.txt
cp .env.example .env   # then paste your key: https://ai.google.dev/gemini-api/docs/api-key
python team_example.py
```
