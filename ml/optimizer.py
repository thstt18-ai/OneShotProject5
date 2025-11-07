import logging
from datetime import datetime
from typing import Dict, List, Tuple
import numpy as np

logger = logging.getLogger(__name__)

class MLOptimizer:
    """ML-оптимизатор стратегии заработка"""
    
    def __init__(self):
        self.performance_data = []
        self.current_strategy = {
            'focus_platforms': [],
            'preferred_hours': [],
            'task_complexity_preference': 'balanced'
        }
        logger.info("✅ MLOptimizer инициализирован")
    
    def should_work_now(self) -> bool:
        """Должна ли система работать сейчас (intelligent mode)"""
        current_hour = datetime.now().hour
        
        if current_hour < 6 or current_hour > 23:
            return False
        
        if len(self.performance_data) < 10:
            return True
        
        recent_performance = self.performance_data[-10:]
        avg_income = np.mean([p['income_per_hour'] for p in recent_performance])
        
        if avg_income < 50:
            logger.info("🛑 Smart pause: низкая производительность")
            return False
        
        return True
    
    def add_performance_data(self, platform: str, tasks_completed: int, 
                            income: float, time_spent_hours: float):
        """Добавить данные о производительности"""
        data_point = {
            'timestamp': datetime.now().isoformat(),
            'platform': platform,
            'tasks_completed': tasks_completed,
            'income': income,
            'time_spent_hours': time_spent_hours,
            'income_per_hour': income / time_spent_hours if time_spent_hours > 0 else 0,
            'hour_of_day': datetime.now().hour
        }
        self.performance_data.append(data_point)
        
        if len(self.performance_data) > 500:
            self.performance_data = self.performance_data[-500:]
    
    def optimize_platform_distribution(self) -> Dict[str, float]:
        """Оптимизировать распределение времени между платформами"""
        if not self.performance_data:
            return {
                'taskpay': 0.25,
                'yandex_toloka': 0.35,
                'twocaptcha': 0.15,
                'vktarget': 0.25
            }
        
        platform_performance = {}
        for data in self.performance_data:
            platform = data['platform']
            if platform not in platform_performance:
                platform_performance[platform] = []
            platform_performance[platform].append(data['income_per_hour'])
        
        platform_scores = {
            p: np.mean(incomes) 
            for p, incomes in platform_performance.items()
        }
        
        total_score = sum(platform_scores.values())
        if total_score == 0:
            return {p: 1.0 / len(platform_scores) for p in platform_scores}
        
        return {
            p: score / total_score 
            for p, score in platform_scores.items()
        }
    
    def get_optimal_work_hours(self) -> List[Tuple[int, int]]:
        """Получить оптимальные часы работы"""
        if not self.performance_data:
            return [(8, 12), (14, 18), (19, 22)]
        
        hourly_performance = {}
        for data in self.performance_data:
            hour = data['hour_of_day']
            if hour not in hourly_performance:
                hourly_performance[hour] = []
            hourly_performance[hour].append(data['income_per_hour'])
        
        hourly_avg = {
            hour: np.mean(incomes) 
            for hour, incomes in hourly_performance.items()
        }
        
        sorted_hours = sorted(hourly_avg.items(), key=lambda x: x[1], reverse=True)
        best_hours = [h for h, _ in sorted_hours[:8]]
        best_hours.sort()
        
        work_periods = []
        current_start = None
        prev_hour = None
        
        for hour in best_hours:
            if prev_hour is None or hour != prev_hour + 1:
                if current_start is not None:
                    work_periods.append((current_start, prev_hour + 1))
                current_start = hour
            prev_hour = hour
        
        if current_start is not None:
            work_periods.append((current_start, prev_hour + 1))
        
        return work_periods if work_periods else [(8, 22)]
    
    def should_pause(self, recent_income_per_hour: float, threshold: float = 100) -> bool:
        """Нужна ли пауза (smart pause)"""
        return recent_income_per_hour < threshold
    
    def get_optimization_report(self) -> str:
        """Сформировать отчет оптимизации"""
        platform_dist = self.optimize_platform_distribution()
        work_hours = self.get_optimal_work_hours()
        
        report = "📈 ML-ОПТИМИЗАЦИЯ\n\n"
        report += "🎯 Рекомендуемое распределение времени:\n"
        for platform, ratio in sorted(platform_dist.items(), key=lambda x: x[1], reverse=True):
            report += f"   • {platform}: {ratio*100:.1f}%\n"
        
        report += "\n⏰ Оптимальные часы работы:\n"
        for start, end in work_hours:
            report += f"   • {start}:00 - {end}:00\n"
        
        if self.performance_data:
            recent = self.performance_data[-10:]
            avg_income = np.mean([p['income_per_hour'] for p in recent])
            report += f"\n💰 Средний доход/час (последние 10): {avg_income:.2f}₽\n"
        
        return report
