from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pokedex_agent.tools import get_pokemon
from langchain.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain.agents import create_agent


def main() -> None:
    load_dotenv()
    llm = ChatOpenAI(model="gpt-6-luna")

    agent = create_agent(model=llm, tools=[get_pokemon])
    messages = [
        SystemMessage("You are a Pokedex."),
        HumanMessage("Tell me the base hp for Charizard")
    ]
    conversation = {"messages": messages}

    result = agent.invoke(conversation)

    run_messages = result["messages"]

    for message in run_messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                print("Tool requested:", call["name"], call["args"])        

    print("Final reply:", run_messages[-1].text)
