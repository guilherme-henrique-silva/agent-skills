"""Skill runner entrypoint.

This script is the canonical entrypoint for the `pokemon-species` skill.
"""

from __future__ import annotations

from typing import Any, Dict

from select_species import run


def main(inputs: Dict[str, Any]) -> Dict[str, Any]:
    return run(inputs)
