import logging
import asyncio
import os
from typing import Optional

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.storage.memory import MemoryStorage

logger = logging.getLogger(__name__)


class TelegramBotController:
    """Контроллер Telegram Bot v6.5 - полная интеграция с оркестратором"""

    def __init__(self):
        token = os.getenv('TELEGRAM_BOT_TOKEN', '')

        if not token:
            logger.warning("⚠️ TELEGRAM_BOT_TOKEN не настроен. Telegram Bot отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            return

        try:
            self.bot = Bot(token=token)
            storage = MemoryStorage()
            self.dp = Dispatcher(storage=storage)
            self.router = Router()

            from telegram.keyboards import MainKeyboards
            self.keyboards = MainKeyboards()
            self.callback_handlers = None
            self.orchestrator = None

            # Регистрация базовых команд
            self._register_handlers()

            logger.info("✅ TelegramBotController инициализирован (aiogram 3.x)")
        except ImportError as e:
            logger.warning(f"⚠️ Ошибка импорта aiogram: {e}. Telegram Bot отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Telegram Bot: {e}")
            self.bot = None
            self.dp = None
            self.orchestrator = None

    def _register_handlers(self):
        """Регистрация обработчиков команд и callback"""
        # Команды
        self.router.message.register(self._handle_start, Command(commands=['start']))
        self.router.message.register(self._handle_help, Command(commands=['help']))
        self.router.message.register(self._handle_balance, Command(commands=['balance']))
        self.router.message.register(self._handle_report, Command(commands=['report']))

        # Callback handlers будут зарегистрированы после создания
        self.router.callback_query.register(self._handle_callback)

        # Регистрация роутера в диспетчере
        self.dp.include_router(self.router)

        logger.info("✅ Обработчики зарегистрированы")

    async def _handle_callback(self, callback: CallbackQuery):
        """Обработка всех callback запросов"""
        logger.info(f"🔘 Получен callback: {callback.data} от пользователя {callback.from_user.id}")
        
        if self.callback_handlers:
            try:
                await self.callback_handlers.handle(callback)
                logger.info(f"✅ Callback {callback.data} обработан успешно")
            except Exception as e:
                logger.error(f"❌ Ошибка обработки callback {callback.data}: {e}", exc_info=True)
                await callback.answer("❌ Произошла ошибка при обработке")
        else:
            logger.warning("⚠️ CallbackHandlers не инициализирован")
            await callback.answer("⚠️ Система инициализируется...")

    def set_orchestrator(self, orchestrator):
        """Связать с оркестратором"""
        if not orchestrator:
            logger.error("❌ Попытка установить пустой orchestrator!")
            return

        self.orchestrator = orchestrator
        logger.info("🔗 Оркестратор подключен к Telegram Bot")

        # Создать CallbackHandlers ПОСЛЕ получения оркестратора
        try:
            from telegram.callback_handlers import CallbackHandlers
            self.callback_handlers = CallbackHandlers(self.bot, self.orchestrator)
            logger.info("✅ CallbackHandlers успешно инициализирован")

            # Проверка что всё работает
            if hasattr(self.callback_handlers, 'handle'):
                logger.info("✅ Метод handle() доступен")
            else:
                logger.error("❌ Метод handle() не найден!")

        except Exception as e:
            logger.error(f"❌ Ошибка создания CallbackHandlers: {e}", exc_info=True)
            self.callback_handlers = None

    async def _handle_start(self, message: Message):
        """Обработчик команды /start"""

        # Диагностика системы
        orchestrator_status = "✅ Подключен" if self.orchestrator else "❌ Не подключен"
        callback_status = "✅ Готов" if self.callback_handlers else "❌ Не инициализирован"

        text = (
            "🤖 <b>AI Earning System v6.6</b>\n\n"
            f"Оркестратор: {orchestrator_status}\n"
            f"Обработчики: {callback_status}\n\n"
            "📊 Система работает в режиме: "
        )

        if self.orchestrator:
            mode = "🔴 Симуляция" if getattr(self.orchestrator, 'simulation_mode', True) else "🟢 Реальный"
            earned = getattr(self.orchestrator, 'earned_today', 0)
            text += f"{mode}\n💰 Заработано сегодня: {earned:.2f}₽\n\n"
        else:
            text += "⚠️ Инициализация...\n\n"

        text += "Выберите действие из меню:"

        await message.answer(text, reply_markup=self.keyboards.main_menu(), parse_mode="HTML")
        logger.info(f"✅ /start отправлен пользователю {message.from_user.id}")

    async def _handle_help(self, message: Message):
        """Обработчик команды /help"""
        help_text = (
            "ℹ️ <b>Справка по системе</b>\n\n"
            "<b>Основные функции:</b>\n"
            "💰 <b>Баланс</b> - просмотр заработка и вывод средств\n"
            "📊 <b>Статистика</b> - подробные отчёты о работе\n"
            "🤖 <b>Агенты</b> - управление рабочими агентами\n"
            "⚙️ <b>Настройки</b> - конфигурация системы\n\n"
            "<b>Команды:</b>\n"
            "/start - главное меню\n"
            "/balance - быстрый просмотр баланса\n"
            "/report - краткий отчёт\n"
            "/help - эта справка\n\n"
            "❌ Текстовые команды отключены для безопасности\n"
            "✅ Используйте кнопки для управления"
        )

        keyboard = self.keyboards.main_menu()
        await message.answer(help_text, reply_markup=keyboard, parse_mode="HTML")

    async def _handle_balance(self, message: Message):
        """Обработчик команды /balance"""
        if not self.orchestrator:
            await message.answer("⚠️ Система не инициализирована")
            return

        balance = self.orchestrator.earned_today
        total = getattr(self.orchestrator, 'total_earned', 0)

        text = (
            f"💰 <b>Баланс</b>\n\n"
            f"Сегодня: <b>{balance:.2f}₽</b>\n"
            f"Всего: <b>{total:.2f}₽</b>\n\n"
            f"Доступно для вывода: <b>{balance:.2f}₽</b>"
        )

        keyboard = self.keyboards.balance_menu()
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def _handle_report(self, message: Message):
        """Обработчик команды /report"""
        if not self.orchestrator:
            await message.answer("⚠️ Система не инициализирована")
            return

        # Получение статистики
        agents_count = len(getattr(self.orchestrator, 'agents', []))
        tasks_done = getattr(self.orchestrator, 'tasks_completed', 0)
        earned = self.orchestrator.earned_today

        text = (
            f"📊 <b>Краткий отчёт</b>\n\n"
            f"🤖 Активных агентов: <b>{agents_count}</b>\n"
            f"✅ Выполнено заданий: <b>{tasks_done}</b>\n"
            f"💰 Заработано сегодня: <b>{earned:.2f}₽</b>\n\n"
            f"Для подробной статистики используйте кнопку '📊 Статистика'"
        )

        keyboard = self.keyboards.main_menu()
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def start(self):
        """Запуск бота"""
        if not self.bot or not self.dp:
            logger.warning("⚠️ Telegram Bot не настроен, пропускаем запуск")
            return

        try:
            logger.info("🤖 Запуск Telegram Bot polling...")

            # Удалить pending updates перед запуском
            await self.bot.delete_webhook(drop_pending_updates=True)

            # Запуск polling в отдельной задаче
            asyncio.create_task(self.dp.start_polling(self.bot, skip_updates=True))

            logger.info("✅ Telegram Bot запущен в режиме polling")
            logger.info("📱 Откройте бота в Telegram и отправьте /start")

            # Отправить уведомление админу о запуске
            await self.send_notification(
                "🚀 <b>AI Earning System v6.6 запущен!</b>\n\n"
                "✅ Все системы работают\n"
                "💰 Готов к заработку\n\n"
                "Отправьте /start для начала работы"
            )
        except Exception as e:
            logger.error(f"❌ Ошибка запуска Telegram Bot: {e}")

    async def send_notification(self, message: str):
        """Отправить уведомление админу"""
        if not self.bot:
            logger.info(f"📢 [Уведомление]: {message}")
            return

        try:
            admin_id = os.getenv('TELEGRAM_ADMIN_ID')
            if admin_id:
                await self.bot.send_message(int(admin_id), message, parse_mode="HTML")
                logger.info("✅ Уведомление отправлено админу")
            else:
                logger.info(f"📢 [Уведомление]: {message}")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")

    async def shutdown(self):
        """Остановка бота"""
        if self.bot:
            try:
                await self.bot.session.close()
                logger.info("✅ Telegram Bot остановлен")
            except Exception as e:
                logger.error(f"❌ Ошибка остановки бота: {e}")