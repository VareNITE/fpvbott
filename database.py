import sqlite3
import os
import logging
from datetime import datetime
from config import DB_PATH

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def db_start():
    """Инициализирует базу данных и создает необходимые таблицы, если они не существуют."""
    try:
        # Проверяем, существует ли файл базы данных
        db_exists = os.path.exists(DB_PATH)
        
        # Подключаемся к базе данных (создаст файл, если он не существует)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Создаем таблицу для кодов доступа
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS access_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Создаем таблицу для авторизованных пользователей
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            auth_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Создаем таблицу для отчетов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            report_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        ''')
        
        conn.commit()
        conn.close()
        
        if not db_exists:
            logger.info("База данных создана успешно")
        else:
            logger.info("Подключение к существующей базе данных")
            
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {e}")
        return False

async def add_code(code):
    """Добавляет новый код доступа в базу данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("INSERT INTO access_codes (code) VALUES (?)", (code,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Код доступа '{code}' успешно добавлен")
        return True
    except sqlite3.IntegrityError:
        logger.warning(f"Код доступа '{code}' уже существует")
        return False
    except Exception as e:
        logger.error(f"Ошибка при добавлении кода доступа: {e}")
        return False

async def delete_code(code):
    """Удаляет код доступа из базы данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM access_codes WHERE code = ?", (code,))
        
        if cursor.rowcount > 0:
            logger.info(f"Код доступа '{code}' успешно удален")
            result = True
        else:
            logger.warning(f"Код доступа '{code}' не найден")
            result = False
        
        conn.commit()
        conn.close()
        
        return result
    except Exception as e:
        logger.error(f"Ошибка при удалении кода доступа: {e}")
        return False

async def check_code(code):
    """Проверяет существование кода доступа в базе данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT code FROM access_codes WHERE code = ?", (code,))
        result = cursor.fetchone() is not None
        
        conn.close()
        
        return result
    except Exception as e:
        logger.error(f"Ошибка при проверке кода доступа: {e}")
        return False

async def add_user(user_id, username, first_name, last_name):
    """Добавляет нового авторизованного пользователя в базу данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT OR REPLACE INTO users (user_id, username, first_name, last_name) VALUES (?, ?, ?, ?)",
            (user_id, username, first_name, last_name)
        )
        
        conn.commit()
        conn.close()
        
        logger.info(f"Пользователь {user_id} успешно добавлен/обновлен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении пользователя: {e}")
        return False

async def check_user(user_id):
    """Проверяет, авторизован ли пользователь."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone() is not None
        
        conn.close()
        
        return result
    except Exception as e:
        logger.error(f"Ошибка при проверке пользователя: {e}")
        return False

async def get_all_codes():
    """Возвращает список всех кодов доступа."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT code FROM access_codes ORDER BY created_at DESC")
        codes = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        
        return codes
    except Exception as e:
        logger.error(f"Ошибка при получении списка кодов доступа: {e}")
        return []

async def get_all_users():
    """Возвращает список всех авторизованных пользователей."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT user_id, username, first_name, last_name FROM users ORDER BY auth_date DESC")
        users = cursor.fetchall()
        
        conn.close()
        
        return users
    except Exception as e:
        logger.error(f"Ошибка при получении списка пользователей: {e}")
        return []

async def add_report(user_id, name, report_text):
    """Добавляет новый отчет в базу данных."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO reports (user_id, name, report_text) VALUES (?, ?, ?)",
            (user_id, name, report_text)
        )
        
        conn.commit()
        conn.close()
        
        logger.info(f"Отчет от пользователя {user_id} успешно добавлен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении отчета: {e}")
        return False

async def get_all_reports():
    """Возвращает список всех отчетов."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT r.id, r.user_id, u.username, u.first_name, u.last_name, r.name, r.report_text, r.created_at 
            FROM reports r
            JOIN users u ON r.user_id = u.user_id
            ORDER BY r.created_at DESC
        """)
        reports = cursor.fetchall()
        
        conn.close()
        
        return reports
    except Exception as e:
        logger.error(f"Ошибка при получении списка отчетов: {e}")
        return []

async def get_user_reports(user_id):
    """Возвращает список отчетов конкретного пользователя."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT r.id, r.name, r.report_text, r.created_at 
            FROM reports r
            WHERE r.user_id = ?
            ORDER BY r.created_at DESC
        """, (user_id,))
        reports = cursor.fetchall()
        
        conn.close()
        
        return reports
    except Exception as e:
        logger.error(f"Ошибка при получении списка отчетов пользователя: {e}")
        return []
