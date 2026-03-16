"""A simple, model-agnostic skill runner.

This runner supports the Agent Skills format (a skill folder containing
`SKILL.md` plus optional `scripts/` or other resources).
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Type

from models.base import ModelClient


def _parse_yaml_frontmatter(text: str) -> Dict[str, Any]:
    """Parse a minimal YAML frontmatter block from markdown.

    This is intentionally small and only supports simple key: value pairs and
    one-level nested maps (e.g., `metadata:`).
    """

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter ('---')")

    parsed: Dict[str, Any] = {}
    stack = [parsed]
    indent_levels = [0]

    for raw in lines[1:]:
        if raw.strip() == "---":
            break
        if not raw.strip():
            continue

        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if ":" not in line:
            continue

        key, value = [p.strip() for p in line.split(":", 1)]
        # Treat empty value as start of nested map
        if not value:
            # Pop stack to the correct parent based on indent
            while indent_levels and indent < indent_levels[-1]:
                stack.pop()
                indent_levels.pop()

            new_map: Dict[str, Any] = {}
            stack[-1][key] = new_map
            stack.append(new_map)
            indent_levels.append(indent + 2)
            continue

        # Pop stack to the correct parent based on indent
        while indent_levels and indent < indent_levels[-1]:
            stack.pop()
            indent_levels.pop()

        # Remove surrounding quotes if present
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]

        stack[-1][key] = value

    return parsed


def _render_prompt(template: str, inputs: Dict[str, Any]) -> str:
    """Render a prompt template with inputs.

    This is intentionally minimal; it uses Python format strings.
    """
    return template.format(**inputs)


def load_skill(skill_dir: str) -> Dict[str, Any]:
    """Load a skill folder following the Agent Skills format."""

    root = Path(skill_dir)
    meta_md = root / "SKILL.md"
    if not meta_md.exists():
        raise FileNotFoundError(f"Skill not found: {meta_md}")

    text = meta_md.read_text(encoding="utf-8")
    meta = _parse_yaml_frontmatter(text)

    # Validate required metadata fields
    name = meta.get("name")
    if not name:
        raise ValueError("SKILL.md must include a `name` field in the frontmatter")
    if name != root.name:
        raise ValueError(
            f"Skill folder name must match `name` field. Folder is '{root.name}', name is '{name}'"
        )

    description = meta.get("description", "")

    prompt_path = root / "prompt.txt"
    prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else None

    script_path = root / "scripts" / "run.py"
    has_script = script_path.exists()

    return {
        "name": name,
        "description": description,
        "root": root,
        "prompt": prompt,
        "script": str(script_path) if has_script else None,
    }


def discover_skills(skills_root: str) -> Dict[str, Dict[str, Any]]:
    """Discover and load all skills under a directory.

    Returns a dictionary mapping skill name -> skill metadata.
    """
    base = Path(skills_root)
    skills: Dict[str, Dict[str, Any]] = {}
    for child in sorted(base.iterdir()):
        if not child.is_dir():
            continue
        try:
            skill = load_skill(str(child))
            skills[skill["name"]] = skill
        except Exception:
            # Ignore invalid skill directories.
            continue
    return skills


def build_tool_call_prompt(skills: Dict[str, Dict[str, Any]], user_query: str) -> str:
    """Build a prompt asking a model to choose a skill (tool) and return a tool call."""

    tool_list = "\n".join(
        f"- {s['name']}: {s['description']}" for s in skills.values()
    )

    return (
        "You are an agent that can call tools to solve user requests. "
        "Each tool is a skill with a name and description. "
        "When you decide which tool to use, respond with only a JSON object (no surrounding text) "
        "using this format:\n\n"
        "{\"tool\": \"<tool-name>\", \"inputs\": { ... }}\n\n"
        "Available tools:\n"
        f"{tool_list}\n\n"
        "User request:\n"
        f"{user_query}\n"
    )


def run_agent_tool(
    user_request: str,
    skills: Dict[str, Dict[str, Any]],
    model_client: ModelClient,
    *,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
) -> Dict[str, Any]:
    """Run an agent-style tool selection.

    The model is asked to choose one skill and return a JSON tool call.
    """
    prompt = build_tool_call_prompt(skills, user_request)
    raw = model_client.generate(prompt=prompt, max_tokens=max_tokens, temperature=temperature)

    call = _parse_json_like(raw)
    if call is None:
        raise ValueError(
            "Agent response did not contain valid JSON.\n"
            f"Raw output: {raw!r}"
        )

    tool = call.get("tool")
    inputs = call.get("inputs")
    if not tool or not isinstance(inputs, dict):
        raise ValueError(
            "Agent tool call must be a JSON object with `tool` (string) and `inputs` (object)."
        )

    skill = skills.get(tool)
    if not skill:
        raise ValueError(f"Agent selected unknown tool: {tool}")

    # If the selected skill is a prompt-based skill, pass the same model_client.
    model_arg = model_client if skill.get("prompt") else None
    return run_skill(skill, inputs, model_arg, max_tokens=max_tokens, temperature=temperature)


def _parse_json_like(text: str) -> Optional[Dict[str, Any]]:
    """Attempt to extract the first JSON object found inside text."""
    # Simple approach: find the first '{' and the last '}' and try to parse.
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None

    candidate = text[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _run_script(script_path: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a skill script and return its structured output."""

    # Ensure the script directory is on sys.path so local imports work.
    script_dir = str(Path(script_path).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    module_globals = runpy.run_path(script_path, run_name="skill_module")

    # Prefer explicit `main()` entrypoint, then `run()`.
    if "main" in module_globals and callable(module_globals["main"]):
        return module_globals["main"](inputs)
    if "run" in module_globals and callable(module_globals["run"]):
        return module_globals["run"](inputs)

    raise ValueError(
        "Skill script must define a callable `main(inputs)` or `run(inputs)` entrypoint."
    )


def run_skill(
    skill: Dict[str, Any],
    inputs: Dict[str, Any],
    model_client: Optional[ModelClient] = None,
    *,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
) -> Dict[str, Any]:
    """Execute a skill.

    If the skill includes a script (`scripts/run.py`), that script is executed.
    Otherwise, the skill must include a prompt template that is sent to a model.
    """
    if skill.get("script"):
        return _run_script(skill["script"], inputs)

    prompt = skill.get("prompt")
    if not prompt:
        raise ValueError("Skill has no prompt and no script to run.")

    if model_client is None:
        raise ValueError("A model_client is required to run prompt-based skills.")

    prompt_text = _render_prompt(prompt, inputs)
    raw = model_client.generate(
        prompt=prompt_text,
        max_tokens=max_tokens,
        temperature=temperature,
    )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(
            "Skill output was not valid JSON. "
            "Ensure the prompt asks the model to emit only JSON.\n"
            f"Raw output: {raw!r}\n"
            f"JSON error: {e}"
        )

    return parsed


def get_model_client(client_type: Type[ModelClient], **kwargs: Any) -> ModelClient:
    """Create a model client instance.

    This is the only place that depends on model-specific adapters.
    """
    return client_type(**kwargs)
