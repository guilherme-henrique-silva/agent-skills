---
name: pokemon-species
description: Find a Pokémon species from the National Pokédex list by name.
---

## Pokémon species selection skill

This skill helps you look up a Pokémon species entry by its **name** using the PokéAPI.

### When to use this skill

Use this skill when the user wants data about a Pokémon species (e.g., "Bulbasaur") and you want to return structured information (name and URL) from the PokéAPI National Dex.

### How it works

1. The skill runs `scripts/select_species.py`.
2. That script fetches the pokédex list from:
   `https://pokeapi.co/api/v2/pokedex/1`
3. It looks for a species whose name matches the provided input (case-insensitive).
4. It returns a JSON object with the species data.

### Inputs

- `name` (string): The name of the Pokémon species to look up.

### Output

A JSON object:

```json
{
  "name": "bulbasaur",
  "url": "https://pokeapi.co/api/v2/pokemon-species/1/"
}
```
