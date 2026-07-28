"""
Agno equivalent of Claude Code's "subagents" pattern
(https://code.claude.com/docs/en/agent-teams):

  - A lead agent receives the user's task and never touches files itself.
  - It delegates focused sub-tasks to specialist subagents, each scoped to
    one job and one set of tools (mirrors Claude Code's Explore /
    general-purpose / code-reviewer agents).
  - The lead synthesizes the subagents' outputs into one final answer.

Requires: GOOGLE_API_KEY env var (Google AI Studio key for Gemini).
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

explorer = Agent(
    name="Explorer",
    role="Locate and summarize the code relevant to the task. Read-only.",
    model=Gemini(id=MODEL_ID),
    tools=[
        FileTools(
            base_dir=REPO_ROOT,
            enable_save_file=False,
            enable_delete_file=False,
            enable_replace_file_chunk=False,
        )
    ],
    instructions=[
        "Find the file(s) relevant to the task and read them with read_file.",
        "Report back the exact function names, line content, and what's wrong.",
        "Do not propose a fix yourself, only describe the current behavior.",
    ],
)

implementer = Agent(
    name="Implementer",
    role="Write a concrete code fix for a bug that has already been located.",
    model=Gemini(id=MODEL_ID),
    instructions=[
        "You will be given a description of a bug and its location.",
        "Return the corrected function(s) as a complete code block, "
        "plus one sentence explaining the fix.",
        "Do not invent new files or unrelated changes.",
    ],
)

reviewer = Agent(
    name="Reviewer",
    role="Critically review a proposed code fix before it ships.",
    model=Gemini(id=MODEL_ID),
    instructions=[
        "Check the proposed fix for correctness, edge cases, and regressions.",
        "Respond with either 'APPROVED' or 'CHANGES REQUESTED' followed by why.",
    ],
)

task_force = Team(
    name="Software Task Force",
    model=Gemini(id=MODEL_ID),
    members=[explorer, implementer, reviewer],
    markdown=True,
    show_members_responses=True,
    instructions=[
        "You coordinate a small engineering task force. For every task:",
        "1. Ask the Explorer to locate and describe the relevant code.",
        "2. Pass the Explorer's findings to the Implementer and ask for a fix.",
        "3. Send the proposed fix to the Reviewer for approval.",
        "4. If changes are requested, send the feedback back to the "
        "Implementer and repeat step 3.",
        "5. Once approved, present the final fix and a short summary of "
        "what was wrong and why the fix resolves it.",
    ],
)

if __name__ == "__main__":
    task_force.print_response(
        "There's a bug in sample_project/calculator.py: divide() crashes on "
        "division by zero, and average() crashes on an empty list. Find it, "
        "fix it, and have the fix reviewed before presenting it.",
        stream=True,
    )
