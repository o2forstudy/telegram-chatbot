# Personal Telegram AI Assistant

A local terminal chatbot extending the original LangGraph chatbot with one
safe tool, Telegram integration and SQLite conversation memory. Filesystem access is not implemented yet.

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
- telegram_bot.py: Telegram bot, automatically choosing polling or webhooks.
- test_telegram_bot.py: offline authorization and deployment mode tests.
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
- [x] Live Gemini test with your API key
- [ ] Read-only filesystem tools with an approved workspace
- [x] Telegram integration with user ID allowlisting
- [x] Render webhook mode implementation (live deployment pending)
- [x] SQLite persistence implementation (run the integration test to verify locally)
- [ ] Security tests and Fedora user service

## Verify persistent memory

Install the updated requirements, then run `python -m unittest -v`.
Start the assistant, tell it your name, exit, then run it again and ask for
your name. The default thread ID stays the same across restarts.

The offline persistence test uses a temporary SQLite database and mock LLM;
it does not need your API key. The database is not encrypted.


## Telegram on your laptop

Set TELEGRAM_BOT_TOKEN and TELEGRAM_USER_ID in .env, then run:

```bash
python telegram_bot.py
```

This defaults to long polling. Do not run the same bot token locally while
the cloud deployment is active.

## Deploy on Render

Create a Python Web Service from the GitHub repository. Leave Root Directory
blank if the project is at the repository root.

- Build command: `pip install -r requirements.txt`
- Start command: `python telegram_bot.py`

Add these environment variables through Render's dashboard, not Git:

- GOOGLE_API_KEY
- GEMINI_MODEL (gemini-3.5-flash-lite, or another supported model)
- TELEGRAM_BOT_TOKEN
- TELEGRAM_USER_ID (your verified numeric Telegram user ID)
- TELEGRAM_WEBHOOK_SECRET (a random secret distinct from your bot token)

Generate your webhook secret locally with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.

Render automatically supplies RENDER_EXTERNAL_URL and PORT. The bot registers
an HTTPS webhook at /telegram and verifies Telegram's secret header, while
also allowing only the configured user's private chat. Leave custom HTTP
health-check paths unset (the service can use the default port check).

Free tiers may sleep during inactivity and have ephemeral filesystems.
SQLite works while its file remains available, but cloud chat history may
be lost on redeploys, restarts or spin-downs. The deployment is a prototype,
not a reliable always-on or persistent database service. It does not access
the files on your laptop.


## Periodic reachability check

On Render, health_check.py sends an HTTP GET to the service's public URL
every 14 minutes while the bot is running. It is disabled in local polling
mode (when RENDER_EXTERNAL_URL is not set). The root path has no registered
handler, so a 404 response is expected and only verifies HTTP reachability,
not Gemini, Telegram, or database health.

The task is canceled when the bot shuts down. It cannot wake an already
sleeping or crashed service, and it does not guarantee uninterrupted uptime
or preserve SQLite files on an ephemeral disk.
