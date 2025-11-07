import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List
from pathlib import Path
import numpy as np

logger = logging.getLogger(__name__)


class IncomeTracker:
    """Отслеживание доходов и ML-оптимизация"""
    
    def __init__(self, data_file='logs/income_data.json'):
        self.data_file = Path(data_file)
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.data_file.exists():
            self._save_data([])
        
        self.income_data = self._load_data()
        
        logger.info("✅ IncomeTracker инициализирован")
    
    def _load_data(self) -> List[Dict]:
        """Загрузить данные о доходах"""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки данных: {e}")
            return []
    
    def _save_data(self, data: List[Dict]):
        """Сохранить данные о доходах"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения данных: {e}")
    
    def log_earning(self, platform: str, amount_rub: float, task_type: str = 'unknown'):
        """Записать заработок"""
        try:
            entry = {
                'timestamp': datetime.now().isoformat(),
                'platform': platform,
                'amount_rub': amount_rub,
                'amount_usdt': amount_rub / 85.0,
                'task_type': task_type
            }
            
            self.income_data.append(entry)
            self._save_data(self.income_data)
            
            logger.info(f"💰 Записан заработок: {amount_rub}₽ с {platform}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка записи заработка: {e}")
    
    def get_total_earned(self, days: int = 1) -> Dict:
        """Получить общий заработок за период"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            recent_earnings = [
                e for e in self.income_data
                if datetime.fromisoformat(e['timestamp']) >= cutoff_date
            ]
            
            total_rub = sum(e['amount_rub'] for e in recent_earnings)
            total_usdt = sum(e['amount_usdt'] for e in recent_earnings)
            
            return {
                'period_days': days,
                'total_rub': total_rub,
                'total_usdt': total_usdt,
                'transactions': len(recent_earnings),
                'average_per_transaction': total_rub / len(recent_earnings) if recent_earnings else 0
            }
            
        except Exception as e:
            logger.error(f"❌ Ошибка расчета заработка: {e}")
            return {}
    
    def get_platform_stats(self) -> Dict:
        """Получить статистику по платформам"""
        try:
            platform_stats = {}
            
            for entry in self.income_data:
                platform = entry['platform']
                amount = entry['amount_rub']
                
                if platform not in platform_stats:
                    platform_stats[platform] = {
                        'total': 0,
                        'count': 0,
                        'average': 0
                    }
                
                platform_stats[platform]['total'] += amount
                platform_stats[platform]['count'] += 1
            
            for platform in platform_stats:
                stats = platform_stats[platform]
                stats['average'] = stats['total'] / stats['count'] if stats['count'] > 0 else 0
            
            return platform_stats
            
        except Exception as e:
            logger.error(f"❌ Ошибка получения статистики: {e}")
            return {}
    
    def generate_daily_report(self) -> Dict:
        """Сгенерировать ежедневный отчет"""
        try:
            today_earnings = self.get_total_earned(days=1)
            platform_stats = self.get_platform_stats()
            
            best_platform = max(platform_stats, key=lambda x: platform_stats[x]['total']) if platform_stats else 'н/д'
            
            report = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'total_earned': today_earnings.get('total_rub', 0),
                'total_earned_usdt': today_earnings.get('total_usdt', 0),
                'withdrawals_count': today_earnings.get('transactions', 0),
                'tasks_completed': today_earnings.get('transactions', 0),
                'work_hours': 8.0,
                'best_task': f'{best_platform} (лучшая платформа)',
                'best_platform': best_platform,
                'platforms': platform_stats
            }
            
            return report
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации отчета: {e}")
            return {}
    
    def optimize_strategy(self) -> Dict:
        """ML-оптимизация стратегии"""
        try:
            if len(self.income_data) < 10:
                logger.warning("⚠️ Недостаточно данных для оптимизации")
                return {'recommendation': 'Соберите больше данных'}
            
            platform_stats = self.get_platform_stats()
            
            sorted_platforms = sorted(
                platform_stats.items(),
                key=lambda x: x[1]['average'],
                reverse=True
            )
            
            recommendations = {
                'best_platforms': [p[0] for p in sorted_platforms[:3]],
                'focus_on': sorted_platforms[0][0] if sorted_platforms else 'н/д',
                'avg_earning': sorted_platforms[0][1]['average'] if sorted_platforms else 0,
                'recommendation': f"Сфокусируйтесь на {sorted_platforms[0][0]}" if sorted_platforms else "Продолжайте сбор данных"
            }
            
            logger.info(f"📊 Рекомендация: {recommendations['recommendation']}")
            return recommendations
            
        except Exception as e:
            logger.error(f"❌ Ошибка оптимизации: {e}")
            return {}
    
    def predict_daily_income(self) -> float:
        """Предсказать дневной доход"""
        try:
            recent_data = self.get_total_earned(days=7)
            
            if recent_data.get('transactions', 0) == 0:
                return 0.0
            
            avg_daily = recent_data['total_rub'] / 7
            
            logger.info(f"📈 Прогноз дохода: {avg_daily:.2f}₽/день")
            return avg_daily
            
        except Exception as e:
            logger.error(f"❌ Ошибка предсказания: {e}")
            return 0.0
