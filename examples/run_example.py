"""Example showing how to run a skill with different model adapters.

This script can run either a prompt-based skill (which uses an LLM) or a
script-based skill (which executes a local Python script).
"""

import argparse
import sys
from pathlib import Path

# Ensure the project root is on sys.path when running this script directly.
# This lets us import `models` and `skill_runner` from the repo root.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from models.dummy_adapter import DummyModelClient
from models.openai_adapter import OpenAIModelClient
from skill_runner import discover_skills, load_skill, run_agent_tool, run_skill


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a skill from the skills/ directory")
    parser.add_argument(
        "--mode",
        choices=["direct", "agent"],
        default="direct",
        help="direct: run a single skill; agent: let the model choose a tool/skill.",
    )
    parser.add_argument(
        "--skill",
        default="summarize-text",
        help="Skill folder name under skills/ (e.g., summarize-text or pokemon-species)",
    )
    parser.add_argument(
        "--query",
        default="Summarize the following text:",
        help="User query for agent mode (tool selection).",
    )
    parser.add_argument(
        "--provider",
        default="dummy",
        choices=["dummy", "openai"],
        help="Model provider for prompt-based skills (ignored for script-based skills)",
    )
    parser.add_argument(
        "--pokemon",
        default="pikachu",
        help="For the pokemon-species skill: the name of the pokemon to look up",
    )

    args = parser.parse_args()

    skills_root = Path(__file__).resolve().parents[1] / "skills"

    model_client = None
    if args.provider == "dummy":
        model_client = DummyModelClient()
    elif args.provider == "openai":
        model_client = OpenAIModelClient(model="gpt-4.1")

    if args.mode == "agent":
        skills = discover_skills(str(skills_root))
        result = run_agent_tool(args.query, skills, model_client)
        print("=== Agent result ===")
        print(result)
        return

    # Direct mode: run a specific skill.
    skill_dir = skills_root / args.skill
    skill = load_skill(str(skill_dir))

    if args.skill == "summarize-text":
        inputs = {
            "text": """Python is a popular programming language for building web applications, data
analysis pipelines, automation scripts, and more. It has a large ecosystem of
libraries and frameworks."""
        }
    elif args.skill == "pokemon-species":
        inputs = {"name": args.pokemon}
    else:
        inputs = {}

    result = run_skill(skill, inputs, model_client)
    print(f"=== Skill result ===")
    print(result)


if __name__ == "__main__":
    main()
