import logging
from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from keyboards import get_main_menu_keyboard, get_back_keyboard
from utils import is_user_authorized
from create_bot import bot
from config import OPENAI_API_KEY

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Проверяем наличие API ключа OpenAI
if OPENAI_API_KEY:
    import openai
    openai.api_key = OPENAI_API_KEY
else:
    logger.warning("OPENAI_API_KEY не найден. Функция ассистента будет недоступна.")


# Определение состояний для FSM (конечного автомата)
class AssistantStates(StatesGroup):
    waiting_for_question = State()  # Ожидание вопроса для ассистента


async def assistant_cmd(message: types.Message, state: FSMContext):
    """Обработчик команды для активации ассистента"""
    user_id = message.from_user.id

    # Проверяем, авторизован ли пользователь
    if not await is_user_authorized(user_id):
        await message.answer("Для доступа к ассистенту необходимо авторизоваться.")
        return
    
    # Проверяем наличие API ключа OpenAI
    if not OPENAI_API_KEY:
        await message.answer(
            "Функция ассистента временно недоступна. Пожалуйста, обратитесь к администратору.",
            reply_markup=get_main_menu_keyboard()
        )
        return

    await message.answer(
        "Вы активировали ассистента на базе OpenAI. Задайте любой вопрос или напишите '◀️ Назад в главное меню' для возврата.",
        reply_markup=get_back_keyboard()
    )
    await AssistantStates.waiting_for_question.set()


async def process_question(message: types.Message, state: FSMContext):
    """Обработчик вопросов для ассистента"""
    text = message.text

    if text == "◀️ Назад в главное меню":
        # Возвращаемся в главное меню
        await message.answer(
            "Вы вернулись в главное меню. Выберите действие:",
            reply_markup=get_main_menu_keyboard()
        )
        await state.finish()
        return

    # Проверяем наличие API ключа OpenAI
    if not OPENAI_API_KEY:
        await message.answer(
            "Функция ассистента временно недоступна. Пожалуйста, обратитесь к администратору.",
            reply_markup=get_main_menu_keyboard()
        )
        await state.finish()
        return

    # Отправляем сообщение о том, что бот обрабатывает запрос
    processing_message = await message.answer("Обрабатываю ваш запрос...")

    try:
        # Отправляем запрос к OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system",
                 "content": "Вы универсальный ассистент, который может отвечать на любые вопросы пользователя. Давайте точные и полезные ответы."},
                {"role": "user", "content": text}
            ],
            max_tokens=1000,
            temperature=0.7
        )

        # Получаем ответ от OpenAI
        answer = response.choices[0].message.content

        # Удаляем сообщение о обработке
        await processing_message.delete()

        # Отправляем ответ пользователю
        await message.answer(answer)
    except Exception as e:
        # В случае ошибки
        await processing_message.delete()
        await message.answer(f"Произошла ошибка при обработке запроса: {str(e)}")


def register_assistant_handlers(dp: Dispatcher):
    """Регистрирует обработчики для ассистента"""
    dp.register_message_handler(assistant_cmd, lambda msg: msg.text in ["🤖 Ассистент", "Ассистент"], state="*")
    dp.register_message_handler(process_question, state=AssistantStates.waiting_for_question)


logger.info("Модуль ассистента загружен")
