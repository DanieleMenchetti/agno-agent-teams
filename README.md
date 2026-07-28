# Agno Agent Teams

Example of Claude Code's [subagents pattern](https://code.claude.com/docs/en/agent-teams)
reimplemented with [Agno](https://docs.agno.com/) and Gemini 2.5 Flash.

A lead agent (`Team`) never touches files directly. It delegates to three
specialist subagents, each scoped to one job and one set of tools:

| Subagent      | Mirrors (Claude Code)      | Job                                   | Tools                    |
|---------------|-----------------------------|----------------------------------------|---------------------------|
| `Explorer`    | `Explore`                   | Locate & describe the relevant code    | `FileTools` (read-only)   |
| `Implementer` | `general-purpose`           | Write a concrete fix                   | none (reasoning only)     |
| `Reviewer`    | `code-reviewer`              | Approve or request changes on the fix  | none (reasoning only)     |

The lead's `instructions` encode the delegation workflow (explore → implement
→ review → revise-if-needed → synthesize), the same role Claude Code's
orchestrator plays when it hands work to subagents and merges their results.

`sample_project/calculator.py` ships with two real bugs (division by zero,
average of an empty list) for the task force to find and fix.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell/cmd)
# source .venv/bin/activate    # macOS/Linux

pip install -r requirements.txt
cp .env.example .env   # then paste your key: https://ai.google.dev/gemini-api/docs/api-key
python team_example.py
```
