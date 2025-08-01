import logging
import asyncio
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.utils import executor
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot.log')
    ]
)
logger = logging.getLogger(__name__)

# Импортируем модули бота
from config import TELEGRAM_BOT_TOKEN
from database import db_start
from create_bot import bot, dp
from auth import register_auth_handlers, is_user_authorized
from admin import register_admin_handlers
from instructions import register_instructions_handlers
from report import register_report_handlers
from assistant import register_assistant_handlers
from faq import register_faq_handlers
from orders import register_orders_handlers
from quiz import register_quiz_handlers
from keyboards import get_start_keyboard, get_main_menu_keyboard
# Добавить в импорты
from newsletter import register_newsletter_handlers
from scheduler import start_newsletter_scheduler, stop_newsletter_scheduler

# Проверяем наличие токена
if not TELEGRAM_BOT_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN не найден в переменных окружения!")
    exit(1)

# Обработчик команды /start
@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    """Обработчик команды /start."""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    
    logger.info(f"Пользователь {user_id} (@{username}) запустил бота")
    
    # Приветственное сообщение
    welcome_text = (
        f"👋 Привет, {first_name}! Добро пожаловать в FPV Drone Workshop Bot.\n\n"
        f"Этот бот поможет вам с:\n"
        f"• 📚 Инструкциями по сборке и настройке FPV дронов\n"
        f"• ❓ Ответами на часто задаваемые вопросы (FAQ)\n"
        f"• 📝 Созданием заявок на детали, инструменты или консультации\n"
        f"• 🎮 Проверкой знаний через интерактивные квизы\n"
        f"• 🤖 Получением помощи от ассистента на базе ИИ\n\n"
        f"Для начала работы с ботом необходимо авторизоваться."
    )
    
    # Проверяем, авторизован ли пользователь
    if await is_user_authorized(user_id):
        await message.answer(
            welcome_text + "\n\nВы уже авторизованы. Выберите действие:",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        # Если пользователь не авторизован, предлагаем авторизоваться
        await message.answer(
            welcome_text + "\n\nПожалуйста, введите код доступа:",
            reply_markup=types.ReplyKeyboardRemove()
        )
        # Устанавливаем состояние ожидания кода доступа
        await dp.current_state(user=user_id).set_state("waiting_for_code")

# Обработчик команды /help
@dp.message_handler(commands=['help'])
async def cmd_help(message: types.Message):
    """Обработчик команды /help."""
    help_text = (
        "🔍 *Справка по использованию бота*\n\n"
        "*Основные команды:*\n"
        "/start - Запустить бота и увидеть приветственное сообщение\n"
        "/help - Показать эту справку\n"
        "/quiz - Запустить квиз по FPV дронам\n"
        "/leaderboard - Показать рейтинг пользователей\n\n"
        
        "*Доступные разделы:*\n"
        "📚 *Инструкции* - Подробные руководства по сборке и настройке FPV дронов\n"
        "❓ *FAQ* - Ответы на часто задаваемые вопросы\n"
        "📝 *Оставить заявку* - Создать заявку на детали, инструменты или консультацию\n"
        "📋 *Мои заявки* - Просмотреть статус ваших заявок\n"
        "🎮 *Квиз* - Проверить свои знания в области FPV дронов\n"
        "🏆 *Рейтинг* - Посмотреть рейтинг пользователей по результатам квизов\n"
        "🤖 *Ассистент* - Задать вопрос ИИ-ассистенту\n\n"
        
        "*Для администраторов:*\n"
        "⚙️ *Админ панель* - Управление пользователями, кодами доступа и заявками\n\n"
        
        "Для навигации используйте кнопки меню или соответствующие команды."
    )
    
    await message.answer(help_text, parse_mode="Markdown")

# Обработчик текстовых сообщений в состоянии ожидания кода
@dp.message_handler(state="waiting_for_code")
async def process_auth_code(message: types.Message, state: FSMContext):
    """Обработчик ввода кода доступа."""
    from database import check_code, add_user
    
    code = message.text
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    
    # Проверяем код доступа
    if await check_code(code):
        # Добавляем пользователя в базу данных
        await add_user(user_id, username, first_name, last_name)
        
        await message.answer(
            "✅ Код доступа принят! Теперь вы можете использовать бота.",
            reply_markup=get_main_menu_keyboard()
        )
        
        logger.info(f"Пользователь {user_id} успешно авторизован")
    else:
        await message.answer(
            "❌ Неверный код доступа. Пожалуйста, попробуйте еще раз или обратитесь к администратору."
        )
        logger.warning(f"Неудачная попытка авторизации пользователя {user_id} с кодом {code}")
    
    # Сбрасываем состояние
    await state.finish()

# Обработчик неизвестных команд
@dp.message_handler(lambda message: message.text.startswith('/'))
async def cmd_unknown(message: types.Message):
    """Обработчик неизвестных команд."""
    await message.answer("Неизвестная команда. Используйте /help для получения списка доступных команд.")

async def on_startup(dp):
    """Действия при запуске бота."""
    # Инициализируем базу данных
    if db_start():
        logger.info("База данных инициализирована успешно")
    else:
        logger.error("Ошибка инициализации базы данных")
    
    # Запускаем планировщик рассылки
    await start_newsletter_scheduler()
    
    # Устанавливаем команды бота
    await bot.set_my_commands([
        types.BotCommand("start", "Запустить бота"),
        types.BotCommand("help", "Получить справку"),
        types.BotCommand("quiz", "Запустить квиз"),
        types.BotCommand("leaderboard", "Показать рейтинг")
    ])
    
    logger.info("Бот запущен")

async def on_shutdown(dp):
    """Действия при остановке бота."""
    # Останавливаем планировщик рассылки
    await stop_newsletter_scheduler()
    logger.info("Бот остановлен")

def main():
    """Основная функция запуска бота."""
    # Регистрируем обработчики
    register_auth_handlers(dp)
    register_admin_handlers(dp)
    register_instructions_handlers(dp)
    register_report_handlers(dp)
    register_assistant_handlers(dp)
    register_faq_handlers(dp)
    register_orders_handlers(dp)
    register_quiz_handlers(dp)
    register_newsletter_handlers(dp)  # Добавить эту строку
    
    # Запускаем бота
    executor.start_polling(dp, on_startup=on_startup, on_shutdown=on_shutdown, skip_updates=True)

if __name__ == "__main__":
    main()
