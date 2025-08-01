from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from keyboards import get_main_menu_keyboard, get_cancel_keyboard
from utils import is_user_authorized
from database import check_user
from create_bot import bot
from config import ADMIN_ID
import logging
import sqlite3
from datetime import datetime
from config import DB_PATH

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Определение состояний для FSM
class OrderStates(StatesGroup):
    waiting_for_description = State()  # Ожидание описания заявки

# Инициализация таблицы заявок
def init_orders_table():
    """Инициализирует таблицу заявок в базе данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Создаем таблицу для заявок
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Таблица заявок инициализирована успешно")
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации таблицы заявок: {e}")
        return False

# Обработчик команды для создания заявки
async def create_order_command(message: types.Message):
    """Обработчик команды для создания заявки"""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if not await is_user_authorized(user_id):
        await message.answer("Для создания заявки необходимо авторизоваться.")
        return
    
    await message.answer(
        "Пожалуйста, опишите вашу заявку. Укажите, что вам требуется (детали, инструменты, консультация и т.д.).\n\n"
        "Для отмены нажмите '❌ Отмена'.",
        reply_markup=get_cancel_keyboard()
    )
    await OrderStates.waiting_for_description.set()

# Обработчик описания заявки
async def process_order_description(message: types.Message, state: FSMContext):
    """Обработчик ввода описания заявки"""
    text = message.text
    user_id = message.from_user.id
    
    if text == "❌ Отмена":
        # Отменяем создание заявки
        await message.answer(
            "Создание заявки отменено. Вы вернулись в главное меню.",
            reply_markup=get_main_menu_keyboard()
        )
        await state.finish()
        return
    
    # Сохраняем заявку в базу данных
    success = await add_order(user_id, text)
    
    if success:
        order_id = await get_last_order_id(user_id)
        
        await message.answer(
            f"✅ Ваша заявка #{order_id} успешно создана и будет обработана в ближайшее время.\n\n"
            f"Текст заявки:\n{text}",
            reply_markup=get_main_menu_keyboard()
        )
        
        # Уведомляем администратора о новой заявке
        if ADMIN_ID:
            username = message.from_user.username or "Неизвестно"
            first_name = message.from_user.first_name or ""
            last_name = message.from_user.last_name or ""
            full_name = f"{first_name} {last_name}".strip() or "Неизвестно"
            
            admin_notification = (
                f"📝 Новая заявка #{order_id}\n\n"
                f"От: {full_name} (@{username})\n"
                f"ID пользователя: {user_id}\n\n"
                f"Текст заявки:\n{text}"
            )
            
            try:
                await bot.send_message(ADMIN_ID, admin_notification)
            except Exception as e:
                logger.error(f"Ошибка при отправке уведомления администратору: {e}")
    else:
        await message.answer(
            "❌ Произошла ошибка при создании заявки. Пожалуйста, попробуйте позже.",
            reply_markup=get_main_menu_keyboard()
        )
    
    await state.finish()

# Обработчик команды для просмотра своих заявок
async def list_my_orders_command(message: types.Message):
    """Обработчик команды для просмотра своих заявок"""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if not await is_user_authorized(user_id):
        await message.answer("Для просмотра заявок необходимо авторизоваться.")
        return
    
    # Получаем список заявок пользователя
    orders = await get_user_orders(user_id)
    
    if orders:
        # Формируем сообщение со списком заявок
        orders_text = "📋 Ваши заявки:\n\n"
        
        for order in orders:
            order_id = order[0]
            description = order[1]
            status = order[2]
            created_at = datetime.fromisoformat(order[3].replace('Z', '+00:00')).strftime("%d.%m.%Y %H:%M")
            
            # Определяем статус заявки
            status_emoji = "🆕" if status == "new" else "✅" if status == "completed" else "⏳"
            status_text = "Новая" if status == "new" else "Выполнена" if status == "completed" else "В обработке"
            
            # Сокращаем описание, если оно слишком длинное
            short_description = description[:50] + "..." if len(description) > 50 else description
            
            orders_text += f"{status_emoji} Заявка #{order_id} ({created_at})\n"
            orders_text += f"Статус: {status_text}\n"
            orders_text += f"Описание: {short_description}\n\n"
        
        await message.answer(orders_text, reply_markup=get_main_menu_keyboard())
    else:
        await message.answer(
            "У вас пока нет созданных заявок. Вы можете создать новую заявку с помощью команды '📝 Оставить заявку'.",
            reply_markup=get_main_menu_keyboard()
        )

# Обработчик команды для просмотра всех заявок (только для администратора)
async def list_all_orders_command(message: types.Message):
    """Обработчик команды для просмотра всех заявок"""
    user_id = message.from_user.id
    
    # Проверяем, является ли пользователь администратором
    if user_id != ADMIN_ID:
        await message.answer("У вас нет прав для выполнения этой команды.")
        return
    
    # Получаем список всех заявок
    orders = await get_all_orders()
    
    if orders:
        # Формируем сообщение со списком заявок
        orders_text = "📋 Все заявки:\n\n"
        
        for order in orders:
            order_id = order[0]
            user_id = order[1]
            username = order[2] or "Неизвестно"
            first_name = order[3] or ""
            last_name = order[4] or ""
            full_name = f"{first_name} {last_name}".strip() or "Неизвестно"
            description = order[5]
            status = order[6]
            created_at = datetime.fromisoformat(order[7].replace('Z', '+00:00')).strftime("%d.%m.%Y %H:%M")
            
            # Определяем статус заявки
            status_emoji = "🆕" if status == "new" else "✅" if status == "completed" else "⏳"
            status_text = "Новая" if status == "new" else "Выполнена" if status == "completed" else "В обработке"
            
            # Сокращаем описание, если оно слишком длинное
            short_description = description[:50] + "..." if len(description) > 50 else description
            
            orders_text += f"{status_emoji} Заявка #{order_id} ({created_at})\n"
            orders_text += f"От: {full_name} (@{username})\n"
            orders_text += f"Статус: {status_text}\n"
            orders_text += f"Описание: {short_description}\n\n"
        
        # Если текст слишком длинный, разбиваем на части
        if len(orders_text) > 4000:
            parts = []
            current_part = ""
            
            for line in orders_text.split("\n\n"):
                if len(current_part) + len(line) + 2 > 4000:
                    parts.append(current_part)
                    current_part = line + "\n\n"
                else:
                    current_part += line + "\n\n"
            
            if current_part:
                parts.append(current_part)
            
            # Отправляем каждую часть отдельным сообщением
            for i, part in enumerate(parts):
                await message.answer(
                    f"Часть {i+1}/{len(parts)}:\n\n{part}",
                    reply_markup=get_main_menu_keyboard()
                )
        else:
            await message.answer(orders_text, reply_markup=get_main_menu_keyboard())
    else:
        await message.answer(
            "В системе пока нет заявок.",
            reply_markup=get_main_menu_keyboard()
        )

# Функция для добавления заявки в базу данных
async def add_order(user_id, description):
    """Добавляет новую заявку в базу данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO orders (user_id, description) VALUES (?, ?)",
            (user_id, description)
        )
        
        conn.commit()
        conn.close()
        
        logger.info(f"Заявка от пользователя {user_id} успешно добавлена")
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении заявки: {e}")
        return False

