"""Select a Pokémon species by name from the National Pokédex.

This script is intended to be run via the skill runner.

Expected input:
    {"name": "bulbasaur"}

Output (printed to stdout):
    {"name": "bulbasaur", "url": "https://pokeapi.co/api/v2/pokemon-species/1/"}
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import requests


def run(inputs: Dict[str, Any]) -> Dict[str, Any]:
    name = str(inputs.get("name", "")).strip().lower()
    if not name:
        raise ValueError("Missing required input: name")

    resp = requests.get("https://pokeapi.co/api/v2/pokedex/1", timeout=10)
    resp.raise_for_status()
    data = resp.json()

    species_list = data.get("pokemon_entries") or []
    for entry in species_list:
        species = entry.get("pokemon_species") or {}
        if species.get("name", "").strip().lower() == name:
            return {"name": species.get("name"), "url": species.get("url")}

    raise ValueError(f"Pokémon species not found: {name}")


if __name__ == "__main__":
    import sys

    payload = json.load(sys.stdin)
    result = run(payload)
    json.dump(result, sys.stdout)
