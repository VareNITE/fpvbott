from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from keyboards import get_main_menu_keyboard
from utils import is_user_authorized
from create_bot import bot, dp  # Добавляем импорт dp из create_bot
import logging
import json
import os
import sqlite3
from config import DB_PATH
import random

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Определение состояний для FSM
class QuizStates(StatesGroup):
    answering = State()  # Состояние ответа на вопрос

# Инициализация таблицы для квиза
def init_quiz_tables():
    """Инициализирует таблицы для квиза в базе данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Создаем таблицу для результатов квиза
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            quiz_type TEXT NOT NULL,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Таблицы для квиза инициализированы успешно")
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации таблиц для квиза: {e}")
        return False

# Загрузка вопросов квиза из JSON файла
def load_quiz_questions():
    """Загружает вопросы для квиза из JSON файла."""
    try:
        if os.path.exists('quiz_questions.json'):
            with open('quiz_questions.json', 'r', encoding='utf-8') as file:
                return json.load(file)
        else:
            # Создаем стандартные вопросы, если файл не существует
            default_questions = {
                "assembly": [
                    {
                        "question": "Какой компонент отвечает за стабилизацию полета дрона?",
                        "options": [
                            "Полетный контроллер",
                            "ESC (регулятор скорости)",
                            "Приемник",
                            "Видеопередатчик"
                        ],
                        "correct_option": 0,
                        "explanation": "Полетный контроллер содержит гироскоп и акселерометр, которые отвечают за стабилизацию дрона в полете."
                    },
                    {
                        "question": "Что такое PID в контексте настройки дрона?",
                        "options": [
                            "Персональный идентификатор дрона",
                            "Пропорционально-интегрально-дифференциальный регулятор",
                            "Программа инициализации дрона",
                            "Протокол интерфейса данных"
                        ],
                        "correct_option": 1,
                        "explanation": "PID (Пропорционально-интегрально-дифференциальный регулятор) - это система, которая помогает дрону поддерживать стабильность в полете."
                    },
                    {
                        "question": "Какой тип аккумуляторов чаще всего используется в FPV дронах?",
                        "options": [
                            "NiMH",
                            "Li-Ion",
                            "LiPo",
                            "Lead-acid"
                        ],
                        "correct_option": 2,
                        "explanation": "LiPo (литий-полимерные) аккумуляторы наиболее распространены в FPV дронах благодаря высокой плотности энергии и способности отдавать большие токи."
                    },
                    {
                        "question": "Что означает термин 'прошивка' в контексте FPV дронов?",
                        "options": [
                            "Процесс пайки компонентов",
                            "Установка программного обеспечения на полетный контроллер",
                            "Крепление пропеллеров",
                            "Настройка видеопередатчика"
                        ],
                        "correct_option": 1,
                        "explanation": "Прошивка - это процесс установки или обновления программного обеспечения (firmware) на полетный контроллер дрона."
                    },
                    {
                        "question": "Какой компонент преобразует электрическую энергию в механическую для создания тяги?",
                        "options": [
                            "ESC",
                            "Полетный контроллер",
                            "Мотор",
                            "Приемник"
                        ],
                        "correct_option": 2,
                        "explanation": "Мотор преобразует электрическую энергию в механическую, создавая вращательное движение пропеллеров, что обеспечивает тягу дрона."
                    }
                ],
                "setup": [
                    {
                        "question": "Какое программное обеспечение чаще всего используется для настройки полетных контроллеров?",
                        "options": [
                            "Arduino IDE",
                            "Betaflight Configurator",
                            "Visual Studio Code",
                            "DJI Assistant"
                        ],
                        "correct_option": 1,
                        "explanation": "Betaflight Configurator - наиболее распространенное ПО для настройки полетных контроллеров на базе прошивки Betaflight."
                    },
                    {
                        "question": "Что нужно сделать перед калибровкой акселерометра?",
                        "options": [
                            "Запустить моторы на полную мощность",
                            "Установить дрон на наклонную поверхность",
                            "Установить дрон на ровную горизонтальную поверхность",
                            "Отключить питание дрона"
                        ],
                        "correct_option": 2,
                        "explanation": "Перед калибровкой акселерометра дрон необходимо установить на ровную горизонтальную поверхность, чтобы обеспечить правильную калибровку."
                    },
                    {
                        "question": "Какой протокол чаще всего используется для связи приемника с полетным контроллером?",
                        "options": [
                            "WiFi",
                            "Bluetooth",
                            "SBUS",
                            "USB"
                        ],
                        "correct_option": 2,
                        "explanation": "SBUS - цифровой протокол, который часто используется для связи приемника с полетным контроллером благодаря низкой задержке и высокой надежности."
                    },
                    {
                        "question": "Что такое Failsafe в настройках полетного контроллера?",
                        "options": [
                            "Функция автоматического возврата домой",
                            "Режим безопасного поведения при потере сигнала",
                            "Система предотвращения столкновений",
                            "Функция автоматической посадки"
                        ],
                        "correct_option": 1,
                        "explanation": "Failsafe - это режим безопасного поведения дрона при потере сигнала от передатчика, например, снижение и выключение моторов."
                    },
                    {
                        "question": "Какой параметр отвечает за чувствительность управления в настройках полетного контроллера?",
                        "options": [
                            "RC Rate",
                            "Expo",
                            "D-term",
                            "Throttle Mid"
                        ],
                        "correct_option": 0,
                        "explanation": "RC Rate определяет общую чувствительность управления дроном, влияя на скорость вращения дрона вокруг своих осей."
                    }
                ],
                "flight": [
                    {
                        "question": "Что нужно сделать перед первым полетом FPV дрона?",
                        "options": [
                            "Сразу лететь на максимальной скорости",
                            "Проверить все крепления и соединения",
                            "Установить максимальные значения PID",
                            "Отключить все системы безопасности"
                        ],
                        "correct_option": 1,
                        "explanation": "Перед первым полетом необходимо тщательно проверить все крепления и соединения, чтобы убедиться в безопасности полета."
                    },
                    {
                        "question": "Какой режим полета рекомендуется для новичков?",
                        "options": [
                            "Acro (акробатический)",
                            "Angle (угловой)",
                            "Horizon",
                            "Air"
                        ],
                        "correct_option": 1,
                        "explanation": "Angle (угловой) режим ограничивает наклон дрона и автоматически выравнивает его при отпускании стиков, что делает его идеальным для новичков."
                    },
                    {
                        "question": "Что означает термин 'пропвош' (prop wash) в FPV полетах?",
                        "options": [
                            "Техника очистки пропеллеров",
                            "Турбулентность, создаваемая пропеллерами",
                            "Специальный режим полета",
                            "Тип пропеллера"
                        ],
                        "correct_option": 1,
                        "explanation": "Пропвош (prop wash) - это турбулентность, создаваемая пропеллерами, которая может вызывать нестабильность дрона при определенных маневрах."
                    },
                    {
                        "question": "Какое минимальное расстояние рекомендуется соблюдать от людей при полете FPV дрона?",
                        "options": [
                            "5 метров",
                            "10 метров",
                            "30 метров",
                            "50 метров"
                        ],
                        "correct_option": 2,
                        "explanation": "Рекомендуется соблюдать минимальное расстояние в 30 метров от людей при полете FPV дрона для обеспечения безопасности."
                    },
                    {
                        "question": "Что такое 'punch out' в FPV полетах?",
                        "options": [
                            "Быстрый набор высоты с максимальной тягой",
                            "Техника посадки",
                            "Аварийное выключение моторов",
                            "Режим экономии энергии"
                        ],
                        "correct_option": 0,
                        "explanation": "Punch out - это маневр быстрого набора высоты с максимальной тягой, часто используемый для выхода из опасных ситуаций или для выполнения трюков."
                    }
                ]
            }
            
            with open('quiz_questions.json', 'w', encoding='utf-8') as file:
                json.dump(default_questions, file, ensure_ascii=False, indent=4)
            
            return default_questions
    except Exception as e:
        logger.error(f"Ошибка при загрузке вопросов для квиза: {e}")
        return {}

# Обработчик команды для запуска квиза
async def start_quiz_command(message: types.Message):
    """Обработчик команды для запуска квиза"""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if not await is_user_authorized(user_id):
        await message.answer("Для доступа к квизу необходимо авторизоваться.")
        return
    
    # Создаем клавиатуру с типами квизов
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.add(
        types.InlineKeyboardButton("🛠️ Сборка дрона", callback_data="quiz_assembly"),
        types.InlineKeyboardButton("⚙️ Настройка полетного контроллера", callback_data="quiz_setup"),
        types.InlineKeyboardButton("🚁 Полеты", callback_data="quiz_flight"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="quiz_cancel")
    )
    
    await message.answer(
        "🎮 *Квиз по FPV дронам*\n\n"
        "Проверьте свои знания в области FPV дронов! Выберите тему квиза:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# Обработчик выбора типа квиза
async def process_quiz_selection(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработчик выбора типа квиза"""
    await callback_query.answer()
    
    quiz_type = callback_query.data.split('_')[1]
    
    if quiz_type == "cancel":
        await callback_query.message.edit_text("Квиз отменен.")
        return
    
    # Загружаем вопросы для выбранного типа квиза
    questions = load_quiz_questions().get(quiz_type, [])
    
    if not questions:
        await callback_query.message.edit_text("К сожалению, вопросы для этого типа квиза не найдены.")
        return
    
    # Перемешиваем вопросы и выбираем 5 (или меньше, если вопросов меньше 5)
    random.shuffle(questions)
    selected_questions = questions[:min(5, len(questions))]
    
    # Сохраняем вопросы и текущий индекс в состоянии
    await state.update_data(
        questions=selected_questions,
        current_index=0,
        correct_answers=0,
        quiz_type=quiz_type
    )
    
    # Показываем первый вопрос
    await show_question(callback_query.message, state)
    await QuizStates.answering.set()

