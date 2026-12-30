# Personal Telegram AI Assistant

A local terminal chatbot extending the original LangGraph chatbot with one
safe tool and persistent SQLite conversation memory. Telegram and filesystem access are not implemented yet.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Set GOOGLE_API_KEY in .env. The default Gemini model matches the original
notebook; change GEMINI_MODEL if your account does not support it.
Do not share the key or commit .env.

Run the offline tests first:

```bash
python -m unittest -v
```

Then start the chatbot:

```bash
python main.py
```

Try "Hello", "What is 25 + 17?", and "My name is Krish" followed by
"What is my name?".

## Files

- main.py: terminal entry point and configuration.
- chatbot.py: ChatState, graph, tool routing, memory.
- database.py: opens a local SQLite checkpointer.
- data/chat_history.sqlite3: created automatically on the first saved conversation.
- tools.py: available local tools.
- test_chatbot.py: direct tool and mock-model graph tests.
- requirements.txt: Python dependencies.
- .env.example: template for local configuration.
- .gitignore: excludes secrets, virtual environments and local memory.

## Privacy and security

Gemini receives conversation history, tool definitions, and tool outputs used
in subsequent model calls. No private files or shell commands are exposed.
Chat checkpoints are stored locally in data/chat_history.sqlite3. The folder
is created with private permissions and excluded from Git. A stable thread ID
restores saved messages after restart. Messages included in Gemini requests
still leave the laptop. Do not commit or share the database.
The prototype limits graph steps but does not implement production security.

## Progress

- [x] Basic chatbot graph and chat state
- [x] First safe tool and conditional tool loop
- [ ] Live Gemini test with your API key
- [ ] Read-only filesystem tools with an approved workspace
- [ ] Telegram integration with user ID allowlisting
- [x] SQLite persistence implementation (run the integration test to verify locally)
- [ ] Security tests and Fedora user service

## Verify persistent memory

Install the updated requirements, then run `python -m unittest -v`.
Start the assistant, tell it your name, exit, then run it again and ask for
your name. The default thread ID stays the same across restarts.

The offline persistence test uses a temporary SQLite database and mock LLM;
it does not need your API key. The database is not encrypted.
