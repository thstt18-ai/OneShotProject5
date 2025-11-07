"""
Performance Monitor
Мониторинг производительности каждые 15 минут
Отслеживание метрик: доход/минута, % успешных выводов, баны
"""

import time
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Монитор производительности системы"""
    
    def __init__(self):
        self.monitoring_interval = 900
        self.last_check_time = datetime.now()
        
        self.metrics_history = []
        self.alerts = []
        
        self.thresholds = {
            'min_income_per_hour': 150.0,
            'min_success_rate': 75.0,
            'max_bans_per_day': 0,
            'max_warnings_per_day': 2,
            'min_withdrawal_success_rate': 90.0
        }
        
        self.current_metrics = {
            'income_per_minute': 0.0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'withdrawals_attempted': 0,
            'withdrawals_successful': 0,
            'bans': 0,
            'warnings': 0,
            'platforms_active': 0
        }
        
        Path('logs/performance').mkdir(parents=True, exist_ok=True)
    
    def record_task_completion(self, task: Dict, success: bool, earnings: float):
        """Записать завершение задания"""
        if success:
            self.current_metrics['tasks_completed'] += 1
            self.current_metrics['income_per_minute'] += earnings
        else:
            self.current_metrics['tasks_failed'] += 1
    
    def record_withdrawal(self, success: bool, amount: float):
        """Записать попытку вывода"""
        self.current_metrics['withdrawals_attempted'] += 1
        if success:
            self.current_metrics['withdrawals_successful'] += 1
    
    def record_ban_or_warning(self, ban_type: str, platform: str):
        """Записать бан или предупреждение"""
        if ban_type == 'ban':
            self.current_metrics['bans'] += 1
            self.create_alert('CRITICAL', f'Бан на платформе {platform}')
        elif ban_type == 'warning':
            self.current_metrics['warnings'] += 1
            self.create_alert('WARNING', f'Предупреждение на платформе {platform}')
    
    def check_performance(self) -> Dict:
        """Проверить производительность и вернуть метрики"""
        current_time = datetime.now()
        elapsed_minutes = (current_time - self.last_check_time).total_seconds() / 60
        
        if elapsed_minutes < 15:
            return self.current_metrics
        
        income_per_minute = self.current_metrics['income_per_minute'] / max(elapsed_minutes, 1)
        
        total_tasks = self.current_metrics['tasks_completed'] + self.current_metrics['tasks_failed']
        success_rate = (self.current_metrics['tasks_completed'] / max(total_tasks, 1)) * 100
        
        withdrawal_rate = (self.current_metrics['withdrawals_successful'] / 
                          max(self.current_metrics['withdrawals_attempted'], 1)) * 100
        
        metrics = {
            'timestamp': current_time.isoformat(),
            'period_minutes': round(elapsed_minutes, 1),
            'income_per_minute': round(income_per_minute, 2),
            'income_per_hour': round(income_per_minute * 60, 2),
            'tasks_completed': self.current_metrics['tasks_completed'],
            'tasks_failed': self.current_metrics['tasks_failed'],
            'success_rate': round(success_rate, 1),
            'withdrawals_attempted': self.current_metrics['withdrawals_attempted'],
            'withdrawals_successful': self.current_metrics['withdrawals_successful'],
            'withdrawal_success_rate': round(withdrawal_rate, 1),
            'bans': self.current_metrics['bans'],
            'warnings': self.current_metrics['warnings'],
            'platforms_active': self.current_metrics['platforms_active']
        }
        
        self._check_thresholds(metrics)
        
        self.metrics_history.append(metrics)
        self._save_metrics(metrics)
        
        self._reset_current_metrics()
        self.last_check_time = current_time
        
        logger.info(f"📊 Метрики за {elapsed_minutes:.0f} мин: "
                   f"{metrics['income_per_hour']:.0f}₽/ч, "
                   f"успех {metrics['success_rate']:.0f}%")
        
        return metrics
    
    def _check_thresholds(self, metrics: Dict):
        """Проверить пороговые значения и создать алерты"""
        if metrics['income_per_hour'] < self.thresholds['min_income_per_hour']:
            self.create_alert(
                'WARNING',
                f"Низкий доход: {metrics['income_per_hour']:.0f}₽/ч (мин: {self.thresholds['min_income_per_hour']}₽/ч)"
            )
        
        if metrics['success_rate'] < self.thresholds['min_success_rate']:
            self.create_alert(
                'WARNING',
                f"Низкий процент успеха: {metrics['success_rate']:.0f}% (мин: {self.thresholds['min_success_rate']}%)"
            )
        
        if metrics['bans'] > self.thresholds['max_bans_per_day']:
            self.create_alert(
                'CRITICAL',
                f"Превышен лимит банов: {metrics['bans']}"
            )
        
        if metrics['withdrawal_success_rate'] < self.thresholds['min_withdrawal_success_rate']:
            self.create_alert(
                'WARNING',
                f"Низкий процент выводов: {metrics['withdrawal_success_rate']:.0f}%"
            )
    
    def create_alert(self, level: str, message: str):
        """Создать алерт"""
        alert = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'message': message
        }
        
        self.alerts.append(alert)
        
        if level == 'CRITICAL':
            logger.error(f"🚨 {message}")
        else:
            logger.warning(f"⚠️ {message}")
    
    def _save_metrics(self, metrics: Dict):
        """Сохранить метрики в файл"""
        log_file = Path('logs/performance') / f"metrics_{datetime.now().strftime('%Y%m%d')}.jsonl"
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(metrics, ensure_ascii=False) + '\n')
    
    def _reset_current_metrics(self):
        """Сбросить текущие метрики"""
        self.current_metrics = {
            'income_per_minute': 0.0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'withdrawals_attempted': 0,
            'withdrawals_successful': 0,
            'bans': 0,
            'warnings': 0,
            'platforms_active': 0
        }
    
    def get_hourly_stats(self) -> Dict:
        """Получить статистику за последний час"""
        if not self.metrics_history:
            return {
                'income': 0,
                'tasks': 0,
                'success_rate': 0
            }
        
        recent = [m for m in self.metrics_history 
                 if datetime.fromisoformat(m['timestamp']) > datetime.now() - timedelta(hours=1)]
        
        if not recent:
            return {'income': 0, 'tasks': 0, 'success_rate': 0}
        
        total_income = sum(m['income_per_hour'] * (m['period_minutes'] / 60) for m in recent)
        total_tasks = sum(m['tasks_completed'] for m in recent)
        avg_success_rate = sum(m['success_rate'] for m in recent) / len(recent)
        
        return {
            'income': round(total_income, 2),
            'tasks': total_tasks,
            'success_rate': round(avg_success_rate, 1)
        }
    
    def get_daily_stats(self) -> Dict:
        """Получить статистику за день"""
        today_metrics = [m for m in self.metrics_history 
                        if datetime.fromisoformat(m['timestamp']).date() == datetime.now().date()]
        
        if not today_metrics:
            return {
                'total_income': 0,
                'total_tasks': 0,
                'avg_success_rate': 0,
                'total_withdrawals': 0,
                'total_bans': 0
            }
        
        return {
            'total_income': round(sum(m['income_per_hour'] * (m['period_minutes'] / 60) for m in today_metrics), 2),
            'total_tasks': sum(m['tasks_completed'] for m in today_metrics),
            'avg_success_rate': round(sum(m['success_rate'] for m in today_metrics) / len(today_metrics), 1),
            'total_withdrawals': sum(m['withdrawals_successful'] for m in today_metrics),
            'total_bans': sum(m['bans'] for m in today_metrics),
            'total_warnings': sum(m['warnings'] for m in today_metrics)
        }
    
    def get_recent_alerts(self, count: int = 10) -> List[Dict]:
        """Получить последние алерты"""
        return self.alerts[-count:] if self.alerts else []
    
    def should_switch_platform(self, platform: str, last_2h_income: float) -> bool:
        """Проверить, нужно ли переключиться на другую платформу"""
        if last_2h_income < 100:
            logger.warning(f"💡 Низкий доход на {platform} ({last_2h_income}₽ за 2ч), рекомендуется переключение")
            return True
        return False
    
    def get_recommendations(self) -> List[str]:
        """Получить рекомендации по оптимизации"""
        recommendations = []
        
        daily_stats = self.get_daily_stats()
        
        if daily_stats['total_income'] < 1000:
            recommendations.append("Увеличьте время работы или добавьте платформы")
        
        if daily_stats['avg_success_rate'] < 80:
            recommendations.append("Улучшите качество выполнения заданий")
        
        if daily_stats['total_bans'] > 0:
            recommendations.append("Усильте anti-ban меры (прокси, задержки)")
        
        if not recommendations:
            recommendations.append("Производительность в норме, продолжайте!")
        
        return recommendations
