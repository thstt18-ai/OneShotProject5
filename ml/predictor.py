import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List
import json
from pathlib import Path

logger = logging.getLogger(__name__)

class IncomePredictor:
    """ML-предиктор дохода на основе исторических данных"""
    
    def __init__(self):
        self.data_path = Path('data/earnings_history.json')
        self.data_path.parent.mkdir(exist_ok=True)
        
        self.history = self.load_history()
        logger.info("✅ IncomePredictor инициализирован")
    
    def load_history(self) -> List[Dict]:
        """Загрузка истории заработка"""
        if self.data_path.exists():
            with open(self.data_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_history(self):
        """Сохранение истории"""
        with open(self.data_path, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
    
    def add_earning_record(self, platform: str, amount: float, hour: int):
        """Добавить запись о заработке"""
        record = {
            'timestamp': datetime.now().isoformat(),
            'platform': platform,
            'amount': amount,
            'hour': hour,
            'day_of_week': datetime.now().weekday()
        }
        self.history.append(record)
        
        if len(self.history) > 1000:
            self.history = self.history[-1000:]
        
        self.save_history()
    
    def predict_hourly_income(self, hour: int, platform: str = None) -> float:
        """Предсказать доход за час"""
        if not self.history:
            return 50.0
        
        relevant_records = [
            r for r in self.history 
            if r['hour'] == hour and (platform is None or r['platform'] == platform)
        ]
        
        if not relevant_records:
            return 50.0
        
        amounts = [r['amount'] for r in relevant_records]
        return np.mean(amounts)
    
    def predict_daily_income(self) -> float:
        """Предсказать доход за день"""
        total = 0
        for hour in range(8, 22):
            total += self.predict_hourly_income(hour)
        return total
    
    def get_best_hours(self, top_n: int = 5) -> List[int]:
        """Определить лучшие часы для работы"""
        hourly_stats = {}
        
        for hour in range(24):
            income = self.predict_hourly_income(hour)
            hourly_stats[hour] = income
        
        sorted_hours = sorted(hourly_stats.items(), key=lambda x: x[1], reverse=True)
        return [h for h, _ in sorted_hours[:top_n]]
    
    def get_best_platforms(self, top_n: int = 3) -> List[str]:
        """Определить лучшие платформы"""
        platform_stats = {}
        
        for record in self.history:
            platform = record['platform']
            if platform not in platform_stats:
                platform_stats[platform] = []
            platform_stats[platform].append(record['amount'])
        
        platform_avg = {
            p: np.mean(amounts) 
            for p, amounts in platform_stats.items()
        }
        
        sorted_platforms = sorted(platform_avg.items(), key=lambda x: x[1], reverse=True)
        return [p for p, _ in sorted_platforms[:top_n]]
    
    def get_prediction_report(self) -> str:
        """Сформировать отчет с прогнозами"""
        daily = self.predict_daily_income()
        best_hours = self.get_best_hours(5)
        best_platforms = self.get_best_platforms(3)
        
        report = f"🔮 ML-ПРОГНОЗ\n\n"
        report += f"📊 Прогноз дохода на сегодня: {daily:.2f}₽\n\n"
        report += f"⏰ Лучшие часы для работы:\n"
        for hour in best_hours:
            income = self.predict_hourly_income(hour)
            report += f"   • {hour}:00 - {hour+1}:00 ({income:.2f}₽)\n"
        report += f"\n🏆 Лучшие платформы:\n"
        for platform in best_platforms:
            report += f"   • {platform}\n"
        
        return report
