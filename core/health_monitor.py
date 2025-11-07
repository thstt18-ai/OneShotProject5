"""
Real-time Health Monitoring & Alerting System
Мониторинг метрик и отправка уведомлений в Telegram
"""
import asyncio
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Callable, Deque
from prometheus_client import Counter, Gauge, Histogram, generate_latest, REGISTRY

logger = logging.getLogger(__name__)


class AlertLevel(str, Enum):
    """Уровни алертов"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class HealthMetrics:
    """Метрики здоровья системы"""
    timestamp: float = field(default_factory=time.time)
    
    # Метрики задач
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    success_rate: float = 0.0
    
    # Метрики производительности
    avg_task_duration: float = 0.0
    queue_delay: float = 0.0
    queue_size: int = 0
    
    # Метрики аккаунтов
    total_accounts: int = 0
    banned_accounts: int = 0
    ban_rate: float = 0.0
    
    # Метрики дохода
    total_earnings: float = 0.0
    earnings_per_hour: float = 0.0
    withdrawal_errors: int = 0
    
    # Системные метрики
    uptime: float = 0.0
    error_count: int = 0
    
    def to_dict(self) -> Dict:
        return {
            'timestamp': self.timestamp,
            'total_tasks': self.total_tasks,
            'completed_tasks': self.completed_tasks,
            'failed_tasks': self.failed_tasks,
            'success_rate': round(self.success_rate, 2),
            'avg_task_duration': round(self.avg_task_duration, 2),
            'queue_delay': round(self.queue_delay, 2),
            'queue_size': self.queue_size,
            'total_accounts': self.total_accounts,
            'banned_accounts': self.banned_accounts,
            'ban_rate': round(self.ban_rate, 2),
            'total_earnings': round(self.total_earnings, 2),
            'earnings_per_hour': round(self.earnings_per_hour, 2),
            'withdrawal_errors': self.withdrawal_errors,
            'uptime': round(self.uptime, 2),
            'error_count': self.error_count
        }


@dataclass
class Alert:
    """Модель алерта"""
    timestamp: float
    level: AlertLevel
    title: str
    message: str
    metrics: Optional[Dict] = None
    
    def to_telegram_message(self) -> str:
        """Форматирование для Telegram"""
        emoji = {
            AlertLevel.INFO: "ℹ️",
            AlertLevel.WARNING: "⚠️",
            AlertLevel.CRITICAL: "🚨"
        }
        
        msg = f"{emoji[self.level]} **{self.title}**\n\n"
        msg += f"{self.message}\n\n"
        
        if self.metrics:
            msg += "📊 **Метрики:**\n"
            for key, value in self.metrics.items():
                msg += f"• {key}: {value}\n"
        
        msg += f"\n🕐 {datetime.fromtimestamp(self.timestamp).strftime('%H:%M:%S')}"
        
        return msg


class PrometheusMetrics:
    """Prometheus метрики для экспорта"""
    
    def __init__(self):
        # Счетчики
        self.tasks_total = Counter(
            'earning_tasks_total',
            'Total number of tasks',
            ['platform', 'status']
        )
        
        self.earnings_total = Counter(
            'earning_total_rub',
            'Total earnings in RUB',
            ['platform']
        )
        
        self.bans_total = Counter(
            'account_bans_total',
            'Total account bans',
            ['platform']
        )
        
        # Гаджи
        self.queue_size = Gauge(
            'earning_queue_size',
            'Current queue size'
        )
        
        self.success_rate = Gauge(
            'earning_success_rate',
            'Task success rate (0-1)'
        )
        
        self.uptime_seconds = Gauge(
            'earning_uptime_seconds',
            'System uptime in seconds'
        )
        
        # Гистограммы
        self.task_duration = Histogram(
            'earning_task_duration_seconds',
            'Task execution duration',
            ['platform', 'task_type']
        )
        
        logger.info("✅ Prometheus metrics initialized")
    
    def update_from_health_metrics(self, metrics: HealthMetrics) -> None:
        """Обновить из HealthMetrics"""
        self.queue_size.set(metrics.queue_size)
        self.success_rate.set(metrics.success_rate)
        self.uptime_seconds.set(metrics.uptime)


class HealthMonitor:
    """
    Монитор здоровья системы
    Собирает метрики, определяет проблемы, отправляет алерты
    """
    
    def __init__(
        self,
        alert_callback: Optional[Callable] = None,
        monitoring_interval: int = 5,  # секунды
        demo_mode: bool = True
    ):
        """
        Args:
            alert_callback: Функция для отправки алертов (async)
            monitoring_interval: Интервал сбора метрик
            demo_mode: Демо режим
        """
        self.alert_callback = alert_callback
        self.monitoring_interval = monitoring_interval
        self.demo_mode = demo_mode
        
        # Prometheus метрики
        self.prometheus = PrometheusMetrics()
        
        # История метрик (последние 100 записей)
        self.metrics_history: Deque[HealthMetrics] = deque(maxlen=100)
        
        # Текущие метрики
        self.current_metrics = HealthMetrics()
        
        # Пороги для алертов
        self.thresholds = {
            'success_rate_warning': 0.70,
            'success_rate_critical': 0.50,
            'queue_delay_warning': 300,  # 5 минут
            'queue_delay_critical': 600,  # 10 минут
            'ban_rate_warning': 0.10,
            'ban_rate_critical': 0.20
        }
        
        # Флаги активных алертов (для предотвращения спама)
        self.active_alerts: Dict[str, float] = {}
        self.alert_cooldown = 600  # 10 минут между повторными алертами
        
        # Время старта
        self.start_time = time.time()
        
        # Задачи
        self._monitor_task: Optional[asyncio.Task] = None
        
        logger.info(f"✅ Health Monitor initialized (demo_mode={demo_mode})")
    
    def update_metrics(
        self,
        total_tasks: Optional[int] = None,
        completed_tasks: Optional[int] = None,
        failed_tasks: Optional[int] = None,
        queue_size: Optional[int] = None,
        queue_delay: Optional[float] = None,
        banned_accounts: Optional[int] = None,
        total_accounts: Optional[int] = None,
        total_earnings: Optional[float] = None,
        withdrawal_errors: Optional[int] = None
    ) -> None:
        """Обновить метрики"""
        if total_tasks is not None:
            self.current_metrics.total_tasks = total_tasks
        if completed_tasks is not None:
            self.current_metrics.completed_tasks = completed_tasks
        if failed_tasks is not None:
            self.current_metrics.failed_tasks = failed_tasks
        if queue_size is not None:
            self.current_metrics.queue_size = queue_size
        if queue_delay is not None:
            self.current_metrics.queue_delay = queue_delay
        if banned_accounts is not None:
            self.current_metrics.banned_accounts = banned_accounts
        if total_accounts is not None:
            self.current_metrics.total_accounts = total_accounts
        if total_earnings is not None:
            self.current_metrics.total_earnings = total_earnings
        if withdrawal_errors is not None:
            self.current_metrics.withdrawal_errors = withdrawal_errors
        
        # Вычисляемые метрики
        self._calculate_derived_metrics()
        
        # Обновить Prometheus
        self.prometheus.update_from_health_metrics(self.current_metrics)
    
    def _calculate_derived_metrics(self) -> None:
        """Вычислить производные метрики"""
        # Success rate
        total = self.current_metrics.completed_tasks + self.current_metrics.failed_tasks
        if total > 0:
            self.current_metrics.success_rate = self.current_metrics.completed_tasks / total
        
        # Ban rate
        if self.current_metrics.total_accounts > 0:
            self.current_metrics.ban_rate = self.current_metrics.banned_accounts / self.current_metrics.total_accounts
        
        # Uptime
        self.current_metrics.uptime = time.time() - self.start_time
        
        # Earnings per hour
        hours = self.current_metrics.uptime / 3600
        if hours > 0:
            self.current_metrics.earnings_per_hour = self.current_metrics.total_earnings / hours
        
        # Timestamp
        self.current_metrics.timestamp = time.time()
    
    async def _check_and_alert(self) -> None:
        """Проверить метрики и отправить алерты если нужно"""
        alerts = []
        
        # Проверка success rate
        if self.current_metrics.success_rate < self.thresholds['success_rate_critical']:
            if not self._is_alert_active('success_rate_critical'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.CRITICAL,
                    title="Критически низкий success rate",
                    message=f"Success rate упал до {self.current_metrics.success_rate:.1%}. Проверьте логи на ошибки!",
                    metrics={
                        'success_rate': f"{self.current_metrics.success_rate:.1%}",
                        'failed_tasks': self.current_metrics.failed_tasks
                    }
                ))
                self._mark_alert_active('success_rate_critical')
        
        elif self.current_metrics.success_rate < self.thresholds['success_rate_warning']:
            if not self._is_alert_active('success_rate_warning'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.WARNING,
                    title="Низкий success rate",
                    message=f"Success rate: {self.current_metrics.success_rate:.1%}",
                    metrics={'success_rate': f"{self.current_metrics.success_rate:.1%}"}
                ))
                self._mark_alert_active('success_rate_warning')
        
        # Проверка queue delay
        if self.current_metrics.queue_delay > self.thresholds['queue_delay_critical']:
            if not self._is_alert_active('queue_delay_critical'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.CRITICAL,
                    title="Критическая задержка очереди",
                    message=f"Задержка очереди: {self.current_metrics.queue_delay:.0f}с. Система перегружена!",
                    metrics={
                        'queue_delay': f"{self.current_metrics.queue_delay:.0f}s",
                        'queue_size': self.current_metrics.queue_size
                    }
                ))
                self._mark_alert_active('queue_delay_critical')
        
        elif self.current_metrics.queue_delay > self.thresholds['queue_delay_warning']:
            if not self._is_alert_active('queue_delay_warning'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.WARNING,
                    title="Высокая задержка очереди",
                    message=f"Задержка очереди: {self.current_metrics.queue_delay:.0f}с",
                    metrics={'queue_delay': f"{self.current_metrics.queue_delay:.0f}s"}
                ))
                self._mark_alert_active('queue_delay_warning')
        
        # Проверка ban rate
        if self.current_metrics.ban_rate > self.thresholds['ban_rate_critical']:
            if not self._is_alert_active('ban_rate_critical'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.CRITICAL,
                    title="Массовые баны аккаунтов!",
                    message=f"Ban rate: {self.current_metrics.ban_rate:.1%}. Anti-detection не работает!",
                    metrics={
                        'ban_rate': f"{self.current_metrics.ban_rate:.1%}",
                        'banned_accounts': self.current_metrics.banned_accounts
                    }
                ))
                self._mark_alert_active('ban_rate_critical')
        
        # Проверка ошибок вывода
        if self.current_metrics.withdrawal_errors > 0:
            if not self._is_alert_active('withdrawal_errors'):
                alerts.append(Alert(
                    timestamp=time.time(),
                    level=AlertLevel.CRITICAL,
                    title="Ошибка вывода средств!",
                    message=f"Обнаружено {self.current_metrics.withdrawal_errors} ошибок вывода. Проверьте кошельки!",
                    metrics={'withdrawal_errors': self.current_metrics.withdrawal_errors}
                ))
                self._mark_alert_active('withdrawal_errors')
        
        # Отправка алертов
        if alerts and self.alert_callback:
            for alert in alerts:
                try:
                    await self.alert_callback(alert)
                    logger.info(f"📨 Alert sent: {alert.title}")
                except Exception as e:
                    logger.error(f"❌ Failed to send alert: {e}")
    
    def _is_alert_active(self, alert_id: str) -> bool:
        """Проверка активности алерта (cooldown)"""
        if alert_id not in self.active_alerts:
            return False
        
        last_time = self.active_alerts[alert_id]
        return (time.time() - last_time) < self.alert_cooldown
    
    def _mark_alert_active(self, alert_id: str) -> None:
        """Пометить алерт как активный"""
        self.active_alerts[alert_id] = time.time()
    
    async def start_monitoring(self) -> None:
        """Запустить мониторинг"""
        logger.info(f"🔍 Health monitoring started (interval={self.monitoring_interval}s)")
        
        while True:
            try:
                # Обновить вычисляемые метрики
                self._calculate_derived_metrics()
                
                # Сохранить в историю
                self.metrics_history.append(HealthMetrics(**self.current_metrics.__dict__))
                
                # Проверить и отправить алерты
                await self._check_and_alert()
                
                # Ждать следующего цикла
                await asyncio.sleep(self.monitoring_interval)
            
            except asyncio.CancelledError:
                logger.info("🛑 Health monitoring stopped")
                break
            except Exception as e:
                logger.error(f"❌ Monitoring error: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    def get_current_metrics(self) -> Dict:
        """Получить текущие метрики"""
        return self.current_metrics.to_dict()
    
    def get_dashboard_text(self) -> str:
        """Текст для Telegram dashboard"""
        m = self.current_metrics
        
        # Emoji индикаторы
        success_emoji = "✅" if m.success_rate >= 0.8 else "⚠️" if m.success_rate >= 0.6 else "🚨"
        ban_emoji = "✅" if m.ban_rate < 0.1 else "⚠️" if m.ban_rate < 0.2 else "🚨"
        
        text = f"""📟 **Мониторинг Системы**

