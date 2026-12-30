import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from chatbot import build_chatbot
from database import open_database
from tools import add_numbers


class TestChatbot(unittest.TestCase):
    def test_add_numbers(self):
        self.assertEqual(add_numbers.invoke({"a": 25, "b": 17}), 42)

    def test_graph_without_tool(self):
        model = Mock()
        model.bind_tools.return_value = model
        model.invoke.return_value = AIMessage(content="Hello!")
        chatbot = build_chatbot(model)

        result = chatbot.invoke(
            {"messages": [HumanMessage(content="Hello")]},
            config={"configurable": {"thread_id": "test-chat"}},
        )

        self.assertEqual(result["messages"][-1].text, "Hello!")
        self.assertEqual(model.invoke.call_count, 1)

    def test_graph_with_tool(self):
        model = Mock()
        model.bind_tools.return_value = model
        model.invoke.side_effect = [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "add_numbers",
                        "args": {"a": 25, "b": 17},
                        "id": "addition-1",
                    }
                ],
            ),
            AIMessage(content="42"),
        ]
        chatbot = build_chatbot(model)
        result = chatbot.invoke(
            {"messages": [HumanMessage(content="Add 25 and 17")]},
            config={"configurable": {"thread_id": "test-tool"}},
        )

        tool_result = result["messages"][-2]
        self.assertIsInstance(tool_result, ToolMessage)
        self.assertEqual(tool_result.content, "42")
        self.assertEqual(tool_result.tool_call_id, "addition-1")
        self.assertEqual(result["messages"][-1].text, "42")
        self.assertEqual(model.invoke.call_count, 2)


    @unittest.skipUnless(
        find_spec("langgraph.checkpoint.sqlite"),
        "Install langgraph-checkpoint-sqlite to run SQLite persistence tests.",
    )
    def test_sqlite_survives_restart(self):
        config = {"configurable": {"thread_id": "persistent-user"}}
        model = Mock()
        model.bind_tools.return_value = model
        model.invoke.return_value = AIMessage(content="I will remember.")

        with TemporaryDirectory() as directory:
            path = Path(directory) / "chat_history.sqlite3"

            with open_database(path) as checkpointer:
                chatbot = build_chatbot(model, checkpointer)
                chatbot.invoke(
                    {"messages": [HumanMessage(content="My name is Krish.")]},
                    config=config,
                )

            # Reopen the database and recompile the graph, like restarting.
            with open_database(path) as checkpointer:
                chatbot = build_chatbot(model, checkpointer)
                messages = chatbot.get_state(config).values["messages"]
                self.assertEqual(messages[0].content, "My name is Krish.")
                self.assertEqual(messages[-1].content, "I will remember.")
                other = {"configurable": {"thread_id": "other-user"}}
                self.assertFalse(chatbot.get_state(other).values.get("messages"))


if __name__ == "__main__":
    unittest.main()
