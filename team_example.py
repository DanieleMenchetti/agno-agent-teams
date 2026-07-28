"""
Agno equivalent of Claude Code's "Agent Teams" pattern
(https://code.claude.com/docs/en/agent-teams):

  - A lead agent breaks the goal into a shared, dependency-aware task list
    instead of hand-holding each step (contrast with the plain "subagents"
    pattern, where the lead delegates one focused sub-task at a time).
  - Teammates each own a piece of the work; independent tasks run
    concurrently, dependent tasks wait until their prerequisite is done.
  - The lead keeps assigning/running tasks until the task list is fully
    resolved, then reports the outcome.

This maps onto Agno's built-in `mode="tasks"` Team, which gives the lead
create_task / execute_task / execute_tasks_parallel / mark_all_complete
tools backed by a real shared task list (with pending/in_progress/
completed/failed/blocked status and dependencies) instead of anything
hand-rolled here.

Requires: GOOGLE_API_KEY in a .env file (Google AI Studio key for Gemini).
Install:  pip install -r requirements.txt
Run:      python team_example.py
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from agno.agent import Agent
from agno.models.google import Gemini
from agno.team import Team
from agno.tools.file import FileTools

REPO_ROOT = Path(__file__).parent

load_dotenv(REPO_ROOT / ".env")

if not os.environ.get("GOOGLE_API_KEY"):
    sys.exit("Set GOOGLE_API_KEY in a .env file before running this example.")

MODEL_ID = "gemini-2.5-flash"


def file_tools():
    return FileTools(base_dir=REPO_ROOT)


backend_dev = Agent(
    name="Backend Dev",
    role="Implement Python functions in sample_project/calculator.py.",
    model=Gemini(id=MODEL_ID),
    tools=[file_tools()],
    instructions=[
        "Write minimal, correct Python. Validate inputs where a bad value "
        "would otherwise raise a confusing error.",
        "Only edit sample_project/calculator.py unless told otherwise.",
    ],
)

test_writer = Agent(
    name="Test Writer",
    role="Write unit tests for functions in sample_project/calculator.py.",
    model=Gemini(id=MODEL_ID),
    tools=[file_tools()],
    instructions=[
        "Read the target function in calculator.py before writing tests for it.",
        "Write tests to sample_project/test_calculator.py using plain assert "
        "statements. Cover the happy path and at least one edge case.",
    ],
)

docs_writer = Agent(
    name="Docs Writer",
    role="Document new functionality in README.md.",
    model=Gemini(id=MODEL_ID),
    tools=[file_tools()],
    instructions=[
        "Read the target function in calculator.py before documenting it.",
        "Add a short usage example under a 'Calculator' section in README.md.",
    ],
)

feature_team = Team(
    name="Feature Team",
    model=Gemini(id=MODEL_ID),
    mode="tasks",
    members=[backend_dev, test_writer, docs_writer],
    markdown=True,
    show_members_responses=True,
    instructions=[
        "Assign implementation work to Backend Dev, tests to Test Writer, "
        "and docs to Docs Writer.",
        "The test and docs tasks depend on the implementation task's result, "
        "since they need the final function signature and behavior.",
        "Test and docs tasks don't depend on each other, run them together "
        "with execute_tasks_parallel once the implementation is done.",
        "depends_on takes the task ID (the short code in brackets from "
        "create_task's confirmation, e.g. '6fb9c966'), never the task title. "
        "Create the implementation task first, read its ID back from the "
        "confirmation or list_tasks(), then pass that ID as depends_on for "
        "the test and docs tasks.",
    ],
)

if __name__ == "__main__":
    feature_team.print_response(
        "Add a `percentage(part, whole)` function to sample_project/calculator.py "
        "that returns what percent `part` is of `whole`, raising ValueError if "
        "`whole` is 0. It needs unit tests and a README usage example before "
        "this is done.",
        stream=True,
    )
