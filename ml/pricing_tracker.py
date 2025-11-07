
"""
Dynamic Pricing & Platform Optimizer
Автоматическое отслеживание доходности платформ в реальном времени
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json
from pathlib import Path
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)


class PricingTracker:
    """Трекер доходности платформ в реальном времени"""
    
    def __init__(self, platform_manager, task_analyzer):
        self.platform_manager = platform_manager
        self.task_analyzer = task_analyzer
        
        # Настройки
        self.tracking_interval = 60  # 1 минута
        self.dead_hour_threshold = 100  # руб/час - порог "мертвого часа"
        self.switch_warning_minutes = 15  # за сколько предупреждать о переключении
        
        # Метрики по платформам
        self.metrics_history = defaultdict(list)  # platform -> [metrics]
        self.heatmap = {}  # (platform, hour) -> avg_income_per_hour
        
        # Текущие метрики
        self.current_metrics = {}
        
        # История файла
        self.history_file = Path('data/pricing_history.json')
        self.history_file.parent.mkdir(exist_ok=True)
        self.load_history()
        
        # Флаг запуска
        self.is_running = False
        
        logger.info("✅ PricingTracker инициализирован")
    
    def load_history(self):
        """Загрузка истории метрик"""
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for platform, metrics in data.items():
                    self.metrics_history[platform] = metrics[-1000:]  # последние 1000
        logger.info(f"📂 Загружено {sum(len(m) for m in self.metrics_history.values())} записей истории")
    
    def save_history(self):
        """Сохранение истории метрик"""
        data = {k: v[-1000:] for k, v in self.metrics_history.items()}
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    async def collect_metrics(self, platform: str) -> Dict:
        """Сбор метрик для одной платформы"""
        try:
            # Получить задания
            tasks = self.platform_manager._get_platform_tasks(platform)
            
            if not tasks:
                return {
                    'platform': platform,
                    'timestamp': datetime.now().isoformat(),
                    'hour': datetime.now().hour,
                    'income_per_hour': 0,
                    'available_tasks': 0,
                    'avg_task_price': 0,
                    'competition': 0
                }
            
            # Рассчитать метрики
            avg_task_price = np.mean([t['price'] for t in tasks])
            
            # Оценка доходности: (средняя цена) * (количество заданий) * (скорость выполнения)
            # Предположим, можем выполнить 4 задания в час
            estimated_income_per_hour = avg_task_price * min(len(tasks), 4)
            
            # Симуляция конкурентности (в реальности - парсинг платформы)
            import random
            competition = random.randint(3, 15)
            
            metrics = {
                'platform': platform,
                'timestamp': datetime.now().isoformat(),
                'hour': datetime.now().hour,
                'income_per_hour': round(estimated_income_per_hour, 2),
                'available_tasks': len(tasks),
                'avg_task_price': round(avg_task_price, 2),
                'competition': competition
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"❌ Ошибка сбора метрик для {platform}: {e}")
            return None
    
    async def collect_all_metrics(self) -> Dict[str, Dict]:
        """Сбор метрик со всех платформ"""
        all_metrics = {}
        
        for platform in self.platform_manager.platforms.keys():
            metrics = await self.collect_metrics(platform)
            if metrics:
                all_metrics[platform] = metrics
                self.metrics_history[platform].append(metrics)
                
                # Ограничение размера истории
                if len(self.metrics_history[platform]) > 1000:
                    self.metrics_history[platform] = self.metrics_history[platform][-1000:]
        
        self.current_metrics = all_metrics
        self.save_history()
        
        logger.info(f"📊 Собрано метрик: {len(all_metrics)} платформ")
        return all_metrics
    
    def build_heatmap(self):
        """Построение тепловой карты: (платформа, час) -> средняя доходность"""
        heatmap = {}
        
        for platform, metrics_list in self.metrics_history.items():
            # Группировка по часам
            hourly_data = defaultdict(list)
            
            for metric in metrics_list:
                hour = metric['hour']
                income = metric['income_per_hour']
                hourly_data[hour].append(income)
            
            # Усреднение
            for hour, incomes in hourly_data.items():
                heatmap[(platform, hour)] = round(np.mean(incomes), 2)
        
        self.heatmap = heatmap
        logger.info(f"🗺️ Тепловая карта построена: {len(heatmap)} точек")
        return heatmap
    
    def predict_next_dead_hour(self, platform: str, hours_ahead: int = 3) -> Optional[int]:
        """
        Прогноз следующего "мертвого часа" для платформы
        
        Returns:
            Час (0-23) или None
        """
        current_hour = datetime.now().hour
        
        for offset in range(1, hours_ahead + 1):
            future_hour = (current_hour + offset) % 24
            key = (platform, future_hour)
            
            if key in self.heatmap:
                predicted_income = self.heatmap[key]
                
                if predicted_income < self.dead_hour_threshold:
                    logger.info(f"⚠️ {platform}: мертвый час в {future_hour}:00 (прогноз: {predicted_income}₽/ч)")
                    return future_hour
        
        return None
    
    def get_best_platform_now(self) -> Tuple[str, float]:
        """Определить лучшую платформу прямо сейчас"""
        if not self.current_metrics:
            return None, 0
        
        best_platform = max(
            self.current_metrics.items(),
            key=lambda x: x[1]['income_per_hour']
        )
        
        return best_platform[0], best_platform[1]['income_per_hour']
    
    def get_best_platform_for_hour(self, target_hour: int) -> Tuple[str, float]:
        """Определить лучшую платформу для конкретного часа"""
        candidates = {}
        
        for platform in self.platform_manager.platforms.keys():
            key = (platform, target_hour)
            if key in self.heatmap:
                candidates[platform] = self.heatmap[key]
        
        if not candidates:
            return None, 0
        
        best_platform = max(candidates.items(), key=lambda x: x[1])
        return best_platform[0], best_platform[1]
    
    def get_platform_forecast(self, platform: str, hours_ahead: int = 1) -> float:
        """Прогноз доходности платформы на N часов вперед"""
        current_hour = datetime.now().hour
        future_hour = (current_hour + hours_ahead) % 24
        
        key = (platform, future_hour)
        return self.heatmap.get(key, 0)
    
    def format_live_dashboard(self) -> str:
        """Форматировать дашборд для Telegram"""
        if not self.current_metrics:
            return "⚠️ Нет данных. Запустите сбор метрик."
        
        current_time = datetime.now().strftime('%H:%M')
        
        text = f"📊 <b>Live Доходность</b>\n\n"
        text += f"⏰ Текущее время: {current_time}\n\n"
        text += f"<code>Платформа    | Сейчас  | Прогноз | Статус</code>\n"
        text += f"<code>{'─' * 45}</code>\n"
        
        # Сортировка по текущей доходности
        sorted_platforms = sorted(
            self.current_metrics.items(),
            key=lambda x: x[1]['income_per_hour'],
            reverse=True
        )
        
        for platform, metrics in sorted_platforms:
            current_income = metrics['income_per_hour']
            forecast_income = self.get_platform_forecast(platform, hours_ahead=1)
            
            # Статус
            if current_income >= 200:
                status = "🟢"
            elif current_income >= 100:
                status = "🟡"
            else:
                status = "🔴"
            
            # Тренд
            if forecast_income > current_income:
                trend = "↑"
            elif forecast_income < current_income:
                trend = "↓"
            else:
                trend = "→"
            
            # Название платформы (сокращенное)
            platform_short = platform[:12].ljust(12)
            
            text += f"<code>{status} {platform_short} | {str(int(current_income)).rjust(5)}₽/ч | {trend} {str(int(forecast_income)).rjust(3)}₽/ч</code>\n"
        
        # Рекомендация
        best_platform, best_income = self.get_best_platform_now()
        text += f"\n💡 <b>Рекомендация:</b> {best_platform} ({best_income:.0f}₽/ч)\n"
        
        return text
    
    def get_stats(self) -> Dict:
        """Получить статистику трекера"""
        total_records = sum(len(m) for m in self.metrics_history.values())
        
        return {
            'is_running': self.is_running,
            'total_records': total_records,
            'platforms_tracked': len(self.metrics_history),
            'heatmap_points': len(self.heatmap),
            'current_metrics': self.current_metrics
        }
    
    async def tracking_loop(self):
        """Основной цикл отслеживания"""
        self.is_running = True
        logger.info("🚀 Запуск цикла отслеживания доходности")
        
        while self.is_running:
            try:
                # Сбор метрик
                await self.collect_all_metrics()
                
                # Обновление тепловой карты
                self.build_heatmap()
                
                # Ожидание
                await asyncio.sleep(self.tracking_interval)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле отслеживания: {e}")
                await asyncio.sleep(60)
    
    def stop(self):
        """Остановить отслеживание"""
        self.is_running = False
        logger.info("🛑 Отслеживание доходности остановлено")
