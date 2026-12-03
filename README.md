# Pokédex Agent

A Python CLI I’m building to learn how LangChain agents use tools. It looks up Pokémon in PokéAPI and prints the tools the model requested alongside its final answer.

## Run it

You’ll need [uv](https://docs.astral.sh/uv/), Python 3.12 or newer, and an OpenAI API key.

```bash
uv sync --locked
```

Create a `.env` file in the project root:

```dotenv
OPENAI_API_KEY=your-key-here
```

```bash
uv run pokedex-agent
```

The CLI runs one prompt from [main.py](src/pokedex_agent/main.py). Edit that prompt to try another question. If your API key lacks access to the configured model, choose an OpenAI model that supports tool calling in the same file.

## Tools

| Tool | What it does |
| --- | --- |
| `get_pokemon` | Looks up types, base stats, abilities, and moves. |
| `get_type_matchups` | Combines both defensive types to find weaknesses, resistances, and immunities. |
| `get_moves` | Lists learnable moves and can filter by game version group. |
| `get_evolution_chain` | Shows branches in a Pokémon’s evolution chain. |
| `compare_pokemon` | Compares individual base stats and totals for two Pokémon. |

The bundled prompt asks about Charizard’s base HP and evolution chain. Another prompt to try is “What is Gengar weak to?”

```mermaid
flowchart LR
    CLI["CLI"] --> Agent["LangChain create_agent"]
    Agent <--> Model["OpenAI chat model"]
    Agent <--> Tools["Pokédex tools"]
    Tools --> Cache["In-memory response cache"]
    Cache -->|Cache miss| API["PokéAPI"]
```

## Tests

```bash
uv run --locked pytest -q
```

Seven tests cover the tools and cache behavior using mocked PokéAPI responses. They run without an API key.

## Current limits

- The cache is shared by the tools for one run and resets when the process exits.
- The CLI runs a single prompt. Conversation memory, a web API, and model evals are future stages.
