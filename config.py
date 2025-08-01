import os
from dotenv import load_dotenv
import logging

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN не найден в переменных окружения!")

# OpenAI API Key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    logger.warning("OPENAI_API_KEY не найден в переменных окружения! Функция ассистента будет недоступна.")

# Admin ID
ADMIN_ID = os.getenv("ADMIN_ID")
if not ADMIN_ID:
    logger.error("ADMIN_ID не найден в переменных окружения!")
else:
    try:
        ADMIN_ID = int(ADMIN_ID)
    except ValueError:
        logger.error("ADMIN_ID должен быть целым числом!")
        ADMIN_ID = None

# Путь к файлу базы данных SQLite
DB_PATH = os.getenv("DB_PATH", "fpv_drone_bot.db")
