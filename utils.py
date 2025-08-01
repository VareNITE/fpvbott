from database import check_user

async def is_user_authorized(user_id):
    """Проверяет, авторизован ли пользователь."""
    return await check_user(user_id)