⏱ **Производительность**
{success_emoji} Success Rate: {m.success_rate:.1%}
📊 Выполнено: {m.completed_tasks}/{m.total_tasks}
❌ Провалено: {m.failed_tasks}
⏳ Задержка очереди: {m.queue_delay:.0f}s
📦 Размер очереди: {m.queue_size}

👥 **Аккаунты**
{ban_emoji} Ban Rate: {m.ban_rate:.1%}
🔒 Забанено: {m.banned_accounts}/{m.total_accounts}

💰 **Доход**
💵 Всего: {m.total_earnings:.2f}₽
⏰ В час: {m.earnings_per_hour:.2f}₽/ч
⚠️ Ошибки вывода: {m.withdrawal_errors}

🖥 **Система**
⏰ Uptime: {m.uptime/3600:.1f}ч
⚡ Ошибки: {m.error_count}

Обновлено: {datetime.fromtimestamp(m.timestamp).strftime('%H:%M:%S')}
"""
        return text
    
    def export_prometheus_metrics(self) -> bytes:
        """Экспорт метрик для Prometheus"""
        return generate_latest(REGISTRY)
    
    async def check_all(self, orchestrator) -> Dict[str, bool]:
        """
        Полная проверка всех компонентов системы
        
        Args:
            orchestrator: EarningOrchestrator instance
        
        Returns:
            Dict с результатами проверки каждого компонента
        """
        results = {}
        errors = []
        
        logger.info("🔍 Запуск полной проверки компонентов...")
        
        # 1. Проверка PlatformManager
        try:
            if hasattr(orchestrator, 'platform_manager') and orchestrator.platform_manager:
                balances = orchestrator.platform_manager.get_all_balances()
                results['platform_manager'] = True
                logger.info(f"✅ PlatformManager OK (balances: {len(balances)})")
            else:
                results['platform_manager'] = False
                errors.append("PlatformManager не инициализирован")
        except Exception as e:
            results['platform_manager'] = False
            errors.append(f"PlatformManager ошибка: {e}")
            logger.error(f"❌ PlatformManager check failed: {e}")
        
        # 2. Проверка TaskAnalyzer
        try:
            if hasattr(orchestrator, 'task_analyzer') and orchestrator.task_analyzer:
                results['task_analyzer'] = True
                logger.info("✅ TaskAnalyzer OK")
            else:
                results['task_analyzer'] = False
                errors.append("TaskAnalyzer не инициализирован")
        except Exception as e:
            results['task_analyzer'] = False
            errors.append(f"TaskAnalyzer ошибка: {e}")
        
        # 3. Проверка Executor
        try:
            if hasattr(orchestrator, 'executor') and orchestrator.executor:
                results['executor'] = True
                logger.info("✅ Executor OK")
            else:
                results['executor'] = False
                errors.append("Executor не инициализирован")
        except Exception as e:
            results['executor'] = False
            errors.append(f"Executor ошибка: {e}")
        
        # 4. Проверка PaymentHandler
        try:
            if hasattr(orchestrator, 'payment_handler') and orchestrator.payment_handler:
                results['payment_handler'] = True
                logger.info("✅ PaymentHandler OK")
            else:
                results['payment_handler'] = False
                errors.append("PaymentHandler не инициализирован")
        except Exception as e:
            results['payment_handler'] = False
            errors.append(f"PaymentHandler ошибка: {e}")
        
        # 5. Проверка WalletManager
        try:
            if hasattr(orchestrator, 'wallet_manager') and orchestrator.wallet_manager:
                results['wallet_manager'] = True
                logger.info("✅ WalletManager OK")
            else:
                results['wallet_manager'] = False
                errors.append("WalletManager не инициализирован")
        except Exception as e:
            results['wallet_manager'] = False
            errors.append(f"WalletManager ошибка: {e}")
        
        # 6. Проверка MLOptimizer
        try:
            if hasattr(orchestrator, 'ml_optimizer') and orchestrator.ml_optimizer:
                # Проверка метода should_work_now()
                should_work = orchestrator.ml_optimizer.should_work_now()
                results['ml_optimizer'] = True
                logger.info(f"✅ MLOptimizer OK (should_work: {should_work})")
            else:
                results['ml_optimizer'] = False
                errors.append("MLOptimizer не инициализирован")
        except Exception as e:
            results['ml_optimizer'] = False
            errors.append(f"MLOptimizer ошибка: {e}")
        
        # 7. Проверка IncomeTracker
        try:
            if hasattr(orchestrator, 'income_tracker') and orchestrator.income_tracker:
                today_earnings = orchestrator.income_tracker.get_total_earned(days=1)
                results['income_tracker'] = True
                logger.info(f"✅ IncomeTracker OK (today: {today_earnings}₽)")
            else:
                results['income_tracker'] = False
                errors.append("IncomeTracker не инициализирован")
        except Exception as e:
            results['income_tracker'] = False
            errors.append(f"IncomeTracker ошибка: {e}")
        
        # 8. Проверка ArbitrageAgent
        try:
            if hasattr(orchestrator, 'arbitrage_agent') and orchestrator.arbitrage_agent:
                is_enabled = orchestrator.arbitrage_agent.enabled
                results['arbitrage_agent'] = True
                logger.info(f"✅ ArbitrageAgent OK (enabled: {is_enabled})")
            else:
                results['arbitrage_agent'] = False
                errors.append("ArbitrageAgent не инициализирован")
        except Exception as e:
            results['arbitrage_agent'] = False
            errors.append(f"ArbitrageAgent ошибка: {e}")
        
        # 9. Проверка ProductFactoryAgent
        try:
            if hasattr(orchestrator, 'product_factory_agent') and orchestrator.product_factory_agent:
                is_enabled = orchestrator.product_factory_agent.enabled
                products_count = len(orchestrator.product_factory_agent.active_products)
                results['product_factory_agent'] = True
                logger.info(f"✅ ProductFactoryAgent OK (enabled: {is_enabled}, products: {products_count})")
            else:
                results['product_factory_agent'] = False
                errors.append("ProductFactoryAgent не инициализирован")
        except Exception as e:
            results['product_factory_agent'] = False
            errors.append(f"ProductFactoryAgent ошибка: {e}")
        
        # 10. Проверка ReputationAgent
        try:
            if hasattr(orchestrator, 'reputation_agent') and orchestrator.reputation_agent:
                is_enabled = orchestrator.reputation_agent.enabled
                results['reputation_agent'] = True
                logger.info(f"✅ ReputationAgent OK (enabled: {is_enabled})")
            else:
                results['reputation_agent'] = False
                errors.append("ReputationAgent не инициализирован")
        except Exception as e:
            results['reputation_agent'] = False
            errors.append(f"ReputationAgent ошибка: {e}")
        
        # 11. Проверка SafetyMonitor
        try:
            if hasattr(orchestrator, 'safety_monitor') and orchestrator.safety_monitor:
                results['safety_monitor'] = True
                logger.info("✅ SafetyMonitor OK")
            else:
                results['safety_monitor'] = False
                errors.append("SafetyMonitor не инициализирован")
        except Exception as e:
            results['safety_monitor'] = False
            errors.append(f"SafetyMonitor ошибка: {e}")
        
        # 12. Проверка TaskQueue (опционально)
        try:
            if hasattr(orchestrator, 'task_queue_enabled') and orchestrator.task_queue_enabled:
                if orchestrator.task_queue:
                    queue_stats = orchestrator.task_queue.get_stats()
                    results['task_queue'] = True
                    logger.info(f"✅ TaskQueue OK (stats: {queue_stats})")
                else:
                    results['task_queue'] = False
                    errors.append("TaskQueue включен, но не инициализирован")
            else:
                results['task_queue'] = None  # Не включен
                logger.info("⚠️ TaskQueue отключен")
        except Exception as e:
            results['task_queue'] = False
            errors.append(f"TaskQueue ошибка: {e}")
        
        # 13. Проверка AccountFactory
        try:
            if hasattr(orchestrator, 'account_factory') and orchestrator.account_factory:
                results['account_factory'] = True
                logger.info("✅ AccountFactory OK")
            else:
                results['account_factory'] = False
                errors.append("AccountFactory не инициализирован")
        except Exception as e:
            results['account_factory'] = False
            errors.append(f"AccountFactory ошибка: {e}")
        
        # Подсчет статистики
        total_components = len([v for v in results.values() if v is not None])
        healthy_components = len([v for v in results.values() if v is True])
        failed_components = len([v for v in results.values() if v is False])
        
        results['_summary'] = {
            'total': total_components,
            'healthy': healthy_components,
            'failed': failed_components,
            'health_percentage': (healthy_components / total_components * 100) if total_components > 0 else 0,
            'errors': errors
        }
        
        logger.info(f"📊 Проверка завершена: {healthy_components}/{total_components} компонентов здоровы")
        
        if errors:
            logger.warning(f"⚠️ Обнаружено {len(errors)} проблем:")
            for error in errors:
                logger.warning(f"  - {error}")
        
        return results
