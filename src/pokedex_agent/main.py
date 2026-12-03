from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pokedex_agent.tools import get_pokemon 
from langchain.messages import HumanMessage, AIMessage, SystemMessage


def main() -> None:
    load_dotenv()
    llm = ChatOpenAI(model="gpt-6-luna")
    llm.bind_tools([get_pokemon])


    conversation = [
        SystemMessage("You are a Pokedex."),
        HumanMessage("Pikachu base hp")
    ]
    
    ai_msg = llm.invoke(conversation)

    for tool_call in ai_msg.tool_calls:
        # View tool calls made by the model
        print(f"Tool: {tool_call['name']}")
        print(f"Args: {tool_call['args']}")

    print(ai_msg.text)
