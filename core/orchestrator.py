import asyncio
import logging
import json
from datetime import datetime
from typing import Dict, Optional
import yaml

from core.platform_manager import PlatformManager
from core.task_analyzer import TaskAnalyzer
from core.executor import Executor
from core.payment_handler import PaymentHandler
from crypto.wallet_manager import CryptoWalletManager
from ml.optimizer import MLOptimizer
from ml.predictor import IncomePredictor
from analytics.income_tracker import IncomeTracker
from agents.arbitrage_agent import ArbitrageAgent
from agents.reputation_agent import ReputationAgent

logger = logging.getLogger(__name__)

class EarningOrchestrator:
    """Центральный оркестратор системы v6.6 с Dependency Injection"""

    def __init__(self):
        logger.info("🚀 Инициализация Earning Orchestrator v6.6...")

        # Загрузить конфигурацию
        self.load_config()

        # Словарь для всех менеджеров (Dependency Injection)
        self._managers = {}

        # Базовые переменные
        self.is_running = False
        self.mode = 'intelligent'
        self.cycle_count = 0
        self.earned_today = 0.0
        self.tasks_completed = 0
        self.current_mode = 'intelligent'
        self.simulation_mode = True  # По умолчанию симуляция включена

        # Флаг инициализации
        self._initialized = False

        logger.info("✅ Earning Orchestrator создан (требует вызова initialize())")

    async def initialize(self):
        """
        Асинхронная инициализация всех компонентов с правильным порядком зависимостей

        Порядок инициализации:
        1. Базовые модули (без зависимостей)
        2. Модули с зависимостями от базовых
        3. Агенты (зависят от модулей)
        4. Task Queue и Workers (зависят от агентов)
        """
        if self._initialized:
            logger.warning("⚠️ Orchestrator уже инициализирован")
            return

        logger.info("🔧 Начало асинхронной инициализации компонентов...")

        try:
            # ===== ШАГ 1: Базовые модули (без зависимостей) =====
            logger.info("📦 Шаг 1/6: Инициализация базовых модулей...")

            self._managers['platform_manager'] = PlatformManager()
            self.platform_manager = self._managers['platform_manager']

            self._managers['task_analyzer'] = TaskAnalyzer()
            self.task_analyzer = self._managers['task_analyzer']

            self._managers['executor'] = Executor()
            self.executor = self._managers['executor']

            self._managers['wallet_manager'] = CryptoWalletManager()
            self.wallet_manager = self._managers['wallet_manager']

            self._managers['ml_optimizer'] = MLOptimizer()
            self.ml_optimizer = self._managers['ml_optimizer']

            self._managers['income_predictor'] = IncomePredictor()
            self.income_predictor = self._managers['income_predictor']

            self._managers['income_tracker'] = IncomeTracker()
            self.income_tracker = self._managers['income_tracker']

            logger.info("✅ Базовые модули инициализированы")

            # ===== ШАГ 2: Модули с зависимостями =====
            logger.info("🔗 Шаг 2/6: Инициализация зависимых модулей...")

            self._managers['payment_handler'] = PaymentHandler()
            self.payment_handler = self._managers['payment_handler']

            # Настроить зависимости payment_handler
            self.payment_handler.set_dependencies(
                wallet_manager=self.wallet_manager,
                p2p_connector=None,
                tx_handler=None,
                notification_service=None
            )

            logger.info("✅ Зависимые модули инициализированы")

            # ===== ШАГ 3: AI и Content Generator =====
            logger.info("🧠 Шаг 3/6: Инициализация AI модулей...")

            from ai.content_generator import ContentGenerator
            self._managers['content_generator'] = ContentGenerator()
            self.content_generator = self._managers['content_generator']

            logger.info("✅ AI модули инициализированы")

            # ===== ШАГ 4: Агенты (зависят от модулей и AI) =====
            logger.info("🤖 Шаг 4/6: Инициализация агентов...")

            # Arbitrage Agent
            self._managers['arbitrage_agent'] = ArbitrageAgent(
                platform_manager=self.platform_manager,
                task_analyzer=self.task_analyzer,
                executor=self.executor,
                content_generator=self.content_generator
            )
            self.arbitrage_agent = self._managers['arbitrage_agent']
            self.arbitrage_agent.enable()

            # Product Factory Agent
            from agents.product_factory_agent import ProductFactoryAgent
            self._managers['product_factory_agent'] = ProductFactoryAgent(
                content_generator=self.content_generator
            )
            self.product_factory_agent = self._managers['product_factory_agent']
            self.product_factory_agent.enable()

            # Reputation Agent
            self._managers['reputation_agent'] = ReputationAgent(
                content_generator=self.content_generator
            )
            self.reputation_agent = self._managers['reputation_agent']
            self.reputation_agent.enable()

            logger.info("✅ Агенты инициализированы")

            # ===== ШАГ 5: Вспомогательные модули =====
            logger.info("⚙️ Шаг 5/6: Инициализация вспомогательных модулей...")

            # Account Factory
            from agents.account_factory import AccountFactory
            from automation.proxy_manager import ProxyManager
            from automation.fingerprint_manager import FingerprintManager
            from automation.browser_controller import BrowserController
            import os

            captcha_api_key = os.getenv('TWOCAPTCHA_API_KEY', '')
            self._managers['account_factory'] = AccountFactory(captcha_api_key=captcha_api_key)
            self.account_factory = self._managers['account_factory']

            # Связать Account Factory с модулями
            proxy_manager = ProxyManager()
            fingerprint_manager = FingerprintManager()
            browser_controller = BrowserController(use_stealth=True)

            self.account_factory.set_dependencies(
                proxy_manager=proxy_manager,
                fingerprint_manager=fingerprint_manager,
                browser_controller=browser_controller
            )

            # Pricing Tracker & Platform Switcher
            from ml.pricing_tracker import PricingTracker
            from core.platform_switcher import PlatformSwitcher

            self._managers['pricing_tracker'] = PricingTracker(
                platform_manager=self.platform_manager,
                task_analyzer=self.task_analyzer
            )
            self.pricing_tracker = self._managers['pricing_tracker']

            self._managers['platform_switcher'] = PlatformSwitcher(
                pricing_tracker=self.pricing_tracker,
                orchestrator=self
            )
            self.platform_switcher = self._managers['platform_switcher']

            # Safety Monitor
            from core.safety_monitor import SafetyMonitor

            self._managers['safety_monitor'] = SafetyMonitor(
                orchestrator=self,
                telegram_bot=None  # Будет установлен позже
            )
            self.safety_monitor = self._managers['safety_monitor']

            logger.info("✅ Вспомогательные модули инициализированы")

            # ===== ШАГ 6: Task Queue и Workers =====
            logger.info("📋 Шаг 6/6: Инициализация Task Queue...")

            queue_config = self.settings.get('task_queue', {})
            self.task_queue_enabled = queue_config.get('enable_queue', False)

            if self.task_queue_enabled:
                from core.task_queue import TaskQueue, Worker

                self._managers['task_queue'] = TaskQueue(
                    redis_url=queue_config.get('redis_url', 'redis://localhost:6379'),
                    task_timeout=queue_config.get('task_timeout', 300)
                )
                self.task_queue = self._managers['task_queue']

                # Регистрация обработчиков задач
                task_handlers = {
                    'product_generation': self.product_factory_agent._execute_product_generation,
                    'arbitrage_execution': self.arbitrage_agent._execute_arbitrage_task
                }

                # Создание воркеров
                max_workers = queue_config.get('max_workers', 3)
                self.workers = []

                for i in range(max_workers):
                    worker = Worker(
                        worker_id=f"worker_{i+1}",
                        task_queue=self.task_queue,
                        task_handlers=task_handlers,
                        max_workers=max_workers
                    )
                    self.workers.append(worker)

                # Подключить очереди к агентам
                self.product_factory_agent.set_task_queue(self.task_queue)
                self.arbitrage_agent.set_task_queue(self.task_queue)

                logger.info(f"✅ TaskQueue инициализирована с {max_workers} воркерами")
            else:
                self.task_queue = None
                self.workers = []
                logger.info("⚠️ TaskQueue отключена")

            # Установить флаг инициализации
            self._initialized = True

            logger.info("✅ Earning Orchestrator v6.6 полностью инициализирован!")
            logger.info(f"📊 Инициализировано компонентов: {len(self._managers)}")

        except Exception as e:
            logger.error(f"❌ Критическая ошибка при инициализации: {e}", exc_info=True)
            self._initialized = False
            raise

    def load_config(self):
        """Загрузка конфигурации с fallback на defaults"""
        default_settings = {
            'daily_target_rub': 3000,
            'mode': 'intelligent',
            'cycle_delay_seconds': 600,
            'max_tasks_per_cycle': 5,
            'enable_auto_withdraw': True
        }

        try:
            with open('config/settings.json', 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
                logger.info("✅ Конфигурация загружена из config/settings.json")
        except FileNotFoundError:
            logger.warning("⚠️ config/settings.json не найден, используются defaults")
            self.settings = default_settings
        except json.JSONDecodeError as e:
            logger.error(f"❌ Ошибка парсинга config/settings.json: {e}, используются defaults")
            self.settings = default_settings
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при загрузке конфига: {e}, используются defaults")
            self.settings = default_settings


    def set_mode(self, mode: str):
        """Установить режим работы"""
        if mode in ['intelligent', 'schedule', 'emergency']:
            self.mode = mode
            logger.info(f"🔧 Режим изменен на: {mode}")
        else:
            logger.warning(f"⚠️ Неизвестный режим: {mode}")

    def get_mode(self) -> str:
        """Получить текущий режим"""
        return self.mode

    def get_all_balances(self) -> Dict[str, float]:
        """Получить балансы всех платформ"""
        return self.platform_manager.get_all_balances()

    def start_system(self):
        """Запустить систему"""
        self.is_running = True
        logger.info("✅ Система запущена")

    def stop_system(self):
        """Остановить систему"""
        self.is_running = False
        logger.info("🛑 Система остановлена")

    def get_status(self) -> Dict:
        """Получить статус системы"""
        status = {
            'is_running': self.is_running,
            'mode': self.mode,
            'cycle_count': self.cycle_count,
            'earned_today': self.earned_today,
            'daily_target': self.settings.get('daily_target_rub', 3000),
            'simulation_mode': self.simulation_mode # Добавлен статус симуляции
        }

        # Добавить статус очереди
        if self.task_queue_enabled and self.task_queue:
            status['task_queue'] = self.get_queue_status()

        return status

    def get_queue_status(self) -> Dict:
        """Получить статус очереди задач"""
        if not self.task_queue:
            return {'enabled': False}

        queue_stats = self.task_queue.get_stats()

        # Статус воркеров
        workers_status = []
        for worker in self.workers:
            workers_status.append(worker.get_status())

        return {
            'enabled': True,
            'stats': queue_stats,
            'workers': workers_status
        }

    async def main_cycle(self):
        """Основной рабочий цикл"""
        # Запустить воркеры
        worker_tasks = []
        if self.task_queue_enabled and self.workers:
            for worker in self.workers:
                try:
                    task = asyncio.create_task(worker.start())
                    worker_tasks.append(task)
                except Exception as e:
                    logger.error(f"❌ Ошибка запуска воркера {worker.worker_id}: {e}", exc_info=True)
            if worker_tasks:
                logger.info(f"✅ Запущено {len(worker_tasks)} воркеров")
            else:
                logger.warning("⚠️ Воркеры не запущены")

        # Запустить SafetyMonitor loop
        safety_task = None
        if hasattr(self, 'safety_monitor'):
            try:
                safety_task = asyncio.create_task(self.safety_monitor.monitor_loop())
                logger.info("✅ SafetyMonitor запущен")
            except Exception as e:
                logger.error(f"❌ Ошибка запуска SafetyMonitor: {e}")

        while self.is_running:
            try:
                self.cycle_count += 1
                logger.info(f"\n{'='*60}")
                logger.info(f"🔄 ЦИКЛ #{self.cycle_count} | Режим: {self.mode} | Симуляция: {self.simulation_mode}")
                logger.info(f"{'='*60}")

                if self.mode == 'intelligent' and not self.ml_optimizer.should_work_now():
                    logger.info("🛑 Smart Pause активирована")
                    await asyncio.sleep(300)
                    continue

                balances = self.platform_manager.get_all_balances()
                logger.info(f"💰 Балансы: {balances}")

                all_tasks = self.platform_manager.scan_tasks()
                logger.info(f"📊 Найдено заданий: {len(all_tasks)}")

                profitable_tasks = self.task_analyzer.filter_tasks(all_tasks, max_tasks=5)
                logger.info(f"🎯 Отобрано {len(profitable_tasks)} лучших заданий")

                for task in profitable_tasks:
                    try:
                        # Проверка режима симуляции
                        if self.simulation_mode:
                            result = {'success': True, 'message': 'Симуляция выполнения задания'}
                            logger.info(f"🚀 Симуляция выполнения задания: {task.get('id')}")
                        else:
                            result = await self.executor.execute(task)

                        if result.get('success'):
                            amount = task.get('price', 0)
                            self.earned_today += amount
                            self.tasks_completed += 1

                            # Отправить задание и обновить баланс
                            task_id = task.get('id', 'unknown')
                            if not self.simulation_mode:
                                self.platform_manager.submit_task(task_id, result)

                            self.income_tracker.log_earning(
                                task['platform'],
                                amount,
                                task.get('type', 'unknown')
                            )

                            self.income_predictor.add_earning_record(
                                task['platform'],
                                amount,
                                datetime.now().hour
                            )
                    except Exception as e:
                        logger.error(f"❌ Ошибка выполнения задания {task.get('id')}: {e}")

                # Арбитражное сканирование (каждый 3-й цикл)
                if self.arbitrage_agent.enabled and self.cycle_count % 3 == 0:
                    logger.info("🔍 Запуск арбитражного сканирования...")
                    arbitrage_opportunities = await self.arbitrage_agent.scan_for_duplicates()

                    for opportunity in arbitrage_opportunities[:self.arbitrage_agent.max_active_chains]:
                        # Проверка режима симуляции для арбитража
                        if self.simulation_mode:
                            arb_result = {'success': True, 'earnings': opportunity.get('potential_profit', 0) * 0.5, 'message': 'Симуляция арбитража'}
                            logger.info(f"🚀 Симуляция арбитража: {opportunity.get('id')}")
                        else:
                            arb_result = await self.arbitrage_agent.execute_arbitrage(opportunity)

                        if arb_result.get('success'):
                            self.earned_today += arb_result.get('earnings', 0)
                            self.tasks_completed += 1 # Считаем арбитраж как выполненное задание
                            logger.info(f"💰 Арбитраж: +{arb_result.get('earnings', 0)}₽")

                # Проверка балансов и автовывод
                balances = self.platform_manager.get_all_balances()
                for platform, balance in balances.items():
                    if balance > 0:
                        # Проверка режима симуляции для вывода
                        if self.simulation_mode:
                            logger.info(f"🚀 Симуляция вывода {balance}₽ с {platform}")
                        else:
                            withdrawal_result = self.payment_handler.check_and_withdraw(platform, balance)
                            if withdrawal_result.get('status') == 'success':
                                # Обнулить баланс на платформе
                                self.platform_manager.withdraw_funds(platform, balance)
                                logger.info(f"💸 Выведено {balance}₽ с {platform}")

                # Управление репутацией
                if self.reputation_agent.enabled:
                    if self.simulation_mode:
                        logger.info("🚀 Симуляция управления репутацией")
                    else:
                        await self.reputation_agent.run_cycle()

                # Product Factory - анализ трендов и создание продуктов (каждый 20-й цикл)
                if self.product_factory_agent.enabled and self.cycle_count % 20 == 0:
                    logger.info("🏭 Product Factory: анализ трендов...")
                    if self.simulation_mode:
                        logger.info("🚀 Симуляция анализа трендов")
                        trends = [{'keyword': 'Симуляция товара', 'source': 'sim'}]
                    else:
                        trends = await self.product_factory_agent.analyze_trends()

                    if len(self.product_factory_agent.active_products) < self.product_factory_agent.max_active_products:
                        logger.info("🏭 Product Factory: создание нового продукта...")
                        if trends:
                            best_trend = trends[0]
                            if self.simulation_mode:
                                product_result = {'success': True, 'product': {'id': 'sim_prod_1', 'title': f"Симуляция: {best_trend['keyword']}"}}
                                logger.info(f"🚀 Симуляция создания продукта: {product_result['product']['title']}")
                            else:
                                product_result = await self.product_factory_agent.create_product(
                                    product_type='excel',
                                    title=f"Шаблон: {best_trend['keyword']}"
                                )

                            if product_result.get('success'):
                                product = product_result['product']
                                logger.info(f"✅ Продукт создан: {product['title']}")

                                if self.simulation_mode:
                                    publish_result = {'success': True, 'message': 'Симуляция публикации'}
                                    logger.info(f"🚀 Симуляция публикации продукта")
                                else:
                                    publish_result = await self.product_factory_agent.publish_product(product['id'])

                                if publish_result.get('success'):
                                    logger.info(f"📤 Продукт опубликован на маркетплейсе")

                # Обновление метрик доходности (каждый 10-й цикл)
                if self.cycle_count % 10 == 0:
                    if not self.simulation_mode:
                        await self.pricing_tracker.collect_all_metrics()
                        self.pricing_tracker.build_heatmap()

                        # Проверка возможности переключения
                        if self.platform_switcher.auto_switching_enabled:
                            opportunity = self.platform_switcher.analyze_switching_opportunity()
                            if opportunity:
                                logger.info(f"🔄 Обнаружена возможность переключения: {opportunity['to_platform']}")
                    else:
                        logger.info("🚀 Симуляция обновления метрик доходности")

                logger.info(f"✅ Цикл #{self.cycle_count} завершен")
                logger.info(f"💰 Заработано сегодня: {self.earned_today:.2f}₽")
                logger.info(f"📈 Всего выполнено задач: {self.tasks_completed}")

                delay = self.settings.get('cycle_delay_seconds', 600)
                await asyncio.sleep(delay)

            except Exception as e:
                logger.error(f"❌ Ошибка в цикле: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def health_check(self):
        """Проверка здоровья всех компонентов системы"""
        max_retries = 3
        retry_delay = 5

        while self.is_running:
            try:
                await asyncio.sleep(30)  # Проверка каждые 30 секунд

                # Проверка PlatformManager
                if self.platform_manager:
                    try:
                        balances = self.platform_manager.get_all_balances()
                        logger.debug(f"✅ Health check: PlatformManager OK (balances: {len(balances)})")
                    except Exception as e:
                        logger.error(f"⚠️ Health check: PlatformManager failed - {e}")
                        for attempt in range(max_retries):
                            await asyncio.sleep(retry_delay * (2 ** attempt))
                            try:
                                self.platform_manager = PlatformManager()
                                logger.info(f"✅ PlatformManager переинициализирован (попытка {attempt+1})")
                                break
                            except Exception as retry_error:
                                if attempt == max_retries - 1:
                                    logger.error(f"❌ PlatformManager не удалось восстановить после {max_retries} попыток")

                # Проверка других компонентов можно добавить аналогично

            except Exception as e:
                logger.error(f"❌ Ошибка в health_check: {e}", exc_info=True)

    async def run(self):
        """Запуск оркестратора"""
        logger.info("🚀 Запуск Earning Orchestrator v6.6")

        # Проверка инициализации
        if not self._initialized:
            logger.error("❌ Orchestrator не инициализирован! Вызовите await orchestrator.initialize() перед run()")
            raise RuntimeError("Orchestrator must be initialized before run(). Call await initialize() first.")

        self.start_system()

        # Запуск health check в фоне
        health_check_task = asyncio.create_task(self.health_check())

        try:
            await self.main_cycle()
        except KeyboardInterrupt:
            logger.info("⌨️ Прервано пользователем")
        except Exception as e:
            logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
        finally:
            health_check_task.cancel()
            self.stop_system()