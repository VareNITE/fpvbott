import asyncio
import logging
from datetime import datetime, timedelta
import pytz
from newsletter import get_pending_materials, send_material_to_all_users, generate_material_with_ai, save_material
from config import ADMIN_ID
from create_bot import bot
import sqlite3
from config import DB_PATH

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Московская временная зона
MSK_TZ = pytz.timezone('Europe/Moscow')

class NewsletterScheduler:
    """Планировщик для автоматической рассылки материалов"""
    
    def __init__(self):
        self.is_running = False
        self.task = None
        # Рабочие часы рассылки (по МСК)
        self.work_start_hour = 10  # 10:00 МСК
        self.work_end_hour = 21    # 21:00 МСК
    
    async def start(self):
        """Запускает планировщик"""
        if self.is_running:
            logger.warning("Планировщик уже запущен")
            return
        
        self.is_running = True
        self.task = asyncio.create_task(self._scheduler_loop())
        logger.info("Планировщик рассылки запущен")
    
    async def stop(self):
        """Останавливает планировщик"""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        logger.info("Планировщик рассылки остановлен")
    
    def _get_moscow_time(self):
        """Возвращает текущее время в московской временной зоне"""
        return datetime.now(MSK_TZ)
    
    def _is_working_hours(self, check_time=None):
        """Проверяет, находится ли время в рабочих часах (10:00-21:00 МСК)"""
        if check_time is None:
            check_time = self._get_moscow_time()
        
        # Если время передано без временной зоны, считаем его московским
        if check_time.tzinfo is None:
            check_time = MSK_TZ.localize(check_time)
        else:
            # Конвертируем в московское время
            check_time = check_time.astimezone(MSK_TZ)
        
        current_hour = check_time.hour
        return self.work_start_hour <= current_hour < self.work_end_hour
    
    def _get_next_working_time(self, from_time=None):
        """Возвращает следующее рабочее время для отправки"""
        if from_time is None:
            from_time = self._get_moscow_time()
        
        # Если время передано без временной зоны, считаем его московским
        if from_time.tzinfo is None:
            from_time = MSK_TZ.localize(from_time)
        else:
            from_time = from_time.astimezone(MSK_TZ)
        
        # Если сейчас рабочее время, возвращаем текущее время
        if self._is_working_hours(from_time):
            return from_time
        
        # Если время до начала рабочего дня
        if from_time.hour < self.work_start_hour:
            return from_time.replace(hour=self.work_start_hour, minute=0, second=0, microsecond=0)
        
        # Если время после окончания рабочего дня, переносим на следующий день
        next_day = from_time + timedelta(days=1)
        return next_day.replace(hour=self.work_start_hour, minute=0, second=0, microsecond=0)
    
    async def _scheduler_loop(self):
        """Основной цикл планировщика"""
        while self.is_running:
            try:
                # Проверяем каждые 5 минут
                await asyncio.sleep(300)
                
                moscow_time = self._get_moscow_time()
                logger.debug(f"Проверка планировщика в {moscow_time.strftime('%H:%M:%S')} МСК")
                
                # Проверяем, находимся ли мы в рабочих часах
                if not self._is_working_hours(moscow_time):
                    logger.debug(f"Вне рабочих часов ({self.work_start_hour}:00-{self.work_end_hour}:00 МСК)")
                    continue
                
                # Проверяем, нужно ли отправлять материалы
                await self._check_and_send_materials()
                
                # Проверяем, нужно ли генерировать новые материалы
                await self._check_and_generate_materials()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ошибка в планировщике: {e}")
                await asyncio.sleep(60)  # Ждем минуту перед повторной попыткой
    
    async def _check_and_send_materials(self):
        """Проверяет и отправляет запланированные материалы"""
        try:
            materials = await get_pending_materials()
            moscow_time = self._get_moscow_time()
            
            for material in materials:
                material_id, title, content, scheduled_at, created_at = material
                
                # Если материал запланирован и время пришло
                if scheduled_at:
                    try:
                        # Парсим время из базы данных
                        if isinstance(scheduled_at, str):
                            scheduled_time = datetime.fromisoformat(scheduled_at.replace('Z', ''))
                            # Считаем время из БД московским
                            scheduled_time = MSK_TZ.localize(scheduled_time)
                        else:
                            scheduled_time = scheduled_at
                            if scheduled_time.tzinfo is None:
                                scheduled_time = MSK_TZ.localize(scheduled_time)
                        
                        # Проверяем, пришло ли время и находимся ли в рабочих часах
                        if moscow_time >= scheduled_time and self._is_working_hours(moscow_time):
                            logger.info(f"Отправляем запланированный материал: {title}")
                            await send_material_to_all_users(material_id, title, content)
                        elif moscow_time >= scheduled_time and not self._is_working_hours(moscow_time):
                            # Если время пришло, но мы вне рабочих часов, переносим на следующее рабочее время
                            next_working_time = self._get_next_working_time(moscow_time)
                            await self._reschedule_material(material_id, next_working_time)
                            logger.info(f"Материал '{title}' перенесен на {next_working_time.strftime('%d.%m.%Y %H:%M')} МСК")
                            
                    except Exception as e:
                        logger.error(f"Ошибка при обработке запланированного материала {material_id}: {e}")
                
        except Exception as e:
            logger.error(f"Ошибка при проверке запланированных материалов: {e}")
    
    async def _reschedule_material(self, material_id, new_time):
        """Переносит материал на новое время"""
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
            UPDATE newsletter_materials 
            SET scheduled_at = ?
            WHERE id = ?
            ''', (new_time.isoformat(), material_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Ошибка при переносе материала {material_id}: {e}")
    
    async def _check_and_generate_materials(self):
        """Проверяет, нужно ли генерировать новые материалы"""
        try:
            settings = await self._get_newsletter_settings()
            
            if not settings.get('auto_generation_enabled', 'false').lower() == 'true':
                return
            
            daily_count = int(settings.get('daily_materials_count', '2'))
            last_generation = settings.get('last_auto_generation', '2025-01-01 00:00:00')
            
            # Парсим время последней генерации
            try:
                last_gen_time = datetime.fromisoformat(last_generation)
                if last_gen_time.tzinfo is None:
                    last_gen_time = MSK_TZ.localize(last_gen_time)
            except:
                last_gen_time = MSK_TZ.localize(datetime(2025, 1, 1))
            
            moscow_time = self._get_moscow_time()
            
            # Проверяем, прошло ли достаточно времени с последней генерации
            time_diff = moscow_time - last_gen_time
            hours_since_last = time_diff.total_seconds() / 3600
            
            # Генерируем материалы каждые 12 часов (если нужно 2 в день)
            # Но только в рабочие часы
            generation_interval = 24 / daily_count if daily_count > 0 else 24
            
            if hours_since_last >= generation_interval and self._is_working_hours(moscow_time):
                logger.info("Генерируем новый материал автоматически")
                await self._auto_generate_material()
                await self._update_last_generation_time()
                
        except Exception as e:
            logger.error(f"Ошибка при проверке автогенерации: {e}")
    
    async def _auto_generate_material(self):
        """Автоматически генерирует и сохраняет материал"""
        try:
            material_data = await generate_material_with_ai()
            
            if material_data:
                moscow_time = self._get_moscow_time()
                
                # Планируем отправку через 30 минут, но только в рабочие часы
                planned_time = moscow_time + timedelta(minutes=30)
                
                # Если запланированное время выходит за рабочие часы, переносим на следующий рабочий день
                if not self._is_working_hours(planned_time):
                    planned_time = self._get_next_working_time(planned_time)
                
                material_id = await save_material(
                    material_data["title"],
                    material_data["content"],
                    "ai_auto_generated",
                    None,  # Создано системой
                    planned_time.isoformat()
                )
                
                if material_id:
                    logger.info(f"Автоматически сгенерирован материал: {material_data['title']}")
                    logger.info(f"Запланирована отправка на: {planned_time.strftime('%d.%m.%Y %H:%M')} МСК")
                    
                    # Уведомляем админа
                    if ADMIN_ID:
                        admin_message = (
                            f"🤖 *Автоматически сгенерирован новый материал*\n\n"
                            f"📝 *Заголовок:* {material_data['title']}\n"
                            f"⏰ *Запланирована отправка:* {planned_time.strftime('%d.%m.%Y %H:%M')} МСК\n"
                            f"🆔 *ID материала:* {material_id}\n\n"
                            f"🕐 *Рабочие часы рассылки:* {self.work_start_hour}:00 - {self.work_end_hour}:00 МСК"
                        )
                        try:
                            await bot.send_message(ADMIN_ID, admin_message, parse_mode="Markdown")
                        except Exception as e:
                            logger.error(f"Не удалось отправить уведомление админу: {e}")
                
        except Exception as e:
            logger.error(f"Ошибка при автогенерации материала: {e}")
    
    async def _get_newsletter_settings(self):
        """Получает настройки рассылки из базы данных"""
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('SELECT setting_name, setting_value FROM newsletter_settings')
            rows = cursor.fetchall()
            conn.close()
            
            return {row[0]: row[1] for row in rows}
        except Exception as e:
            logger.error(f"Ошибка при получении настроек: {e}")
            return {}
    
    async def _update_last_generation_time(self):
        """Обновляет время последней генерации"""
        try:
            moscow_time = self._get_moscow_time()
            
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
            UPDATE newsletter_settings 
            SET setting_value = ?, updated_at = CURRENT_TIMESTAMP
            WHERE setting_name = 'last_auto_generation'
            ''', (moscow_time.isoformat(),))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Ошибка при обновлении времени последней генерации: {e}")
    
    async def get_schedule_info(self):
        """Возвращает информацию о расписании рассылки"""
        moscow_time = self._get_moscow_time()
        is_working = self._is_working_hours(moscow_time)
        
        if is_working:
            status = f"🟢 Рассылка активна (до {self.work_end_hour}:00 МСК)"
        else:
            next_working = self._get_next_working_time(moscow_time)
            status = f"🔴 Рассылка неактивна (следующая активация: {next_working.strftime('%d.%m %H:%M')} МСК)"
        
        return {
            "current_time_msk": moscow_time.strftime('%d.%m.%Y %H:%M:%S'),
            "is_working_hours": is_working,
            "work_hours": f"{self.work_start_hour}:00 - {self.work_end_hour}:00 МСК",
            "status": status
        }

# Глобальный экземпляр планировщика
newsletter_scheduler = NewsletterScheduler()

async def start_newsletter_scheduler():
    """Запускает планировщик рассылки"""
    await newsletter_scheduler.start()

async def stop_newsletter_scheduler():
    """Останавливает планировщик рассылки"""
    await newsletter_scheduler.stop()

async def get_scheduler_info():
    """Возвращает информацию о планировщике"""
    return await newsletter_scheduler.get_schedule_info()
