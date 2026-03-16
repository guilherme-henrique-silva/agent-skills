# Agent Skills (Python)

This minimal example shows how to build a **model-agnostic skill runner** that follows the Agent Skills format (a skill folder with `SKILL.md`).

## Concepts

- **Skill**: A directory under `skills/` containing `SKILL.md`, plus optional `scripts/`, `assets/`, or other resources.
- **Adapter**: A small wrapper around an LLM provider (OpenAI, local, etc.).
- **Runner**: Loads a skill, then either executes a script (`scripts/run.py`) or sends a prompt to the chosen model.

## Getting started

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Run the example (direct skill execution):

```bash
python examples/run_example.py --skill summarize-text
```

3. Run the Pokémon skill (script-based):

```bash
python examples/run_example.py --skill pokemon-species --pokemon bulbasaur
```

4. Run in **tool-style agent mode** (model chooses the best skill):

```bash
python examples/run_example.py --mode agent --query "Find data for Bulbasaur" --provider openai
```

5. Swap models (prompt-based skills only):

```bash
python examples/run_example.py --skill summarize-text --provider openai
```
