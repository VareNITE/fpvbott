from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from keyboards import get_main_menu_keyboard, get_admin_keyboard, get_cancel_keyboard
from utils import is_user_authorized
from database import get_all_users
from create_bot import bot
from config import OPENAI_API_KEY, ADMIN_ID
import logging
import sqlite3
from datetime import datetime, timedelta
import pytz
from config import DB_PATH
import asyncio
import random

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Московская временная зона
MSK_TZ = pytz.timezone('Europe/Moscow')

# Проверяем наличие API ключа OpenAI
if OPENAI_API_KEY:
    import openai
    openai.api_key = OPENAI_API_KEY

# Определение состояний для FSM
class NewsletterStates(StatesGroup):
    waiting_for_title = State()  # Ожидание заголовка материала
    waiting_for_content = State()  # Ожидание содержимого материала
    waiting_for_schedule = State()  # Ожидание времени отправки

# Инициализация таблиц для рассылки
def init_newsletter_tables():
    """Инициализирует таблицы для рассылки в базе данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Создаем таблицу для информационных материалов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS newsletter_materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            material_type TEXT DEFAULT 'manual',
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            scheduled_at TIMESTAMP,
            sent_at TIMESTAMP,
            is_sent BOOLEAN DEFAULT FALSE,
            FOREIGN KEY (created_by) REFERENCES users (user_id)
        )
        ''')
        
        # Создаем таблицу для настроек рассылки
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS newsletter_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_name TEXT UNIQUE NOT NULL,
            setting_value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Добавляем настройки по умолчанию
        cursor.execute('''
        INSERT OR IGNORE INTO newsletter_settings (setting_name, setting_value) 
        VALUES 
        ('auto_generation_enabled', 'true'),
        ('daily_materials_count', '2'),
        ('work_start_hour', '10'),
        ('work_end_hour', '21'),
        ('timezone', 'Europe/Moscow'),
        ('last_auto_generation', '2025-01-01 00:00:00')
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Таблицы для рассылки инициализированы успешно")
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации таблиц для рассылки: {e}")
        return False

# Функция для получения московского времени
def get_moscow_time():
    """Возвращает текущее время в московской временной зоне"""
    return datetime.now(MSK_TZ)

# Функция для проверки рабочих часов
def is_working_hours(check_time=None):
    """Проверяет, находится ли время в рабочих часах (10:00-21:00 МСК)"""
    if check_time is None:
        check_time = get_moscow_time()
    
    # Если время передано без временной зоны, считаем его московским
    if check_time.tzinfo is None:
        check_time = MSK_TZ.localize(check_time)
    else:
        # Конвертируем в московское время
        check_time = check_time.astimezone(MSK_TZ)
    
    current_hour = check_time.hour
    return 10 <= current_hour < 21  # 10:00-21:00 МСК

# Функция для получения следующего рабочего времени
def get_next_working_time(from_time=None):
    """Возвращает следующее рабочее время для отправки"""
    if from_time is None:
        from_time = get_moscow_time()
    
    # Если время передано без временной зоны, считаем его московским
    if from_time.tzinfo is None:
        from_time = MSK_TZ.localize(from_time)
    else:
        from_time = from_time.astimezone(MSK_TZ)
    
    # Если сейчас рабочее время, возвращаем текущее время
    if is_working_hours(from_time):
        return from_time
    
    # Если время до начала рабочего дня
    if from_time.hour < 10:
        return from_time.replace(hour=10, minute=0, second=0, microsecond=0)
    
    # Если время после окончания рабочего дня, переносим на следующий день
    next_day = from_time + timedelta(days=1)
    return next_day.replace(hour=10, minute=0, second=0, microsecond=0)

# Темы для автоматической генерации контента
FPV_TOPICS = [
    "Основы пайки для FPV дронов",
    "Выбор правильных пропеллеров",
    "Настройка камеры для FPV полетов",
    "Безопасность полетов на FPV дронах",
    "Уход за LiPo аккумуляторами",
    "Настройка OSD (экранного меню)",
    "Выбор антенн для видеопередатчика",
    "Основы аэродинамики для дронов",
    "Настройка фильтров в Betaflight",
    "Техники пилотирования для начинающих",
    "Ремонт и обслуживание моторов",
    "Выбор рамы для разных стилей полета",
    "Настройка режимов полета",
    "Анализ полетных логов",
    "Подготовка к соревнованиям по дрон-рейсингу"
]

# Функция для генерации контента с помощью OpenAI
async def generate_material_with_ai(topic=None):
    """Генерирует информационный материал с помощью OpenAI"""
    if not OPENAI_API_KEY:
        logger.warning("OpenAI API ключ не найден, автоматическая генерация недоступна")
        return None
    
    try:
        # Выбираем случайную тему, если не указана
        if not topic:
            topic = random.choice(FPV_TOPICS)
        
        # Создаем промпт для генерации
        prompt = f"""
        Создай информационный материал для FPV дрон сообщества на тему: "{topic}"
        
        Требования:
        - Материал должен быть полезным и практичным
        - Длина: 300-500 слов
        - Включи практические советы
        - Используй простой и понятный язык
        - Добавь эмодзи для лучшего восприятия
        - Структурируй текст с заголовками
        
        Формат ответа:
        Заголовок: [заголовок материала]
        Содержание: [основной текст материала]
        """
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты эксперт по FPV дронам, который создает образовательные материалы для сообщества пилотов."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.7
        )
        
        content = response.choices[0].message.content
        
        # Парсим ответ
        lines = content.split('\n')
        title = ""
        material_content = ""
        
        for line in lines:
            if line.startswith("Заголовок:"):
                title = line.replace("Заголовок:", "").strip()
            elif line.startswith("Содержание:"):
                material_content = line.replace("Содержание:", "").strip()
            elif material_content and line.strip():
                material_content += "\n" + line
        
        if not title:
            title = f"📚 {topic}"
        
        if not material_content:
            material_content = content
        
        return {
            "title": title,
            "content": material_content,
            "topic": topic
        }
        
    except Exception as e:
        logger.error(f"Ошибка при генерации материала с помощью OpenAI: {e}")
        return None

# Функция для сохранения материала в базу данных
async def save_material(title, content, material_type="manual", created_by=None, scheduled_at=None):
    """Сохраняет материал в базу данных"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO newsletter_materials (title, content, material_type, created_by, scheduled_at)
        VALUES (?, ?, ?, ?, ?)
        ''', (title, content, material_type, created_by, scheduled_at))
        
        material_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Материал '{title}' успешно сохранен с ID {material_id}")
        return material_id
    except Exception as e:
        logger.error(f"Ошибка при сохранении материала: {e}")
        return None

# Функция для получения неотправленных материалов
async def get_pending_materials():
    """Возвращает список неотправленных материалов"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT id, title, content, scheduled_at, created_at
        FROM newsletter_materials
        WHERE is_sent = FALSE
        ORDER BY scheduled_at ASC, created_at ASC
        ''')
        
        materials = cursor.fetchall()
        conn.close()
        
        return materials
    except Exception as e:
        logger.error(f"Ошибка при получении неотправленных материалов: {e}")
        return []

