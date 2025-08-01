from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from create_bot import dp, bot
from database import add_code, delete_code, get_all_codes, get_all_users
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)

ADMIN_ID = int(os.getenv("ADMIN_ID"))

async def is_admin(user_id: int):
    return user_id == ADMIN_ID

class FSMCreateCode(StatesGroup):
    code = State()

class FSMDeleteCode(StatesGroup):
    code = State()

# Admin panel
async def handle_admin_panel(message: types.Message):
    if await is_admin(message.from_user.id):
        admin_kb = types.InlineKeyboardMarkup(row_width=1)
        admin_kb.add(
            types.InlineKeyboardButton("Создать код доступа", callback_data="create_code"),
            types.InlineKeyboardButton("Удалить код доступа", callback_data="delete_code"),
            types.InlineKeyboardButton("Список кодов доступа", callback_data="list_codes"),
            types.InlineKeyboardButton("Список авторизованных пользователей", callback_data="list_users"),
            types.InlineKeyboardButton("Вернуться в главное меню", callback_data="back_to_main")
        )
        
        await message.answer("Панель администратора:", reply_markup=admin_kb)
    else:
        await message.answer("У вас нет прав администратора.")

# Create code
async def create_code_start(callback_query: types.CallbackQuery, state: FSMContext):
    if await is_admin(callback_query.from_user.id):
        await FSMCreateCode.code.set()
        await callback_query.message.answer("Введите код доступа:")
    else:
        await callback_query.message.answer("У вас нет прав администратора.")
    await callback_query.answer()

async def create_code_process(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['code'] = message.text
    await add_code(data['code'])
    await message.answer(f"Код доступа {data['code']} создан.")
    await state.finish()

# Delete code
async def delete_code_start(callback_query: types.CallbackQuery, state: FSMContext):
    if await is_admin(callback_query.from_user.id):
        await FSMDeleteCode.code.set()
        await callback_query.message.answer("Введите код доступа для удаления:")
    else:
        await callback_query.message.answer("У вас нет прав администратора.")
    await callback_query.answer()

async def delete_code_process(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['code'] = message.text
    await delete_code(data['code'])
    await message.answer(f"Код доступа {data['code']} удален.")
    await state.finish()

# List codes
async def list_codes(callback_query: types.CallbackQuery):
    if await is_admin(callback_query.from_user.id):
        codes = await get_all_codes()
        if codes:
            code_list = "\n".join(codes)
            await callback_query.message.answer(f"Список кодов доступа:\n{code_list}")
        else:
            await callback_query.message.answer("Список кодов доступа пуст.")
    else:
        await callback_query.message.answer("У вас нет прав администратора.")
    await callback_query.answer()

# List users
async def list_users(callback_query: types.CallbackQuery):
    if await is_admin(callback_query.from_user.id):
        users = await get_all_users()
        if users:
            user_list = "\n".join([f"ID: {user[0]}, Username: {user[1]}, Имя: {user[2]} {user[3] or ''}" for user in users])
            await callback_query.message.answer(f"Список авторизованных пользователей:\n{user_list}")
        else:
            await callback_query.message.answer("Список авторизованных пользователей пуст.")
    else:
        await callback_query.message.answer("У вас нет прав администратора.")
    await callback_query.answer()

def register_admin_handlers(dp: Dispatcher):
    dp.register_message_handler(handle_admin_panel, commands=['admin'], state="*")
    dp.register_callback_query_handler(create_code_start, lambda c: c.data == 'create_code', state="*")
    dp.register_message_handler(create_code_process, state=FSMCreateCode.code)
    dp.register_callback_query_handler(delete_code_start, lambda c: c.data == 'delete_code', state="*")
    dp.register_message_handler(delete_code_process, state=FSMDeleteCode.code)
    dp.register_callback_query_handler(list_codes, lambda c: c.data == 'list_codes', state="*")
    dp.register_callback_query_handler(list_users, lambda c: c.data == 'list_users', state="*")
