import asyncio
import os

from dotenv import load_dotenv
from telegram import Bot

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def main():
    async with Bot(token=TOKEN) as bot:
        updates = await bot.get_updates()

        for update in updates:
            message = update.message

            if message and message.chat.type == "private":
                print("User ID:", message.from_user.id)


asyncio.run(main())