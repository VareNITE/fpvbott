from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from keyboards import get_main_menu_keyboard, get_cancel_keyboard
from database import check_user, add_report
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Определение состояний для FSM (конечного автомата)
class ReportStates(StatesGroup):
    waiting_for_name = State()  # Ожидание ввода имени
    waiting_for_report = State()  # Ожидание ввода текста отчета

async def report_button_handler(message: types.Message, state: FSMContext):
    """Обработчик нажатия кнопки отправки отчета."""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if not await check_user(user_id):
        await message.answer(
            "Для отправки отчета необходимо авторизоваться.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    # Запрашиваем имя пользователя
    await message.answer(
        "Пожалуйста, введите ваше имя (или нажмите '❌ Отмена' для отмены):",
        reply_markup=get_cancel_keyboard()
    )
    await ReportStates.waiting_for_name.set()

async def process_name(message: types.Message, state: FSMContext):
    """Обработчик ввода имени."""
    text = message.text
    
    if text == "❌ Отмена":
        # Отменяем отправку отчета
        await message.answer(
            "Отправка отчета отменена. Вы вернулись в главное меню.",
            reply_markup=get_main_menu_keyboard()
        )
        await state.finish()
        return
    
    # Сохраняем имя в состоянии
    await state.update_data(name=text)
    
    # Запрашиваем текст отчета
    await message.answer(
        "Теперь введите текст отчета за день (или нажмите '❌ Отмена' для отмены):",
        reply_markup=get_cancel_keyboard()
    )
    await ReportStates.waiting_for_report.set()

async def process_report(message: types.Message, state: FSMContext):
    """Обработчик ввода текста отчета."""
    text = message.text
    user_id = message.from_user.id
    
    if text == "❌ Отмена":
        # Отменяем отправку отчета
        await message.answer(
            "Отправка отчета отменена. Вы вернулись в главное меню.",
            reply_markup=get_main_menu_keyboard()
        )
        await state.finish()
        return
    
    # Получаем данные из состояния
    data = await state.get_data()
    name = data.get("name")
    
    # Отправляем сообщение о том, что отчет обрабатывается
    processing_message = await message.answer("Сохранение отчета...")
    
    # Сохраняем отчет в базу данных
    success = await add_report(user_id, name, text)
    
    # Удаляем сообщение о обработке
    await processing_message.delete()
    
    if success:
        await message.answer(
            "Отчет успешно сохранен! Спасибо за ваш вклад.",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await message.answer(
            "Произошла ошибка при сохранении отчета. Пожалуйста, попробуйте позже.",
            reply_markup=get_main_menu_keyboard()
        )
    
    # Сбрасываем состояние
    await state.finish()

def register_report_handlers(dp: Dispatcher):
    """Регистрирует обработчики для отправки отчетов."""
    dp.register_message_handler(report_button_handler, lambda msg: msg.text == "📝 Отправить отчёт за день", state="*")
    dp.register_message_handler(process_name, state=ReportStates.waiting_for_name)
    dp.register_message_handler(process_report, state=ReportStates.waiting_for_report)

logger.info("Модуль отчетов загружен")
