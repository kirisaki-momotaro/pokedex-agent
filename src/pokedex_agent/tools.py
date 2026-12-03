import httpx
from langchain.tools import tool

@tool
def get_pokemon(pokemon_name: str) -> dict[str, object] | str:
    """Look up a Pokémon's types, base stats, and abilities by name.

    Return a compact dictionary on success or a friendly message for an
    unknown name.
    """
    name = pokemon_name.strip().lower()
    response = httpx.get(f"https://pokeapi.co/api/v2/pokemon/{name}")

    if response.status_code == 404:
        return f"Pokémon '{pokemon_name}' was not found."

    response.raise_for_status()
    data = response.json()
    return {
        "name": data["name"],
        "types": [entry["type"]["name"] for entry in data["types"]],
        "base_stats": {entry["stat"]["name"]: entry["base_stat"] for entry in data["stats"]},
        "abilities": [entry["ability"]["name"] for entry in data["abilities"]],
        "moves": [entry["move"]["name"] for entry in data["moves"]]
    }
