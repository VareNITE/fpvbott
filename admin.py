from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from database import add_code, delete_code, get_all_codes, get_all_users, get_all_reports
from keyboards import get_admin_keyboard, get_main_menu_keyboard, get_cancel_keyboard
import os
import logging
from datetime import datetime

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ID администратора из переменных окружения
ADMIN_ID = int(os.getenv("ADMIN_ID"))

async def is_admin(user_id: int):
    """Проверяет, является ли пользователь администратором."""
    return user_id == ADMIN_ID

# Определение состояний для FSM
class FSMCreateCode(StatesGroup):
    code = State()  # Ожидание ввода нового кода

class FSMDeleteCode(StatesGroup):
    code = State()  # Ожидание ввода кода для удаления

# Обработчик кнопки админ-панели
async def admin_panel_button(message: types.Message):
    """Обработчик нажатия кнопки админ-панели."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        await message.answer(
            "Панель администратора. Выберите действие:",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик кнопки возврата в главное меню
async def back_to_main_menu(message: types.Message):
    """Обработчик нажатия кнопки возврата в главное меню."""
    await message.answer(
        "Вы вернулись в главное меню.",
        reply_markup=get_main_menu_keyboard()
    )

# Обработчик кнопки создания кода
async def create_code_button(message: types.Message, state: FSMContext):
    """Обработчик нажатия кнопки создания кода."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        await message.answer(
            "Введите новый код доступа (или нажмите '❌ Отмена' для отмены):",
            reply_markup=get_cancel_keyboard()
        )
        await FSMCreateCode.code.set()
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик ввода нового кода
async def create_code_process(message: types.Message, state: FSMContext):
    """Обработчик ввода нового кода доступа."""
    if message.text == "❌ Отмена":
        await message.answer(
            "Создание кода отменено.",
            reply_markup=get_admin_keyboard()
        )
        await state.finish()
        return
    
    code = message.text
    result = await add_code(code)
    
    if result:
        await message.answer(
            f"Код доступа '{code}' успешно создан.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            f"Ошибка при создании кода доступа '{code}'. Возможно, такой код уже существует.",
            reply_markup=get_admin_keyboard()
        )
    
    await state.finish()

# Обработчик кнопки удаления кода
async def delete_code_button(message: types.Message, state: FSMContext):
    """Обработчик нажатия кнопки удаления кода."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        await message.answer(
            "Введите код доступа для удаления (или нажмите '❌ Отмена' для отмены):",
            reply_markup=get_cancel_keyboard()
        )
        await FSMDeleteCode.code.set()
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик ввода кода для удаления
async def delete_code_process(message: types.Message, state: FSMContext):
    """Обработчик ввода кода доступа для удаления."""
    if message.text == "❌ Отмена":
        await message.answer(
            "Удаление кода отменено.",
            reply_markup=get_admin_keyboard()
        )
        await state.finish()
        return
    
    code = message.text
    result = await delete_code(code)
    
    if result:
        await message.answer(
            f"Код доступа '{code}' успешно удален.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            f"Ошибка при удалении кода доступа '{code}'. Возможно, такой код не существует.",
            reply_markup=get_admin_keyboard()
        )
    
    await state.finish()

# Обработчик кнопки списка кодов
async def list_codes_button(message: types.Message):
    """Обработчик нажатия кнопки списка кодов."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        codes = await get_all_codes()
        
        if codes:
            code_list = "\n".join([f"• {code}" for code in codes])
            await message.answer(
                f"Список кодов доступа:\n{code_list}",
                reply_markup=get_admin_keyboard()
            )
        else:
            await message.answer(
                "Список кодов доступа пуст.",
                reply_markup=get_admin_keyboard()
            )
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик кнопки списка пользователей
async def list_users_button(message: types.Message):
    """Обработчик нажатия кнопки списка пользователей."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        users = await get_all_users()
        
        if users:
            user_list = "\n".join([f"• ID: {user[0]}, @{user[1] or 'Нет'}, {user[2]} {user[3] or ''}" for user in users])
            await message.answer(
                f"Список авторизованных пользователей:\n{user_list}",
                reply_markup=get_admin_keyboard()
            )
        else:
            await message.answer(
                "Список авторизованных пользователей пуст.",
                reply_markup=get_admin_keyboard()
            )
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик кнопки списка отчетов
async def list_reports_button(message: types.Message):
    """Обработчик нажатия кнопки списка отчетов."""
    user_id = message.from_user.id
    
    if await is_admin(user_id):
        reports = await get_all_reports()
        
        if reports:
            # Форматируем дату и время для каждого отчета
            formatted_reports = []
            for report in reports:
                report_id = report[0]
                user_id = report[1]
                username = report[2] or "Нет"
                first_name = report[3]
                last_name = report[4] or ""
                name = report[5]
                report_text = report[6]
                created_at = datetime.fromisoformat(report[7].replace('Z', '+00:00'))
                
                formatted_date = created_at.strftime("%d.%m.%Y %H:%M")
                
                formatted_reports.append(
                    f"📝 Отчет #{report_id} от {formatted_date}\n"
                    f"👤 Пользователь: {first_name} {last_name} (@{username})\n"
                    f"📌 Имя: {name}\n"
                    f"📄 Текст: {report_text}\n"
                )
            
            # Объединяем отчеты с разделителем
            reports_text = "\n---\n".join(formatted_reports)
            
            # Если текст слишком длинный, разбиваем на части
            if len(reports_text) > 4000:
                parts = []
                current_part = ""
                
                for report in formatted_reports:
                    if len(current_part) + len(report) + 5 > 4000:
                        parts.append(current_part)
                        current_part = report
                    else:
                        if current_part:
                            current_part += "\n---\n"
                        current_part += report
                
                if current_part:
                    parts.append(current_part)
                
                # Отправляем каждую часть отдельным сообщением
                for i, part in enumerate(parts):
                    await message.answer(
                        f"Список отчетов (часть {i+1}/{len(parts)}):\n\n{part}",
                        reply_markup=get_admin_keyboard()
                    )
            else:
                await message.answer(
                    f"Список отчетов:\n\n{reports_text}",
                    reply_markup=get_admin_keyboard()
                )
        else:
            await message.answer(
                "Список отчетов пуст.",
                reply_markup=get_admin_keyboard()
            )
    else:
        await message.answer(
            "У вас нет прав администратора.",
            reply_markup=get_main_menu_keyboard()
        )

def register_admin_handlers(dp: Dispatcher):
    """Регистрирует обработчики для админ-панели."""
    # Обработчики кнопок админ-панели
    dp.register_message_handler(admin_panel_button, lambda msg: msg.text == "⚙️ Админ панель", state="*")
    dp.register_message_handler(back_to_main_menu, lambda msg: msg.text == "🔙 Вернуться в главное меню", state="*")
    
    # Обработчики кнопок управления кодами
    dp.register_message_handler(create_code_button, lambda msg: msg.text == "➕ Создать код доступа", state="*")
    dp.register_message_handler(create_code_process, state=FSMCreateCode.code)
    dp.register_message_handler(delete_code_button, lambda msg: msg.text == "➖ Удалить код доступа", state="*")
    dp.register_message_handler(delete_code_process, state=FSMDeleteCode.code)
    dp.register_message_handler(list_codes_button, lambda msg: msg.text == "📋 Список кодов доступа", state="*")
    dp.register_message_handler(list_users_button, lambda msg: msg.text == "👥 Список пользователей", state="*")
    dp.register_message_handler(list_reports_button, lambda msg: msg.text == "📊 Список отчетов", state="*")
