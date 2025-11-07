import logging
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис для отправки различных типов уведомлений"""
    
    def __init__(self, bot_controller):
        self.bot = bot_controller
        self.notifications_sent = 0
        logger.info("✅ NotificationService инициализирован")
    
    async def notify_withdrawal(self, platform: str, amount_rub: float, amount_usdt: float, tx_id: str):
        """Уведомление об успешном выводе"""
        text = (
            f"✅ <b>Вывод средств</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"💵 Сумма: {amount_rub:.2f}₽\n"
            f"💎 USDT: {amount_usdt:.4f}\n"
            f"🆔 TX ID: <code>{tx_id}</code>\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info(f"📤 Отправлено уведомление о выводе с {platform}")
    
    async def notify_error(self, error_type: str, details: str):
        """Уведомление об ошибке"""
        text = (
            f"❌ <b>Ошибка</b>\n\n"
            f"📝 Тип: {error_type}\n"
            f"💬 Детали: {details}\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.warning(f"⚠️ Отправлено уведомление об ошибке: {error_type}")
    
    async def notify_ban(self, platform: str, account: str):
        """Уведомление о бане аккаунта"""
        text = (
            f"🚫 <b>Аккаунт заблокирован!</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"👤 Аккаунт: {account}\n"
            f"⚠️ Действие: переключение на резервный\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.error(f"🚫 Отправлено уведомление о бане: {platform}/{account}")
    
    async def notify_threshold_reached(self, platform: str, balance: float, threshold: float):
        """Уведомление о достижении порога вывода"""
        text = (
            f"🎯 <b>Достигнут порог вывода</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"💰 Баланс: {balance:.2f}₽\n"
            f"📊 Порог: {threshold:.2f}₽\n"
            f"⏳ Инициирую автовывод..."
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info(f"🎯 Отправлено уведомление о пороге: {platform}")
    
    async def notify_daily_report(self, report: Dict):
        """Ежедневный отчет"""
        text = (
            f"📊 <b>Ежедневный отчет</b>\n\n"
            f"📅 Дата: {report.get('date', 'н/д')}\n"
            f"💰 Заработано: {report.get('total_earned', 0):.2f}₽\n"
            f"💎 В USDT: {report.get('total_earned_usdt', 0):.4f}\n"
            f"📤 Выводов: {report.get('withdrawals_count', 0)}\n"
            f"✅ Задач: {report.get('tasks_completed', 0)}\n"
            f"⏱ Часов работы: {report.get('work_hours', 0):.1f}\n"
            f"📈 Лучшее задание: {report.get('best_task', 'н/д')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info("📊 Отправлен ежедневный отчет")
    
    async def notify_task_completed(self, task_name: str, reward: float, platform: str):
        """Уведомление о выполненном задании (если включено)"""
        text = (
            f"✅ <b>Задание выполнено</b>\n\n"
            f"📝 Задание: {task_name}\n"
            f"💰 Награда: {reward:.2f}₽\n"
            f"📱 Платформа: {platform}"
        )
        
        if self.bot.config.get('notification_settings', {}).get('on_task_complete', False):
            await self.bot.send_notification(text)
            self.notifications_sent += 1
    
    async def notify_startup(self):
        """Уведомление о запуске агента"""
        text = (
            f"🚀 <b>AI Earning Agent запущен</b>\n\n"
            f"⏰ Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"📊 Режим: автоматический\n"
            f"✅ Мониторинг платформ активирован"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info("🚀 Отправлено уведомление о запуске")
    
    async def notify_shutdown(self):
        """Уведомление об остановке агента"""
        text = (
            f"🛑 <b>AI Earning Agent остановлен</b>\n\n"
            f"⏰ Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"📊 Отправлено уведомлений: {self.notifications_sent}"
        )
        
        await self.bot.send_notification(text)
        logger.info("🛑 Отправлено уведомление об остановке")
import logging
import os
from typing import Optional
from aiogram import Bot

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис отправки уведомлений через Telegram"""
    
    def __init__(self, bot: Optional[Bot] = None):
        self.bot = bot
        self.admin_id = os.getenv('TELEGRAM_ADMIN_ID')
        
        if self.admin_id:
            try:
                self.admin_id = int(self.admin_id)
            except ValueError:
                logger.error(f"❌ Неверный формат TELEGRAM_ADMIN_ID: {self.admin_id}")
                self.admin_id = None
    
    def set_bot(self, bot: Bot):
        """Установить бота для отправки уведомлений"""
        self.bot = bot
    
    async def send_admin_notification(self, message: str, parse_mode: str = "HTML"):
        """Отправить уведомление админу"""
        if not self.bot or not self.admin_id:
            logger.info(f"📢 [Уведомление]: {message}")
            return
        
        try:
            await self.bot.send_message(
                chat_id=self.admin_id,
                text=message,
                parse_mode=parse_mode
            )
            logger.info("✅ Уведомление отправлено админу")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")
    
    async def send_error_notification(self, error: str, context: str = ""):
        """Отправить уведомление об ошибке"""
        message = f"❌ <b>Ошибка в системе</b>\n\n"
        if context:
            message += f"Контекст: {context}\n"
        message += f"Ошибка: {error}"
        
        await self.send_admin_notification(message)
    
    async def send_success_notification(self, message: str):
        """Отправить уведомление об успехе"""
        await self.send_admin_notification(f"✅ {message}")
    
    async def send_warning_notification(self, message: str):
        """Отправить предупреждение"""
        await self.send_admin_notification(f"⚠️ {message}")
