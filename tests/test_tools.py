from unittest.mock import Mock

import httpx
import pytest

from pokedex_agent import tools
from pokedex_agent.tools import (
    compare_pokemon,
    get_evolution_chain,
    get_moves,
    get_pokemon,
    get_type_matchups,
)


@pytest.fixture
def resources(monkeypatch):
    """Provide small PokéAPI responses keyed by resource path."""
    data = {}
    monkeypatch.setattr(tools, "cache", {})

    def respond(request):
        resource = request.url.path.removeprefix("/api/v2/")
        if resource not in data:
            return httpx.Response(404)
        return httpx.Response(200, json=data[resource])

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        monkeypatch.setattr("pokedex_agent.tools.httpx.get", client.get)
        yield data


def test_fetch_json_reuses_a_cached_response(resources, monkeypatch):
    resources["pokemon/pikachu"] = {"name": "pikachu"}
    get = Mock(wraps=httpx.get)
    monkeypatch.setattr(httpx, "get", get)
    url = "https://pokeapi.co/api/v2/pokemon/pikachu"

    assert tools._fetch_json(url) == {"name": "pikachu"}
    assert tools._fetch_json(url) == {"name": "pikachu"}
    assert get.call_count == 1


def test_fetch_json_retries_after_an_invalid_response(resources):
    resources["pokemon/pikachu"] = []
    url = "https://pokeapi.co/api/v2/pokemon/pikachu"

    with pytest.raises(ValueError, match="Expected a JSON object"):
        tools._fetch_json(url)

    resources["pokemon/pikachu"] = {"name": "pikachu"}
    assert tools._fetch_json(url) == {"name": "pikachu"}


def test_get_pokemon_returns_summary_or_a_friendly_404(resources):
    resources["pokemon/pikachu"] = {
        "name": "pikachu",
        "types": [{"type": {"name": "electric"}}],
        "stats": [{"stat": {"name": "hp"}, "base_stat": 35}],
        "abilities": [{"ability": {"name": "static"}}],
        "moves": [{"move": {"name": "thunderbolt"}}],
    }

    result = get_pokemon.invoke({"pokemon_name": " Pikachu "})

    assert result["types"] == ["electric"]
    assert result["base_stats"] == {"hp": 35}
    assert result["abilities"] == ["static"]
    assert "was not found" in get_pokemon.invoke({"pokemon_name": "unknown-mon"})


def test_type_matchups_combine_gengars_types(resources):
    resources["pokemon/gengar"] = {
        "name": "gengar",
        "types": [
            {"type": {"url": "https://pokeapi.co/api/v2/type/ghost"}},
            {"type": {"url": "https://pokeapi.co/api/v2/type/poison"}},
        ],
    }
    resources["type/ghost"] = {
        "name": "ghost",
        "damage_relations": {
            "double_damage_from": [{"name": "dark"}, {"name": "ghost"}],
            "half_damage_from": [{"name": "bug"}, {"name": "poison"}],
            "no_damage_from": [{"name": "normal"}, {"name": "fighting"}],
        },
    }
    resources["type/poison"] = {
        "name": "poison",
        "damage_relations": {
            "double_damage_from": [{"name": "ground"}, {"name": "psychic"}],
            "half_damage_from": [{"name": "bug"}, {"name": "poison"}, {"name": "fighting"}],
            "no_damage_from": [],
        },
    }

    result = get_type_matchups.invoke({"pokemon_name": "gengar"})

    assert result["weaknesses"] == {"dark": 2, "ghost": 2, "ground": 2, "psychic": 2}
    assert result["resistances"]["bug"] == 0.25
    assert set(result["immunities"]) == {"normal", "fighting"}


def test_get_moves_filters_by_version_group(resources):
    resources["pokemon/pikachu"] = {
        "name": "pikachu",
        "moves": [
            {
                "move": {"name": "thunderbolt"},
                "version_group_details": [{"version_group": {"name": "scarlet-violet"}}],
            },
            {
                "move": {"name": "bide"},
                "version_group_details": [{"version_group": {"name": "red-blue"}}],
            },
        ],
    }

    assert get_moves.invoke({"pokemon_name": "pikachu"})["moves"] == ["thunderbolt", "bide"]
    result = get_moves.invoke({"pokemon_name": "pikachu", "version_group": "Scarlet Violet"})
    assert result["moves"] == ["thunderbolt"]


def test_evolution_chain_keeps_branch_relationships(resources):
    resources["pokemon/eevee"] = {
        "species": {"url": "https://pokeapi.co/api/v2/pokemon-species/eevee"},
    }
    resources["pokemon-species/eevee"] = {
        "evolution_chain": {"url": "https://pokeapi.co/api/v2/evolution-chain/67"},
    }
    resources["evolution-chain/67"] = {
        "chain": {
            "species": {"name": "eevee"},
            "evolves_to": [
                {"species": {"name": "umbreon"}, "evolves_to": []},
                {"species": {"name": "sylveon"}, "evolves_to": []},
            ],
        },
    }

    result = get_evolution_chain.invoke({"pokemon_name": "eevee"})

    assert result == {
        "base_species": "eevee",
        "evolutions": [{"from": "eevee", "to": "umbreon"}, {"from": "eevee", "to": "sylveon"}],
    }


def test_compare_pokemon_reports_stats_and_totals(resources):
    resources["pokemon/pikachu"] = {
        "name": "pikachu",
        "stats": [
            {"stat": {"name": "hp"}, "base_stat": 35},
            {"stat": {"name": "speed"}, "base_stat": 90},
        ],
    }
    resources["pokemon/raichu"] = {
        "name": "raichu",
        "stats": [
            {"stat": {"name": "hp"}, "base_stat": 60},
            {"stat": {"name": "speed"}, "base_stat": 110},
        ],
    }

    result = compare_pokemon.invoke({"first_name": "pikachu", "second_name": "raichu"})

    assert result["pokemon"] == [
        {"name": "pikachu", "base_stats": {"hp": 35, "speed": 90}, "total": 125},
        {"name": "raichu", "base_stats": {"hp": 60, "speed": 110}, "total": 170},
    ]
