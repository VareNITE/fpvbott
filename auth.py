from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from database import check_code, add_user, check_user
from keyboards import get_main_menu_keyboard, get_start_keyboard
from create_bot import dp, bot
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Определение состояний для FSM (конечного автомата)
class AuthStates(StatesGroup):
    waiting_for_code = State()  # Ожидание ввода кода доступа

async def is_user_authorized(user_id):
    """Проверяет, авторизован ли пользователь."""
    return await check_user(user_id)

async def auth_button_handler(message: types.Message):
    """Обработчик нажатия кнопки авторизации."""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if await is_user_authorized(user_id):
        await message.answer(
            f"Вы уже авторизованы. Используйте меню для навигации.",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await message.answer(
            "Для использования бота необходимо ввести код доступа."
        )
        await AuthStates.waiting_for_code.set()

async def process_code(message: types.Message, state: FSMContext):
    """Обработчик ввода кода доступа."""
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
            "Код доступа принят! Теперь вы можете использовать бота.",
            reply_markup=get_main_menu_keyboard()
        )
        
        logger.info(f"Пользователь {user_id} успешно авторизован")
    else:
        await message.answer(
            "Неверный код доступа. Пожалуйста, попробуйте еще раз или обратитесь к администратору."
        )
        logger.warning(f"Неудачная попытка авторизации пользователя {user_id} с кодом {code}")
    
    # Сбрасываем состояние
    await state.finish()

# Обработчик callback-запросов для авторизации
async def auth_callback(callback_query: types.CallbackQuery):
    """Обработчик нажатия на инлайн-кнопку авторизации."""
    await callback_query.answer()
    
    user_id = callback_query.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if await is_user_authorized(user_id):
        await callback_query.message.answer(
            f"Вы уже авторизованы. Используйте меню для навигации.",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await callback_query.message.answer(
            "Для использования бота необходимо ввести код доступа."
        )
        await AuthStates.waiting_for_code.set()

def register_auth_handlers(dp: Dispatcher):
    """Регистрирует обработчики для авторизации."""
    dp.register_message_handler(auth_button_handler, lambda msg: msg.text == "🔑 Авторизация", state="*")
    dp.register_message_handler(process_code, state=AuthStates.waiting_for_code)
    dp.register_callback_query_handler(auth_callback, lambda c: c.data == "auth", state="*")
