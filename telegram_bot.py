import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.ext import MessageHandler, filters
from chatbot import build_chatbot
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from database import open_database

load_dotenv()

model = ChatGoogleGenerativeAI(model = 'gemini-3.5-flash-lite')

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
USER_ID = int(os.environ["TELEGRAM_USER_ID"])



async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != USER_ID or update.effective_chat.type != "private":
        await update.message.reply_text("Access denied.")
        return

    await update.message.reply_text("Hello Krish! Your AI assistant is online.")

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_user.id != USER_ID:
        return

    if update.effective_chat.type != "private":
        return

    user_message = update.message.text

    config = {
        "configurable": {
            "thread_id": f"telegram:{update.effective_user.id}"
        },
        "recursion_limit": 12
    }

    response = chatbot.invoke(
        {"messages": [HumanMessage(content=user_message)]},
        config=config
    )

    await update.message.reply_text(
        response["messages"][-1].text
    )

app = Application.builder().token(TOKEN).build()

# Handle /start command
app.add_handler(CommandHandler("start", start))

# Handle normal text messages
app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        handle_message
    )
)

with open_database() as checkpointer:
    chatbot = build_chatbot(model, checkpointer)

    print("Telegram bot is running...")
    app.run_polling()