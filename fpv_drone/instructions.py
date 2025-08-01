from aiogram import types, Dispatcher
from aiogram.dispatcher.filters import Text
from create_bot import bot

def register_instructions_handlers(dp: Dispatcher):
    instructions_kb = types.InlineKeyboardMarkup(row_width=1)
    instructions_kb.add(
        types.InlineKeyboardButton("Сборка дрона", callback_data="instruction_assembly"),
        types.InlineKeyboardButton("Настройка полетного контроллера", callback_data="instruction_fc_setup"),
        types.InlineKeyboardButton("Настройка пид регулятора", callback_data="instruction_pid_setup"),
        types.InlineKeyboardButton("Первый полет", callback_data="instruction_first_flight"),
        types.InlineKeyboardButton("Вернуться в главное меню", callback_data="back_to_main")
    )

    @dp.callback_query_handler(Text(equals="show_instructions"))
    async def show_instructions(callback_query: types.CallbackQuery):
        await bot.answer_callback_query(callback_query.id)
        await bot.send_message(callback_query.from_user.id, "Выберите инструкцию:", reply_markup=instructions_kb)

    @dp.callback_query_handler(lambda c: c.data == 'instruction_assembly')
    async def assembly_instruction(callback_query: types.CallbackQuery):
        await bot.answer_callback_query(callback_query.id)
        await bot.send_message(callback_query.from_user.id, "Инструкция по сборке дрона...")

    @dp.callback_query_handler(lambda c: c.data == 'instruction_fc_setup')
    async def fc_setup_instruction(callback_query: types.CallbackQuery):
        await bot.answer_callback_query(callback_query.id)
        await bot.send_message(callback_query.from_user.id, "Инструкция по настройке полетного контроллера...")

    @dp.callback_query_handler(lambda c: c.data == 'instruction_pid_setup')
    async def pid_setup_instruction(callback_query: types.CallbackQuery):
        await bot.answer_callback_query(callback_query.id)
        
        pid_text = """
<b>Настройка PID регулятора</b>

PID регулятор (Пропорционально-Интегрально-Дифференциальный регулятор) - это система, которая помогает дрону поддерживать стабильность в полете.

<b>Основные компоненты PID:</b>
• <b>P (Пропорциональный)</b> - отвечает за силу реакции на отклонение. Чем выше значение, тем быстрее реакция.
• <b>I (Интегральный)</b> - устраняет накопленную ошибку. Помогает бороться с внешними воздействиями.
• <b>D (Дифференциальный)</b> - сглаживает резкие движения. Предотвращает перерегулирование.

<b>Базовая настройка для FPV дрона:</b>
1. Начните с заводских настроек вашего полетного контроллера
2. Увеличивайте P постепенно, пока дрон не начнет колебаться
3. Уменьшите P на 10-15% от этого значения
4. Настройте D для устранения колебаний
5. Добавьте немного I для стабильности при зависании

<b>Советы:</b>
• Делайте небольшие изменения (5-10%)
• Тестируйте после каждого изменения
• Записывайте значения, которые работают хорошо
• Используйте Blackbox для анализа полета

<b>Типичные проблемы:</b>
• Дрон дрожит - слишком высокий P или низкий D
• Медленная реакция - слишком низкий P
• Раскачивание после маневров - слишком высокий I
• Горячие моторы - слишком высокий D
        """
        
        back_button = types.InlineKeyboardMarkup()
        back_button.add(types.InlineKeyboardButton("Назад к инструкциям", callback_data="show_instructions"))
        
        await bot.send_message(callback_query.from_user.id, pid_text, parse_mode="HTML", reply_markup=back_button)

    @dp.callback_query_handler(lambda c: c.data == 'instruction_first_flight')
    async def first_flight_instruction(callback_query: types.CallbackQuery):
        await bot.answer_callback_query(callback_query.id)
        await bot.send_message(callback_query.from_user.id, "Инструкция по первому полету...")
