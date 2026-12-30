import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from chatbot import build_chatbot
from database import open_database
from health_check import post_init, post_shutdown


def is_authorized(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    chat = update.effective_chat
    return bool(
        user
        and chat
        and chat.type == "private"
        and user.id == context.bot_data["authorized_user_id"]
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update, context):
        return

    await update.effective_message.reply_text(
        "Hello Krish! Your AI assistant is online."
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update, context):
        return

    message = update.effective_message
    config = {
        "configurable": {
            "thread_id": f"telegram:{update.effective_user.id}"
        },
        "recursion_limit": 12,
    }

    try:
        # Run synchronous LangGraph work without blocking the Telegram event loop.
        response = await asyncio.to_thread(
            context.bot_data["chatbot"].invoke,
            {"messages": [HumanMessage(content=message.text)]},
            config=config,
        )
        text = response["messages"][-1].text or "No text response received."
    except Exception as exc:
        print(f"Chat request failed: {type(exc).__name__}", flush=True)
        await message.reply_text("The assistant could not complete that request.")
        return

    # Keep each Telegram message comfortably below the platform's length limit.
    for offset in range(0, len(text), 1800):
        await message.reply_text(text[offset:offset + 1800])


async def handle_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    # Do not log incoming messages, credentials, or request URLs.
    print(f"Telegram error: {type(context.error).__name__}", flush=True)


def run_bot(app: Application):
    external_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")

    if external_url:
        secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
        if not secret:
            raise RuntimeError("Set TELEGRAM_WEBHOOK_SECRET for webhook mode.")
        if not external_url.startswith("https://"):
            raise RuntimeError("The webhook requires an HTTPS public URL.")

        port = int(os.getenv("PORT", "10000"))
        print(f"Telegram bot is running in webhook mode on port {port}.", flush=True)

        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path="telegram",
            webhook_url=f"{external_url}/telegram",
            secret_token=secret,
            allowed_updates=[Update.MESSAGE],
            max_connections=1,
        )
    else:
        if os.getenv("RENDER") == "true":
            raise RuntimeError("RENDER_EXTERNAL_URL is required on Render.")
        print("Telegram bot is running in polling mode.", flush=True)
        app.run_polling(allowed_updates=[Update.MESSAGE])


def main():
    load_dotenv(Path(__file__).with_name(".env"))

    token = os.environ["TELEGRAM_BOT_TOKEN"]
    user_id = int(os.environ["TELEGRAM_USER_ID"])
    if not token.strip() or user_id <= 0:
        raise ValueError("Provide a bot token and a valid Telegram user ID.")

    if not os.getenv("GOOGLE_API_KEY", "").strip():
        raise RuntimeError("Set GOOGLE_API_KEY.")

    model = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )

    app = (
        Application.builder()
        .token(token)
        .concurrent_updates(False)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.bot_data["authorized_user_id"] = user_id
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
            handle_message,
        )
    )
    app.add_error_handler(handle_error)

    with open_database() as checkpointer:
        app.bot_data["chatbot"] = build_chatbot(model, checkpointer)
        run_bot(app)


if __name__ == "__main__":
    main()
