#!/usr/bin/env python3
import asyncio
import logging
import time
import signal
import sys
from pathlib import Path

from core.platform_manager import PlatformManager
from core.task_analyzer import TaskAnalyzer
from core.executor import Executor
from core.payment_handler import PaymentHandler
from crypto.wallet_manager import CryptoWalletManager
from crypto.p2p_connector import P2PConnector
from crypto.tx_handler import TransactionHandler
from telegram.bot_controller import TelegramBotController
from telegram.notification import NotificationService
from ai.content_generator import ContentGenerator
from ai.uniqueness_checker import UniquenessChecker
from automation.browser_controller import BrowserController
from analytics.income_tracker import IncomeTracker

Path('logs').mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/agent.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class EarningAgent:
    """Главный класс автономного агента"""
    
    def __init__(self):
        logger.info("🚀 Инициализация AI Earning Agent...")
        
        self.platform_manager = PlatformManager()
        self.task_analyzer = TaskAnalyzer()
        self.executor = Executor()
        self.payment_handler = PaymentHandler()
        
        self.wallet_manager = CryptoWalletManager()
        self.p2p_connector = P2PConnector()
        self.tx_handler = TransactionHandler()
        
        self.bot_controller = TelegramBotController()
        self.notification_service = NotificationService(self.bot_controller)
        
        self.content_generator = ContentGenerator()
        self.uniqueness_checker = UniquenessChecker()
        self.browser_controller = BrowserController(headless=True)
        self.income_tracker = IncomeTracker()
        
        self._setup_dependencies()
        
        self.running = True
        self.cycle_count = 0
        
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("✅ AI Earning Agent инициализирован")
    
    def _setup_dependencies(self):
        """Установить взаимосвязи между модулями"""
        self.payment_handler.set_dependencies(
            wallet_manager=self.wallet_manager,
            p2p_connector=self.p2p_connector,
            tx_handler=self.tx_handler,
            notification_service=self.notification_service
        )
        
        self.executor.set_dependencies(
            ai_generator=self.content_generator,
            browser_controller=self.browser_controller
        )
        
        self.bot_controller.set_dependencies(
            platform_manager=self.platform_manager,
            payment_handler=self.payment_handler,
            analytics=self.income_tracker
        )
    
    def _signal_handler(self, signum, frame):
        """Обработчик сигналов для graceful shutdown"""
        logger.info("⏹️ Получен сигнал остановки")
        self.running = False
    
    async def startup(self):
        """Запуск системы"""
        logger.info("🔐 Авторизация на платформах...")
        self.platform_manager.login_all()
        
        logger.info("🤖 Запуск Telegram Bot...")
        self.bot_controller.run_bot_async()
        
        await asyncio.sleep(1)
        
        await self.notification_service.notify_startup()
        
        logger.info("✅ Система запущена и готова к работе")
    
    async def main_loop(self):
        """Основной рабочий цикл"""
        logger.info("🔄 Начало основного цикла работы")
        
        while self.running:
            try:
                self.cycle_count += 1
                logger.info(f"\n{'='*60}")
                logger.info(f"🔄 ЦИКЛ #{self.cycle_count}")
                logger.info(f"{'='*60}")
                
                balances = self.platform_manager.get_all_balances()
                logger.info(f"💰 Текущие балансы: {balances}")
                
                for platform, balance in balances.items():
                    result = self.payment_handler.check_and_withdraw(platform, balance)
                    
                    if result.get('status') == 'success':
                        amount_usdt = result.get('amount_usdt', 0)
                        self.income_tracker.log_earning(platform, balance, 'withdrawal')
                
                logger.info("🔍 Сканирование доступных заданий...")
                all_tasks = self.platform_manager.scan_tasks()
                
                logger.info("📊 Анализ и фильтрация заданий...")
                profitable_tasks = self.task_analyzer.filter_tasks(all_tasks, max_tasks=5)
                
                logger.info(f"🎯 Выполнение {len(profitable_tasks)} лучших заданий...")
                for task in profitable_tasks:
                    result = self.executor.execute(task)
                    
                    if result.get('success'):
                        self.income_tracker.log_earning(
                            task.get('platform', 'unknown'),
                            task.get('price', 0),
                            task.get('type', 'unknown')
                        )
                
                logger.info("📈 ML-оптимизация стратегии...")
                recommendations = self.income_tracker.optimize_strategy()
                logger.info(f"💡 Рекомендация: {recommendations.get('recommendation', 'н/д')}")
                
                logger.info(f"✅ Цикл #{self.cycle_count} завершен")
                logger.info(f"⏳ Ожидание 600 секунд до следующего цикла...")
                
                await asyncio.sleep(600)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в главном цикле: {e}", exc_info=True)
                await self.notification_service.notify_error("Main Loop Error", str(e))
                await asyncio.sleep(60)
    
    async def shutdown(self):
        """Остановка системы"""
        logger.info("🛑 Остановка AI Earning Agent...")
        
        self.running = False
        
        await self.notification_service.notify_shutdown()
        
        await asyncio.sleep(1)
        
        if self.bot_controller.bot:
            await self.bot_controller.shutdown()
        
        self.browser_controller.close_browser()
        
        logger.info("✅ AI Earning Agent остановлен")
    
    async def run(self):
        """Запуск агента"""
        try:
            await self.startup()
            await self.main_loop()
        except KeyboardInterrupt:
            logger.info("⌨️ Прервано пользователем")
        except Exception as e:
            logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
        finally:
            await self.shutdown()


def main():
    """Точка входа"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║        🤖  MULTI-PLATFORM AI EARNING AGENT  🤖           ║
    ║                   Крипто-версия v4.0                      ║
    ║                                                           ║
    ║  Автономный агент для монетизации с автоматическим        ║
    ║  выводом в криптовалюту через Telegram Bot                ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    logger.info("="*60)
    logger.info("🚀 Запуск Multi-Platform AI Earning Agent")
    logger.info("="*60)
    
    agent = EarningAgent()
    
    try:
        asyncio.run(agent.run())
    except KeyboardInterrupt:
        logger.info("\n👋 Остановка агента...")
    except Exception as e:
        logger.error(f"❌ Фатальная ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
