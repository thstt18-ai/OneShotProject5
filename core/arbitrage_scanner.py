"""
Real-time Arbitrage Scanner
Сканирует все платформы каждые 5 минут на поиск самых выгодных заданий
"""

import time
import logging
from datetime import datetime
from typing import List, Dict
from pathlib import Path

logger = logging.getLogger(__name__)


class ArbitrageScanner:
    """Сканер для поиска арбитражных возможностей"""
    
    def __init__(self, platform_manager):
        self.platform_manager = platform_manager
        self.scan_interval = 300
        self.last_scan_time = None
        
        self.min_profit_per_minute = 10.0
        
        self.arbitrage_criteria = {
            'min_price': 15.0,
            'max_time_minutes': 30,
            'min_hourly_rate': 10.0,
            'bonus_multiplier': 1.3,
            'urgency_multiplier': 1.5
        }
        
        self.scan_history = []
        Path('logs/arbitrage').mkdir(parents=True, exist_ok=True)
    
    def scan_all_platforms(self) -> List[Dict]:
        """
        Сканировать все платформы и найти арбитражные возможности
        
        Returns:
            list: Список лучших заданий с высоким ROI
        """
        logger.info("🔍 Запуск arbitrage-сканирования...")
        
        all_tasks = []
        
        platforms = self.platform_manager.platforms.keys()
        
        for platform_name in platforms:
            try:
                tasks = self.platform_manager.platforms[platform_name].get_available_tasks()
                
                for task in tasks:
                    task['platform'] = platform_name
                    task['scanned_at'] = datetime.now()
                    all_tasks.append(task)
                
            except Exception as e:
                logger.error(f"Ошибка сканирования {platform_name}: {e}")
        
        high_value_tasks = self._filter_arbitrage_tasks(all_tasks)
        
        self.last_scan_time = datetime.now()
        self._log_scan_results(high_value_tasks)
        
        logger.info(f"✅ Найдено {len(high_value_tasks)} арбитражных возможностей")
        
        return high_value_tasks
    
    def _filter_arbitrage_tasks(self, tasks: List[Dict]) -> List[Dict]:
        """Отфильтровать задания по арбитражным критериям"""
        filtered = []
        
        for task in tasks:
            if self._is_arbitrage_opportunity(task):
                task['arbitrage_score'] = self._calculate_arbitrage_score(task)
                filtered.append(task)
        
        filtered.sort(key=lambda x: x['arbitrage_score'], reverse=True)
        
        return filtered
    
    def _is_arbitrage_opportunity(self, task: Dict) -> bool:
        """Проверить, является ли задание арбитражной возможностью"""
        price = task.get('price', 0)
        time_minutes = task.get('time_minutes', 999)
        
        if price < self.arbitrage_criteria['min_price']:
            return False
        
        if time_minutes > self.arbitrage_criteria['max_time_minutes']:
            return False
        
        profit_per_minute = price / max(time_minutes, 1)
        if profit_per_minute < self.min_profit_per_minute:
            return False
        
        return True
    
    def _calculate_arbitrage_score(self, task: Dict) -> float:
        """Рассчитать скор арбитражной возможности"""
        base_score = (task['price'] / max(task.get('time_minutes', 10), 1)) / self.min_profit_per_minute
        
        if task.get('urgent', False):
            base_score *= self.arbitrage_criteria['urgency_multiplier']
        
        if task.get('bonus_available', False):
            base_score *= self.arbitrage_criteria['bonus_multiplier']
        
        if task.get('new_client', False):
            base_score *= 1.2
        
        if task.get('speed_bonus', 0) > 0:
            base_score *= (1 + task['speed_bonus'] / 100)
        
        return round(base_score, 2)
    
    def find_cross_platform_opportunities(self, tasks: List[Dict]) -> List[Dict]:
        """
        Найти возможности для использования одного контента на нескольких платформах
        
        Args:
            tasks: Список заданий
            
        Returns:
            list: Кросс-платформенные возможности
        """
        content_tasks = [t for t in tasks if t.get('type') in ['complex', 'content', 'writing']]
        
        opportunities = []
        seen_topics = {}
        
        for task in content_tasks:
            topic = task.get('title', '').lower()
            
            topic_key = ' '.join(sorted(topic.split()[:3]))
            
            if topic_key in seen_topics:
                seen_topics[topic_key].append(task)
            else:
                seen_topics[topic_key] = [task]
        
        for topic, similar_tasks in seen_topics.items():
            if len(similar_tasks) >= 2:
                total_revenue = sum(t['price'] for t in similar_tasks)
                
                opportunities.append({
                    'topic': topic,
                    'platforms': [t['platform'] for t in similar_tasks],
                    'tasks': similar_tasks,
                    'total_revenue': total_revenue,
                    'multiplier': len(similar_tasks),
                    'roi': round(total_revenue / len(similar_tasks), 2)
                })
        
        opportunities.sort(key=lambda x: x['total_revenue'], reverse=True)
        
        return opportunities
    
    def _log_scan_results(self, tasks: List[Dict]):
        """Логировать результаты сканирования"""
        log_file = Path('logs/arbitrage') / f"scan_{datetime.now().strftime('%Y%m%d')}.log"
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n=== Сканирование {datetime.now().isoformat()} ===\n")
            f.write(f"Найдено возможностей: {len(tasks)}\n")
            
            for task in tasks[:10]:
                f.write(f"  - {task['platform']}: {task['title']} | "
                       f"{task['price']}₽ | Скор: {task.get('arbitrage_score', 0)}\n")
        
        self.scan_history.append({
            'timestamp': datetime.now(),
            'opportunities_found': len(tasks),
            'top_score': tasks[0]['arbitrage_score'] if tasks else 0
        })
    
    def should_scan(self) -> bool:
        """Проверить, нужно ли сканировать"""
        if self.last_scan_time is None:
            return True
        
        elapsed = (datetime.now() - self.last_scan_time).total_seconds()
        return elapsed >= self.scan_interval
    
    def get_scan_stats(self) -> Dict:
        """Получить статистику сканирования"""
        if not self.scan_history:
            return {
                'total_scans': 0,
                'avg_opportunities': 0,
                'last_scan': None
            }
        
        return {
            'total_scans': len(self.scan_history),
            'avg_opportunities': round(sum(s['opportunities_found'] for s in self.scan_history) / len(self.scan_history), 1),
            'last_scan': self.last_scan_time.isoformat() if self.last_scan_time else None,
            'next_scan_in': max(0, self.scan_interval - (datetime.now() - self.last_scan_time).total_seconds()) if self.last_scan_time else 0
        }