# Функция для получения ID последней заявки пользователя
async def get_last_order_id(user_id):
    """Возвращает ID последней заявки пользователя."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        )
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else None
    except Exception as e:
        logger.error(f"Ошибка при получении ID последней заявки: {e}")
        return None

# Функция для получения заявок пользователя
async def get_user_orders(user_id):
    """Возвращает список заявок пользователя."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, description, status, created_at
            FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,))
        
        orders = cursor.fetchall()
        conn.close()
        
        return orders
    except Exception as e:
        logger.error(f"Ошибка при получении списка заявок пользователя: {e}")
        return []

# Функция для получения всех заявок
async def get_all_orders():
    """Возвращает список всех заявок."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT o.id, o.user_id, u.username, u.first_name, u.last_name, o.description, o.status, o.created_at
            FROM orders o
            JOIN users u ON o.user_id = u.user_id
            ORDER BY o.created_at DESC
        """)
        
        orders = cursor.fetchall()
        conn.close()
        
        return orders
    except Exception as e:
        logger.error(f"Ошибка при получении списка всех заявок: {e}")
        return []

# Функция для изменения статуса заявки
async def update_order_status(order_id, status):
    """Изменяет статус заявки."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (status, order_id)
        )
        
        conn.commit()
        conn.close()
        
        logger.info(f"Статус заявки #{order_id} изменен на '{status}'")
        return True
    except Exception as e:
        logger.error(f"Ошибка при изменении статуса заявки: {e}")
        return False

def register_orders_handlers(dp: Dispatcher):
    """Регистрирует обработчики для заявок"""
    dp.register_message_handler(create_order_command, lambda msg: msg.text == "📝 Оставить заявку", state="*")
    dp.register_message_handler(process_order_description, state=OrderStates.waiting_for_description)
    dp.register_message_handler(list_my_orders_command, lambda msg: msg.text == "📋 Мои заявки", state="*")
    dp.register_message_handler(list_all_orders_command, lambda msg: msg.text == "📊 Все заявки", state="*")

# Инициализация таблицы заявок при импорте модуля
init_orders_table()
logger.info("Модуль заявок загружен")
