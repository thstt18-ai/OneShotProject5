#!/usr/bin/env python3
import asyncio
import logging
import signal
import sys
from pathlib import Path
import threading
from web.api import init_api, run_api
from dashboard.app import init_dashboard, run_dashboard

from core.orchestrator import EarningOrchestrator
from telegram.bot_controller import TelegramBotController

Path('logs').mkdir(exist_ok=True)
Path('data').mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/orchestrator_v6.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class EarningSystemV6:
    """Главный класс системы v6.0"""

    def __init__(self):
        logger.info("🚀 Инициализация AI Earning System v6.6...")

        # Инициализация в правильном порядке с проверкой зависимостей
        try:
            # Создать Orchestrator (НЕ инициализировать еще)
            self.orchestrator = EarningOrchestrator()
            logger.info("✅ Orchestrator создан (требует initialize())")

            # Создать Telegram Bot (НЕ связывать с Orchestrator еще)
            self.telegram_bot = TelegramBotController()
            if self.telegram_bot.bot and self.telegram_bot.dp:
                logger.info("✅ Telegram Bot Controller создан")
            else:
                logger.warning("⚠️ Telegram Bot не настроен. Установите TELEGRAM_BOT_TOKEN в Secrets для включения Telegram управления.")

            # НЕ запускаем Flask API здесь - он будет запущен в startup() ПОСЛЕ initialize()
            self.api_thread = None

            logger.info("✅ AI Earning System v6.6 создан (требует startup())")

        except Exception as e:
            logger.error(f"❌ Критическая ошибка инициализации: {e}", exc_info=True)
            raise

    def start_web_api(self):
        """Запустить Flask API в отдельном потоке"""
        try:
            from web.api import init_api, run_api

            init_api(self.orchestrator)

            def run_flask():
                try:
                    run_api(5000)
                except Exception as e:
                    logger.error(f"❌ Ошибка в Flask потоке: {e}", exc_info=True)

            # Запуск в daemon потоке
            api_thread = threading.Thread(
                target=run_flask,
                daemon=True,
                name="FlaskAPI"
            )
            api_thread.start()
            logger.info("🌐 Flask API запущен на порту 5000")
            self.api_thread = api_thread
        except ImportError as e:
            logger.warning(f"⚠️ Flask не установлен: {e}")
            logger.warning("⚠️ Mini App будет недоступно, но система продолжит работу")
            logger.info("💡 Установите Flask: pip install flask flask-cors")
            self.api_thread = None
        except Exception as e:
            logger.error(f"❌ Ошибка запуска Flask API: {e}", exc_info=True)
            logger.warning("⚠️ Mini App будет недоступно, но система продолжит работу")
            self.api_thread = None

    def _signal_handler(self, signum, frame):
        """Обработчик сигналов"""
        logger.info("⏹️ Получен сигнал остановки")
        self.running = False
        self.orchestrator.stop_system()

    async def startup(self):
        """Запуск системы"""
        logger.info("🔌 Запуск компонентов...")

        # ===== ШАГ 1: Асинхронная инициализация Orchestrator =====
        logger.info("🔧 Инициализация Orchestrator...")
        await self.orchestrator.initialize()
        logger.info("✅ Orchestrator полностью инициализирован")

        # ===== ШАГ 2: Связать Telegram Bot с Orchestrator =====
        if self.telegram_bot.bot and self.telegram_bot.dp:
            self.telegram_bot.set_orchestrator(self.orchestrator)
            logger.info("✅ Telegram Bot связан с Orchestrator и CallbackHandlers инициализирован")
            
            # Запустить Telegram Bot polling
            await self.telegram_bot.start()
            logger.info("✅ Telegram Bot polling запущен")

        # ===== ШАГ 3: Запустить Flask API (ПОСЛЕ инициализации) =====
        logger.info("🌐 Запуск Flask API для Mini App...")
        self.start_web_api()

        # ===== ШАГ 4: Запустить FastAPI Dashboard =====
        logger.info("🌐 Запуск FastAPI Dashboard...")
        init_dashboard(self.orchestrator)

        # Запуск дашборда в отдельном потоке
        dashboard_thread = threading.Thread(
            target=run_dashboard,
            kwargs={'port': 8080},
            daemon=True
        )
        dashboard_thread.start()
        logger.info("✅ FastAPI Dashboard доступен на http://0.0.0.0:8080/dashboard")

        # ===== ШАГ 5: Запустить Earning Orchestrator =====
        logger.info("🎯 Запуск Earning Orchestrator...")

        try:
            await self.orchestrator.run()
        except KeyboardInterrupt:
            logger.info("\n⏹️ Получен сигнал остановки...")
            await self.orchestrator.stop()
            logger.info("✅ Система остановлена корректно")


    async def main_loop(self):
        """Главный цикл"""
        orchestrator_task = asyncio.create_task(self.orchestrator.run())

        try:
            await orchestrator_task
        except asyncio.CancelledError:
            logger.info("⏹️ Цикл остановлен")

    async def shutdown(self):
        """Остановка системы"""
        logger.info("🛑 Остановка AI Earning System v6.0...")

        if hasattr(self, 'telegram_bot') and self.telegram_bot.bot and self.telegram_bot.dp:
            try:
                await self.telegram_bot.send_notification(
                    "🛑 AI Earning System v6.0 остановлен\n\n"
                    f"💰 Заработано сегодня: {self.orchestrator.earned_today:.2f}₽"
                )
                await self.telegram_bot.shutdown()
            except Exception as e:
                logger.error(f"Ошибка при отправке уведомления: {e}")

        logger.info("✅ Система остановлена")

    async def run(self):
        """Запуск системы"""
        try:
            await self.startup()
            await self.main_loop()
        except KeyboardInterrupt:
            logger.info("⌨️ Прервано пользователем")
        except Exception as e:
            logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
        finally:
            await self.shutdown()

def check_dependencies():
    """Проверить критические зависимости"""
    missing = []

    try:
        import flask
    except ImportError:
        missing.append('flask')

    try:
        import flask_cors
    except ImportError:
        missing.append('flask-cors')

    try:
        import aiogram
    except ImportError:
        missing.append('aiogram')

    if missing:
        logger.warning(f"⚠️ Отсутствуют зависимости: {', '.join(missing)}")
        logger.info("📦 Устанавливаю зависимости...")
        import subprocess
        try:
            result = subprocess.run(['pip', 'install'] + missing, check=True, capture_output=True, text=True)
            logger.info("✅ Зависимости установлены")
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Ошибка установки зависимостей: {e.stderr}")
            logger.warning("⚠️ Некоторые функции могут быть недоступны")

def main():
    """Точка входа"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🤖  AI EARNING ORCHESTRATOR v6.0  🤖                 ║
    ║         Telegram Full-Control Edition                     ║
    ║                                                           ║
    ║  Полностью автономная система с кнопочным управлением    ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    # Проверить зависимости
    check_dependencies()

    logger.info("="*60)
    logger.info("🚀 Запуск AI Earning Orchestrator v6.0")
    logger.info("="*60)

    system = EarningSystemV6()

    try:
        asyncio.run(system.run())
    except KeyboardInterrupt:
        logger.info("\n👋 Остановка системы...")
    except Exception as e:
        logger.error(f"❌ Фатальная ошибка: {e}", exc_info=True)
        sys.exit(1)

if __name__ == '__main__':
    main()