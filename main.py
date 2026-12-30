import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.errors import GraphRecursionError

from chatbot import build_chatbot
from database import open_database


def main():
    load_dotenv(Path(__file__).with_name(".env"))

    if not os.getenv("GOOGLE_API_KEY", "").strip():
        print("Add your Google Gemini API key to the .env file.")
        return

    model = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        temperature=0,
    )
    config = {
        "configurable": {"thread_id": "local-cli"},
        "recursion_limit": 12,
    }

    with open_database() as checkpointer:
        chatbot = build_chatbot(model, checkpointer)
        print("Assistant ready. Type exit to quit.")

        while True:
            try:
                message = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if message.lower() in {"exit", "quit", "bye"}:
                break
            if not message:
                continue

            try:
                response = chatbot.invoke(
                    {"messages": [HumanMessage(content=message)]},
                    config=config,
                )
                print("AI:", response["messages"][-1].text)
            except GraphRecursionError:
                print("The assistant exceeded its tool execution limit.")
            except Exception as exc:
                print(f"Request failed ({type(exc).__name__}). Check your API configuration.")

if __name__ == "__main__":
    main()
