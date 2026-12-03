from typing import Any
from urllib.parse import quote

import httpx
from langchain.tools import tool

_API_URL = "https://pokeapi.co/api/v2/"
cache = {}

def _fetch_json(url: str) -> dict[str, Any]:
    """Fetch a JSON object and keep requests to linked resources on PokéAPI."""
    if not url.startswith(_API_URL):
        raise ValueError("Expected a PokéAPI resource URL")

    if url in cache:
        return cache[url]    

    response = httpx.get(url)
    response.raise_for_status()
    data = response.json()
       
    
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from PokéAPI")

    cache[url] = data 
    
    return data


def _pokemon_data(pokemon_name: str) -> dict[str, Any] | None:
    """Normalize a Pokémon name and return None when it cannot be found."""
    name = pokemon_name.strip().lower()
    if name in {"", ".", ".."}:
        return None

    try:
        return _fetch_json(f"{_API_URL}pokemon/{quote(name, safe='')}")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return None
        raise


def _base_stats(data: dict[str, Any]) -> dict[str, int]:
    """Map each stat name to its base value for direct lookup and comparison."""
    return {entry["stat"]["name"]: entry["base_stat"] for entry in data["stats"]}


@tool
def get_pokemon(pokemon_name: str) -> dict[str, object] | str:
    """Look up a Pokémon's types, base stats, and abilities by name.

    Return a compact dictionary on success or a friendly message for an
    unknown name.
    """
    data = _pokemon_data(pokemon_name)
    if data is None:
        return f"Pokémon '{pokemon_name}' was not found."

    return {
        "name": data["name"],
        "types": [entry["type"]["name"] for entry in data["types"]],
        "base_stats": _base_stats(data),
        "abilities": [entry["ability"]["name"] for entry in data["abilities"]],
        "moves": [entry["move"]["name"] for entry in data["moves"]],
    }


@tool
def get_type_matchups(pokemon_name: str) -> dict[str, object] | str:
    """Find a Pokémon's defensive weaknesses, resistances, and immunities.

    Combines both types when applicable. Multipliers describe incoming damage
    before effects such as abilities or held items.
    """
    data = _pokemon_data(pokemon_name)
    if data is None:
        return f"Pokémon '{pokemon_name}' was not found."

    multipliers: dict[str, float] = {}
    types = []
    for entry in data["types"]:
        pokemon_type = _fetch_json(entry["type"]["url"])
        types.append(pokemon_type["name"])
        relations = pokemon_type["damage_relations"]
        for relation, factor in (
            ("double_damage_from", 2.0),
            ("half_damage_from", 0.5),
            ("no_damage_from", 0.0),
        ):
            for attack_type in relations[relation]:
                name = attack_type["name"]
                multipliers[name] = multipliers.get(name, 1.0) * factor

    return {
        "name": data["name"],
        "types": types,
        "weaknesses": {name: factor for name, factor in multipliers.items() if factor > 1},
        "resistances": {name: factor for name, factor in multipliers.items() if 0 < factor < 1},
        "immunities": [name for name, factor in multipliers.items() if factor == 0],
    }


@tool
def get_moves(pokemon_name: str, version_group: str | None = None) -> dict[str, object] | str:
    """List a Pokémon's learnable moves, optionally for a PokéAPI version group.

    Use a version group such as scarlet-violet when the user asks about a game.
    Without a version group the list combines moves across games.
    """
    data = _pokemon_data(pokemon_name)
    if data is None:
        return f"Pokémon '{pokemon_name}' was not found."

    if version_group is not None:
        version_group = version_group.strip().lower().replace(" ", "-")

    moves = []
    for entry in data["moves"]:
        if version_group is None or any(
            detail["version_group"]["name"] == version_group
            for detail in entry["version_group_details"]
        ):
            moves.append(entry["move"]["name"])
    return {"name": data["name"], "version_group": version_group, "moves": moves}


def _evolution_edges(link: dict[str, Any]) -> list[dict[str, str]]:
    """Flatten the nested chain while preserving which species evolves into which."""
    edges = []
    for evolution in link["evolves_to"]:
        edges.append({"from": link["species"]["name"], "to": evolution["species"]["name"]})
        edges.extend(_evolution_edges(evolution))
    return edges


@tool
def get_evolution_chain(pokemon_name: str) -> dict[str, object] | str:
    """Show every branch of a Pokémon's species evolution chain.

    Each evolution lists the species it evolves from and the species it becomes.
    """
    data = _pokemon_data(pokemon_name)
    if data is None:
        return f"Pokémon '{pokemon_name}' was not found."

    species = _fetch_json(data["species"]["url"])
    chain = _fetch_json(species["evolution_chain"]["url"])["chain"]
    return {"base_species": chain["species"]["name"], "evolutions": _evolution_edges(chain)}


@tool
def compare_pokemon(first_name: str, second_name: str) -> dict[str, object] | str:
    """Compare two Pokémon using their individual base stats and base stat totals."""
    comparison = []
    for name in (first_name, second_name):
        data = _pokemon_data(name)
        if data is None:
            return f"Pokémon '{name}' was not found."

        stats = _base_stats(data)
        comparison.append({"name": data["name"], "base_stats": stats, "total": sum(stats.values())})
    return {"pokemon": comparison}
