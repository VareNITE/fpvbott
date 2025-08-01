from aiogram import types

def get_start_keyboard():
    """Возвращает клавиатуру для стартового экрана."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("🔑 Авторизация"))
    return keyboard

def get_main_menu_keyboard():
    """Возвращает клавиатуру главного меню."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.add(
        types.KeyboardButton("📚 Инструкции"),
        types.KeyboardButton("❓ FAQ"),
        types.KeyboardButton("📝 Оставить заявку"),
        types.KeyboardButton("📋 Мои заявки"),
        types.KeyboardButton("🎮 Квиз"),
        types.KeyboardButton("🏆 Рейтинг"),
        types.KeyboardButton("🤖 Ассистент"),
        types.KeyboardButton("⚙️ Админ панель")
    )
    return keyboard

def get_admin_keyboard():
    """Возвращает клавиатуру админ-панели."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    keyboard.add(
        types.KeyboardButton("➕ Создать код доступа"),
        types.KeyboardButton("➖ Удалить код доступа"),
        types.KeyboardButton("📋 Список кодов доступа"),
        types.KeyboardButton("👥 Список пользователей"),
        types.KeyboardButton("📊 Все заявки"),
        types.KeyboardButton("📊 Список отчетов"),
        types.KeyboardButton("📝 Создать материал"),
        types.KeyboardButton("📋 Материалы"),
        types.KeyboardButton("🤖 Генерировать материал"),
        types.KeyboardButton("📊 Статус рассылки"),
        types.KeyboardButton("🔙 Вернуться в главное меню")
    )
    return keyboard

def get_instructions_keyboard():
    """Возвращает клавиатуру с инструкциями."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    keyboard.add(
        types.KeyboardButton("🛠️ Сборка дрона"),
        types.KeyboardButton("⚙️ Настройка полетного контроллера"),
        types.KeyboardButton("🎮 Настройка PID регулятора"),
        types.KeyboardButton("🚁 Первый полет"),
        types.KeyboardButton("🔌 Инструкция по пайке"),
        types.KeyboardButton("💾 Инструкция по прошивке"),
        types.KeyboardButton("🔙 Вернуться в главное меню")
    )
    return keyboard

def get_faq_keyboard():
    """Возвращает клавиатуру с вопросами FAQ."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    keyboard.add(
        types.KeyboardButton("❓ Как начать сборку?"),
        types.KeyboardButton("❓ Где взять схему?"),
        types.KeyboardButton("❓ Как оформить заказ на новые детали?"),
        types.KeyboardButton("❓ Как калибровать полетный контроллер?"),
        types.KeyboardButton("❓ Как правильно заряжать и хранить аккумуляторы?"),
        types.KeyboardButton("🔙 Вернуться в главное меню")
    )
    return keyboard

def get_cancel_keyboard():
    """Возвращает клавиатуру с кнопкой отмены."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("❌ Отмена"))
    return keyboard

def get_back_keyboard():
    """Возвращает клавиатуру с кнопкой возврата в главное меню."""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("◀️ Назад в главное меню"))
    return keyboard

def get_inline_auth_keyboard():
    """Возвращает инлайн-клавиатуру для авторизации."""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("🔑 Авторизоваться", callback_data="auth"))
    return keyboard