# Функция для отправки материала всем пользователям
async def send_material_to_all_users(material_id, title, content):
    """Отправляет материал всем авторизованным пользователям"""
    try:
        # Проверяем, находимся ли в рабочих часах
        moscow_time = get_moscow_time()
        if not is_working_hours(moscow_time):
            logger.warning(f"Попытка отправки материала вне рабочих часов: {moscow_time.strftime('%H:%M')} МСК")
            return 0, 0
        
        users = await get_all_users()
        sent_count = 0
        failed_count = 0
        
        # Форматируем сообщение
        message_text = (
            f"📢 *{title}*\n\n{content}\n\n"
            f"---\n💡 _Информационная рассылка FPV Drone Workshop_\n"
            f"🕐 _Отправлено: {moscow_time.strftime('%d.%m.%Y %H:%M')} МСК_"
        )
        
        for user in users:
            user_id = user[0]
            try:
                await bot.send_message(
                    user_id, 
                    message_text, 
                    parse_mode="Markdown",
                    disable_web_page_preview=True
                )
                sent_count += 1
                await asyncio.sleep(0.1)  # Небольшая задержка между отправками
            except Exception as e:
                logger.warning(f"Не удалось отправить сообщение пользователю {user_id}: {e}")
                failed_count += 1
        
        # Отмечаем материал как отправленный
        await mark_material_as_sent(material_id)
        
        logger.info(f"Материал '{title}' отправлен {sent_count} пользователям, неудачных отправок: {failed_count}")
        
        # Уведомляем админа о результатах рассылки
        if ADMIN_ID:
            admin_message = (
                f"📊 *Результаты рассылки*\n\n"
                f"Материал: {title}\n"
                f"✅ Успешно отправлено: {sent_count}\n"
                f"❌ Неудачных отправок: {failed_count}\n"
                f"📅 Время отправки: {moscow_time.strftime('%d.%m.%Y %H:%M')} МСК"
            )
            try:
                await bot.send_message(ADMIN_ID, admin_message, parse_mode="Markdown")
            except Exception as e:
                logger.error(f"Не удалось отправить уведомление админу: {e}")
        
        return sent_count, failed_count
        
    except Exception as e:
        logger.error(f"Ошибка при отправке материала всем пользователям: {e}")
        return 0, 0

