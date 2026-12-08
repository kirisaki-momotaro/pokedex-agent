from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pokedex_agent.tools import (
    compare_pokemon,
    get_evolution_chain,
    get_moves,
    get_pokemon,
    get_type_matchups,
)
from langchain.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain.agents import create_agent


def main() -> None:
    load_dotenv()
    llm = ChatOpenAI(model="gpt-6-luna")

    agent = create_agent(
        model=llm,
        tools=[get_pokemon, get_type_matchups, get_moves, get_evolution_chain, compare_pokemon],
    )
    messages = [
        SystemMessage("You are a Pokedex."),
        HumanMessage("Tell me the base hp for Charizard and its evolutions")
    ]
    conversation = {"messages": messages}

    result = agent.invoke(conversation)

    run_messages = result["messages"]

    for message in run_messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                print("Tool requested:", call["name"], call["args"])        

    print("Final reply:", run_messages[-1].text)


if __name__ == "__main__":
    main()