# Функция для показа текущего вопроса
async def show_question(message, state):
    """Показывает текущий вопрос квиза"""
    data = await state.get_data()
    questions = data['questions']
    current_index = data['current_index']
    correct_answers = data['correct_answers']
    
    # Если все вопросы заданы, показываем результат
    if current_index >= len(questions):
        await show_quiz_result(message, state)
        return
    
    # Получаем текущий вопрос
    question = questions[current_index]
    
    # Создаем клавиатуру с вариантами ответов
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for i, option in enumerate(question['options']):
        keyboard.add(types.InlineKeyboardButton(f"{chr(65 + i)}. {option}", callback_data=f"answer_{i}"))
    
    # Показываем вопрос и варианты ответов
    await message.edit_text(
        f"❓ *Вопрос {current_index + 1}/{len(questions)}*\n\n"
        f"{question['question']}\n\n"
        f"Выберите правильный ответ:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# Обработчик выбора ответа
async def process_answer(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработчик выбора ответа на вопрос"""
    await callback_query.answer()
    
    # Получаем выбранный ответ
    selected_option = int(callback_query.data.split('_')[1])
    
    # Получаем данные из состояния
    data = await state.get_data()
    questions = data['questions']
    current_index = data['current_index']
    correct_answers = data['correct_answers']
    
    # Получаем текущий вопрос
    question = questions[current_index]
    
    # Проверяем правильность ответа
    is_correct = selected_option == question['correct_option']
    
    # Обновляем счетчик правильных ответов
    if is_correct:
        correct_answers += 1
        await state.update_data(correct_answers=correct_answers)
    
    # Показываем результат ответа
    correct_option = question['options'][question['correct_option']]
    selected_option_text = question['options'][selected_option]
    
    result_text = (
        f"❓ *Вопрос {current_index + 1}/{len(questions)}*\n\n"
        f"{question['question']}\n\n"
        f"Ваш ответ: {selected_option_text}\n"
        f"{'✅ Правильно!' if is_correct else f'❌ Неправильно. Правильный ответ: {correct_option}'}\n\n"
        f"{question['explanation']}"
    )
    
    # Создаем клавиатуру для перехода к следующему вопросу
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("Следующий вопрос ➡️", callback_data="next_question"))
    
    await callback_query.message.edit_text(
        result_text,
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# Обработчик перехода к следующему вопросу
async def next_question(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработчик перехода к следующему вопросу"""
    await callback_query.answer()
    
    # Получаем данные из состояния
    data = await state.get_data()
    current_index = data['current_index']
    
    # Увеличиваем индекс текущего вопроса
    await state.update_data(current_index=current_index + 1)
    
    # Показываем следующий вопрос
    await show_question(callback_query.message, state)

# Функция для показа результата квиза
async def show_quiz_result(message, state):
    """Показывает результат квиза"""
    data = await state.get_data()
    correct_answers = data['correct_answers']
    total_questions = len(data['questions'])
    quiz_type = data['quiz_type']
    
    # Сохраняем результат в базу данных
    await save_quiz_result(message.chat.id, correct_answers, total_questions, quiz_type)
    
    # Определяем оценку
    percentage = (correct_answers / total_questions) * 100
    if percentage >= 90:
        grade = "🏆 Отлично! Вы эксперт в этой теме!"
    elif percentage >= 70:
        grade = "👍 Хорошо! Вы хорошо разбираетесь в теме."
    elif percentage >= 50:
        grade = "🙂 Неплохо! Есть куда расти."
    else:
        grade = "📚 Стоит еще поучиться. Не отчаивайтесь!"
    
    # Показываем результат
    result_text = (
        f"🎯 *Результаты квиза*\n\n"
        f"Тема: {get_quiz_type_name(quiz_type)}\n"
        f"Правильных ответов: {correct_answers} из {total_questions}\n"
        f"Процент правильных ответов: {percentage:.1f}%\n\n"
        f"{grade}\n\n"
        f"Хотите пройти еще один квиз? Используйте команду /quiz или кнопку '🎮 Квиз'."
    )
    
    # Создаем клавиатуру для возврата в главное меню
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("🔙 Вернуться в главное меню", callback_data="back_to_main"))
    
    await message.edit_text(
        result_text,
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    
    # Сбрасываем состояние
    await state.finish()

# Обработчик возврата в главное меню
async def back_to_main(callback_query: types.CallbackQuery):
    """Обработчик возврата в главное меню"""
    await callback_query.answer()
    
    await callback_query.message.answer(
        "Вы вернулись в главное меню. Выберите действие:",
        reply_markup=get_main_menu_keyboard()
    )

# Функция для сохранения результата квиза
async def save_quiz_result(user_id, score, total_questions, quiz_type):
    """Сохраняет результат квиза в базу данных"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO quiz_results (user_id, score, total_questions, quiz_type) VALUES (?, ?, ?, ?)",
            (user_id, score, total_questions, quiz_type)
        )
        
        conn.commit()
        conn.close()
        
        logger.info(f"Результат квиза пользователя {user_id} успешно сохранен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при сохранении результата квиза: {e}")
        return False

# Функция для получения названия типа квиза
def get_quiz_type_name(quiz_type):
    """Возвращает название типа квиза"""
    quiz_types = {
        "assembly": "Сборка дрона",
        "setup": "Настройка полетного контроллера",
        "flight": "Полеты"
    }
    return quiz_types.get(quiz_type, "Неизвестный тип")

# Обработчик команды для просмотра рейтинга
async def show_leaderboard_command(message: types.Message):
    """Обработчик команды для просмотра рейтинга"""
    user_id = message.from_user.id
    
    # Проверяем, авторизован ли пользователь
    if not await is_user_authorized(user_id):
        await message.answer("Для доступа к рейтингу необходимо авторизоваться.")
        return
    
    # Получаем рейтинг пользователей
    leaderboard = await get_leaderboard()
    
    if leaderboard:
        # Формируем сообщение с рейтингом
        leaderboard_text = "🏆 *Рейтинг пользователей*\n\n"
        
        for i, (user_id, username, first_name, last_name, total_score, total_quizzes) in enumerate(leaderboard):
            full_name = f"{first_name} {last_name}".strip() or "Неизвестно"
            username_text = f"@{username}" if username else ""
            
            leaderboard_text += f"{i+1}. {full_name} {username_text}\n"
            leaderboard_text += f"   Очки: {total_score} (квизов: {total_quizzes})\n\n"
        
        await message.answer(leaderboard_text, parse_mode="Markdown")
    else:
        await message.answer("Пока никто не проходил квизы. Будьте первым!")

# Функция для получения рейтинга пользователей
async def get_leaderboard():
    """Возвращает рейтинг пользователей по результатам квизов"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                u.user_id, 
                u.username, 
                u.first_name, 
                u.last_name, 
                SUM(qr.score) as total_score,
                COUNT(qr.id) as total_quizzes
            FROM quiz_results qr
            JOIN users u ON qr.user_id = u.user_id
            GROUP BY qr.user_id
            ORDER BY total_score DESC
            LIMIT 10
        """)
        
        leaderboard = cursor.fetchall()
        conn.close()
        
        return leaderboard
    except Exception as e:
        logger.error(f"Ошибка при получении рейтинга пользователей: {e}")
        return []

def register_quiz_handlers(dp: Dispatcher):
    """Регистрирует обработчики для квиза"""
    dp.register_message_handler(start_quiz_command, lambda msg: msg.text == "🎮 Квиз", state="*")
    dp.register_message_handler(start_quiz_command, commands=['quiz'], state="*")
    dp.register_message_handler(show_leaderboard_command, lambda msg: msg.text == "🏆 Рейтинг", state="*")
    dp.register_message_handler(show_leaderboard_command, commands=['leaderboard'], state="*")
    
    # Регистрируем обработчики callback-запросов
    dp.register_callback_query_handler(process_quiz_selection, lambda c: c.data and c.data.startswith('quiz_'), state="*")
    dp.register_callback_query_handler(process_answer, lambda c: c.data and c.data.startswith('answer_'), state=QuizStates.answering)
    dp.register_callback_query_handler(next_question, lambda c: c.data and c.data == 'next_question', state=QuizStates.answering)
    dp.register_callback_query_handler(back_to_main, lambda c: c.data and c.data == 'back_to_main', state="*")

# Инициализация таблиц для квиза при импорте модуля
init_quiz_tables()
# Загрузка вопросов для квиза при импорте модуля
load_quiz_questions()
logger.info("Модуль квиза загружен")