# Функция для отметки материала как отправленного
async def mark_material_as_sent(material_id):
    """Отмечает материал как отправленный"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
        UPDATE newsletter_materials 
        SET is_sent = TRUE, sent_at = CURRENT_TIMESTAMP
        WHERE id = ?
        ''', (material_id,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Материал {material_id} отмечен как отправленный")
        return True
    except Exception as e:
        logger.error(f"Ошибка при отметке материала как отправленного: {e}")
        return False

# Обработчик команды для создания материала (только для админов)
async def create_material_command(message: types.Message):
    """Обработчик команды для создания материала"""
    user_id = message.from_user.id
    
    # Проверяем, является ли пользователь администратором
    if user_id != ADMIN_ID:
        await message.answer("У вас нет прав для создания материалов.")
        return
    
    moscow_time = get_moscow_time()
    working_status = "🟢 Активна" if is_working_hours(moscow_time) else "🔴 Неактивна"
    
    await message.answer(
        f"📝 *Создание информационного материала*\n\n"
        f"🕐 Текущее время: {moscow_time.strftime('%d.%m.%Y %H:%M')} МСК\n"
        f"📡 Рассылка: {working_status} (10:00-21:00 МСК)\n\n"
        f"Введите заголовок материала (или нажмите '❌ Отмена' для отмены):",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )
    await NewsletterStates.waiting_for_title.set()

# Обработчик ввода заголовка
async def process_material_title(message: types.Message, state: FSMContext):
    """Обработчик ввода заголовка материала"""
    text = message.text
    
    if text == "❌ Отмена":
        await message.answer(
            "Создание материала отменено.",
            reply_markup=get_admin_keyboard()
        )
        await state.finish()
        return
    
    # Сохраняем заголовок в состоянии
    await state.update_data(title=text)
    
    await message.answer(
        f"✅ Заголовок сохранен: *{text}*\n\n"
        "Теперь введите содержимое материала:",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )
    await NewsletterStates.waiting_for_content.set()

# Обработчик ввода содержимого
async def process_material_content(message: types.Message, state: FSMContext):
    """Обработчик ввода содержимого материала"""
    text = message.text
    
    if text == "❌ Отмена":
        await message.answer(
            "Создание материала отменено.",
            reply_markup=get_admin_keyboard()
        )
        await state.finish()
        return
    
    # Получаем данные из состояния
    data = await state.get_data()
    title = data.get("title")
    
    # Сохраняем содержимое в состоянии
    await state.update_data(content=text)
    
    moscow_time = get_moscow_time()
    is_working = is_working_hours(moscow_time)
    
    # Создаем клавиатуру для выбора времени отправки
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    
    if is_working:
        keyboard.add(types.InlineKeyboardButton("📤 Отправить сейчас", callback_data="send_now"))
    else:
        next_working = get_next_working_time(moscow_time)
        keyboard.add(types.InlineKeyboardButton(
            f"⏰ Запланировать на {next_working.strftime('%d.%m %H:%M')} МСК", 
            callback_data="schedule_next_working"
        ))
    
    keyboard.add(types.InlineKeyboardButton("💾 Сохранить как черновик", callback_data="save_draft"))
    
    status_text = ""
    if not is_working:
        status_text = f"\n\n🔴 *Рассылка сейчас неактивна* (рабочие часы: 10:00-21:00 МСК)"
    
    await message.answer(
        f"✅ Материал готов!\n\n"
        f"*Заголовок:* {title}\n"
        f"*Содержимое:* {text[:100]}{'...' if len(text) > 100 else ''}{status_text}\n\n"
        f"Выберите действие:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# Обработчик выбора действия с материалом
async def process_material_action(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработчик выбора действия с материалом"""
    await callback_query.answer()
    
    action = callback_query.data
    data = await state.get_data()
    title = data.get("title")
    content = data.get("content")
    user_id = callback_query.from_user.id
    
    if action == "send_now":
        # Проверяем рабочие часы еще раз
        if not is_working_hours():
            await callback_query.message.edit_text(
                "❌ Рассылка сейчас неактивна (рабочие часы: 10:00-21:00 МСК).\n"
                "Материал сохранен как черновик."
            )
            await save_material(title, content, "manual", user_id)
        else:
            # Сохраняем материал и отправляем сразу
            material_id = await save_material(title, content, "manual", user_id)
            
            if material_id:
                await callback_query.message.edit_text("📤 Отправляем материал всем пользователям...")
                
                sent_count, failed_count = await send_material_to_all_users(material_id, title, content)
                
                await callback_query.message.edit_text(
                    f"✅ *Материал отправлен!*\n\n"
                    f"📊 Статистика:\n"
                    f"• Успешно отправлено: {sent_count}\n"
                    f"• Неудачных отправок: {failed_count}",
                    parse_mode="Markdown"
                )
            else:
                await callback_query.message.edit_text("❌ Ошибка при сохранении материала.")
    
    elif action == "schedule_next_working":
        # Планируем на следующее рабочее время
        next_working_time = get_next_working_time()
        material_id = await save_material(title, content, "manual", user_id, next_working_time.isoformat())
        
        if material_id:
            await callback_query.message.edit_text(
                f"⏰ *Материал запланирован на отправку*\n\n"
                f"📅 Время отправки: {next_working_time.strftime('%d.%m.%Y %H:%M')} МСК\n"
                f"🆔 ID материала: {material_id}"
            )
        else:
            await callback_query.message.edit_text("❌ Ошибка при сохранении материала.")
    
    elif action == "save_draft":
        # Сохраняем как черновик
        material_id = await save_material(title, content, "manual", user_id)
        
        if material_id:
            await callback_query.message.edit_text(
                f"💾 *Материал сохранен как черновик*\n\n"
                f"ID материала: {material_id}\n"
                f"Вы можете отправить его позже через админ-панель."
            )
        else:
            await callback_query.message.edit_text("❌ Ошибка при сохранении материала.")
    
    await state.finish()

