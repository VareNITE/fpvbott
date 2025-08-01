import logging
import os
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from dotenv import load_dotenv
from airtable import Airtable

# Load environment variables
load_dotenv()

# Airtable configuration
AIRTABLE_BASE_KEY = os.getenv("AIRTABLE_BASE_KEY")
AIRTABLE_TABLE_NAME = os.getenv("AIRTABLE_TABLE_NAME")
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")

# Telegram Bot configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Logging configuration
logging.basicConfig(level=logging.INFO)

# Initialize Airtable
airtable = Airtable(AIRTABLE_BASE_KEY, AIRTABLE_TABLE_NAME, api_key=AIRTABLE_API_KEY)

# Initialize Telegram Bot
bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher(bot)


def send_to_airtable(data):
    """Sends data to Airtable."""
    try:
        airtable.insert(data)
        return True
    except Exception as e:
        logging.error(f"Error sending data to Airtable: {e}")
        return False


@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    """Sends a welcome message to the user."""
    await message.reply("Привет! Я бот для отправки отчетов. Используйте /report для отправки отчета.")


@dp.message_handler(commands=['report'])
async def send_daily_report(message: types.Message):
    """Handles the /report command and sends a daily report."""
    try:
        # Get user data
        user_id = message.from_user.id
        username = message.from_user.username or "Unknown"
        full_name = f"{message.from_user.first_name} {message.from_user.last_name or ''}"
        
        # Create report data
        report_data = {
            "user_id": str(user_id),
            "username": username,
            "full_name": full_name.strip(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "report_type": "daily"
        }
        
        # Send to Airtable
        result = send_to_airtable(report_data)
        
        if result:
            await message.answer("Отчет успешно отправлен! Спасибо!")
        else:
            await message.answer("Произошла ошибка при отправке отчета. Пожалуйста, попробуйте позже.")
    except Exception as e:
        logging.error(f"Error sending report: {e}")
        await message.answer("Произошла ошибка при отправке отчета. Пожалуйста, попробуйте позже.")


async def main():
    """Starts the bot."""
    await dp.start_polling(bot)


if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
