import logging
import asyncio
import os

logger = logging.getLogger(__name__)

class TelegramUIController:
    """Контроллер UI Telegram Bot v6.0 - только кнопки (aiogram 3.x)"""
    
    def __init__(self):
        token = os.getenv('TELEGRAM_BOT_TOKEN', '')
        
        if not token:
            logger.warning("⚠️ TELEGRAM_BOT_TOKEN не настроен. Telegram UI отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            return
        
        try:
            from aiogram import Bot, Dispatcher, Router
            from aiogram.fsm.storage.memory import MemoryStorage
            from telegram.keyboards import TelegramKeyboards
            from telegram.admin_panel import AdminPanel
            from telegram.inline_editors import InlineEditors
            
            self.bot = Bot(token=token)
            storage = MemoryStorage()
            self.dp = Dispatcher(storage=storage)
            self.router = Router()
            
            self.keyboards = TelegramKeyboards()
            self.admin_panel = AdminPanel()
            self.editors = InlineEditors()
            
            self.orchestrator = None
            
            logger.info("✅ TelegramUIController инициализирован (aiogram 3.x)")
            logger.info("⚠️ Полная функциональность кнопок будет доступна после настройки handlers")
        except ImportError as e:
            logger.warning(f"⚠️ Ошибка импорта aiogram 3.x: {e}. Telegram UI отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Telegram UI: {e}")
            self.bot = None
            self.dp = None
            self.orchestrator = None
    
    def set_orchestrator(self, orchestrator):
        """Связать с оркестратором"""
        self.orchestrator = orchestrator
        logger.info("🔗 Оркестратор подключен к Telegram UI")
    
    async def start(self):
        """Запуск бота"""
        if not self.bot or not self.dp:
            logger.warning("⚠️ Telegram Bot не настроен, пропускаем запуск")
            return
        
        try:
            logger.info("🤖 Запуск Telegram Bot polling...")
            logger.info("ℹ️ В текущей версии используется упрощенный UI")
            logger.info("ℹ️ Полная кнопочная функциональность будет доступна после обновления handlers")
        except Exception as e:
            logger.error(f"❌ Ошибка запуска Telegram Bot: {e}")
    
    async def notify_admin(self, message: str):
        """Отправить уведомление админу"""
        if not self.bot or not self.admin_panel:
            logger.info(f"📢 [Уведомление админу]: {message}")
            return
        
        try:
            await self.bot.send_message(self.admin_panel.admin_id, message)
            logger.info("✅ Уведомление отправлено админу")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")
            logger.info(f"📢 [Уведомление]: {message}")
# Алиас для обратной совместимости
TelegramBotController = TelegramUIController