# Обработчик команды для просмотра материалов (только для админов)
async def list_materials_command(message: types.Message):
    """Обработчик команды для просмотра материалов"""
    user_id = message.from_user.id
    
    # Проверяем, является ли пользователь администратором
    if user_id != ADMIN_ID:
        await message.answer("У вас нет прав для просмотра материалов.")
        return
    
    materials = await get_pending_materials()
    moscow_time = get_moscow_time()
    working_status = "🟢 Активна" if is_working_hours(moscow_time) else "🔴 Неактивна"
    
    if materials:
        materials_text = (
            f"📋 *Неотправленные материалы:*\n\n"
            f"🕐 Текущее время: {moscow_time.strftime('%d.%m.%Y %H:%M')} МСК\n"
            f"📡 Рассылка: {working_status} (10:00-21:00 МСК)\n\n"
        )
        
        for material in materials:
            material_id = material[0]
            title = material[1]
            content = material[2]
            scheduled_at = material[3]
            created_at = material[4]
            
            # Сокращаем содержимое для предварительного просмотра
            short_content = content[:100] + "..." if len(content) > 100 else content
            
            materials_text += f"🆔 *ID:* {material_id}\n"
            materials_text += f"📝 *Заголовок:* {title}\n"
            materials_text += f"📄 *Содержимое:* {short_content}\n"
            materials_text += f"📅 *Создан:* {created_at}\n"
            if scheduled_at:
                materials_text += f"⏰ *Запланирован:* {scheduled_at}\n"
            materials_text += "\n---\n\n"
        
        # Создаем клавиатуру для действий
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        if is_working_hours(moscow_time):
            keyboard.add(types.InlineKeyboardButton("📤 Отправить все", callback_data="send_all_materials"))
        keyboard.add(types.InlineKeyboardButton("🗑️ Очистить список", callback_data="clear_materials"))
        
        await message.answer(materials_text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        await message.answer(
            f"📭 Нет неотправленных материалов.\n\n"
            f"🕐 Текущее время: {moscow_time.strftime('%d.%m.%Y %H:%M')} МСК\n"
            f"📡 Рассылка: {working_status} (10:00-21:00 МСК)"
        )

# Обработчик команды для генерации материала с помощью ИИ
async def generate_material_command(message: types.Message):
    """Обработчик команды для генерации материала с помощью ИИ"""
    user_id = message.from_user.id
    
    # Проверяем, является ли пользователь администратором
    if user_id != ADMIN_ID:
        await message.answer("У вас нет прав для генерации материалов.")
        return
    
    if not OPENAI_API_KEY:
        await message.answer("❌ OpenAI API ключ не настроен. Автоматическая генерация недоступна.")
        return
    
    moscow_time = get_moscow_time()
    working_status = "🟢 Активна" if is_working_hours(moscow_time) else "🔴 Неактивна"
    
    await message.answer(
        f"🤖 Генерирую материал с помощью ИИ...\n\n"
        f"🕐 Время: {moscow_time.strftime('%H:%M')} МСК\n"
        f"📡 Рассылка: {working_status}"
    )
    
    # Генерируем материал
    material_data = await generate_material_with_ai()
    
    if material_data:
        # Определяем время для отправки
        if is_working_hours(moscow_time):
            send_time_text = "сейчас"
            send_callback = f"send_material_now"
        else:
            next_working = get_next_working_time(moscow_time)
            send_time_text = f"{next_working.strftime('%d.%m %H:%M')} МСК"
            send_callback = f"send_material_scheduled"
        
        # Сохраняем сгенерированный материал
        scheduled_time = None if is_working_hours(moscow_time) else get_next_working_time(moscow_time)
        material_id = await save_material(
            material_data["title"], 
            material_data["content"], 
            "ai_generated", 
            user_id,
            scheduled_time.isoformat() if scheduled_time else None
        )
        
        if material_id:
            # Создаем клавиатуру для действий
            keyboard = types.InlineKeyboardMarkup(row_width=1)
            keyboard.add(
                types.InlineKeyboardButton(f"📤 Отправить {send_time_text}", callback_data=f"send_material_{material_id}"),
                types.InlineKeyboardButton("💾 Сохранить как черновик", callback_data="save_as_draft")
            )
            
            await message.answer(
                f"✅ *Материал сгенерирован!*\n\n"
                f"*Заголовок:* {material_data['title']}\n\n"
                f"*Содержимое:*\n{material_data['content']}\n\n"
                f"Что делать с материалом?",
                parse_mode="Markdown",
                reply_markup=keyboard
            )
        else:
            await message.answer("❌ Ошибка при сохранении сгенерированного материала.")
    else:
        await message.answer("❌ Не удалось сгенерировать материал. Попробуйте позже.")

# Обработчик отправки конкретного материала
async def send_specific_material(callback_query: types.CallbackQuery):
    """Обработчик отправки конкретного материала"""
    await callback_query.answer()
    
    material_id = int(callback_query.data.split('_')[2])
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT title, content FROM newsletter_materials WHERE id = ? AND is_sent = FALSE
        ''', (material_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            title, content = result
            
            # Проверяем рабочие часы
            if not is_working_hours():
                moscow_time = get_moscow_time()
                next_working = get_next_working_time(moscow_time)
                await callback_query.message.edit_text(
                    f"❌ Рассылка сейчас неактивна (рабочие часы: 10:00-21:00 МСК).\n\n"
                    f"Материал будет отправлен автоматически в {next_working.strftime('%d.%m.%Y %H:%M')} МСК"
                )
                return
            
            await callback_query.message.edit_text("📤 Отправляем материал всем пользователям...")
            
            sent_count, failed_count = await send_material_to_all_users(material_id, title, content)
            
            await callback_query.message.edit_text(
                f"✅ *Материал отправлен!*\n\n"
                f"📊 Статистика:\n"
                f"• Успешно отправлено: {sent_count}\n"
                f"• Неудачных отправок: {failed_count}",
                parse_mode="Markdown"
            )
        else:
            await callback_query.message.edit_text("❌ Материал не найден или уже отправлен.")
            
    except Exception as e:
        logger.error(f"Ошибка при отправке материала {material_id}: {e}")
        await callback_query.message.edit_text("❌ Ошибка при отправке материала.")

# Обработчик команды для просмотра статуса рассылки
async def newsletter_status_command(message: types.Message):
    """Обработчик команды для просмотра статуса рассылки"""
    user_id = message.from_user.id
    
    # Проверяем, является ли пользователь администратором
    if user_id != ADMIN_ID:
        await message.answer("У вас нет прав для просмотра статуса рассылки.")
        return
    
    from scheduler import get_scheduler_info
    
    try:
        info = await get_scheduler_info()
        
        status_text = (
            f"📊 *Статус системы рассылки*\n\n"
            f"🕐 *Текущее время:* {info['current_time_msk']} МСК\n"
            f"📡 *Статус:* {info['status']}\n"
            f"⏰ *Рабочие часы:* {info['work_hours']}\n\n"
            f"{'🟢' if info['is_working_hours'] else '🔴'} *Рассылка {'активна' if info['is_working_hours'] else 'неактивна'}*"
        )
        
        await message.answer(status_text, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Ошибка при получении статуса рассылки: {e}")
        await message.answer("❌ Ошибка при получении статуса рассылки.")

def register_newsletter_handlers(dp: Dispatcher):
    """Регистрирует обработчики для рассылки"""
    dp.register_message_handler(create_material_command, lambda msg: msg.text == "📝 Создать материал", state="*")
    dp.register_message_handler(list_materials_command, lambda msg: msg.text == "📋 Материалы", state="*")
    dp.register_message_handler(generate_material_command, lambda msg: msg.text == "🤖 Генерировать материал", state="*")
    dp.register_message_handler(newsletter_status_command, lambda msg: msg.text == "📊 Статус рассылки", state="*")
    
    dp.register_message_handler(process_material_title, state=NewsletterStates.waiting_for_title)
    dp.register_message_handler(process_material_content, state=NewsletterStates.waiting_for_content)
    
    # Регистрируем обработчики callback-запросов
    dp.register_callback_query_handler(process_material_action, lambda c: c.data in ["send_now", "schedule_next_working", "save_draft"], state="*")
    dp.register_callback_query_handler(send_specific_material, lambda c: c.data and c.data.startswith('send_material_'), state="*")

# Инициализация таблиц для рассылки при импорте модуля
init_newsletter_tables()
logger.info("Модуль рассылки загружен")
