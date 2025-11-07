
"""
Multi-Platform Arbitrage Agent v1.0
Автоматический поиск одинаковых заданий на разных платформах для арбитража
"""

import asyncio
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import json
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from google import genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


class ArbitrageAgent:
    """Агент для поиска и исполнения арбитражных возможностей"""
    
    def __init__(self, platform_manager, task_analyzer, executor, content_generator=None):
        self.platform_manager = platform_manager
        self.task_analyzer = task_analyzer
        self.executor = executor
        self.content_generator = content_generator
        
        # Конфигурация
        self.enabled = False
        self.scan_interval = 180  # 3 минуты
        self.min_price_difference = 30  # минимум 30% разницы
        self.max_active_chains = 3
        self.similarity_threshold = 85  # 85% семантической схожести
        
        # Статистика
        self.stats = {
            'total_scans': 0,
            'duplicates_found': 0,
            'arbitrage_executed': 0,
            'total_earned': 0.0,
            'today_earned': 0.0,
            'active_chains': []
        }
        
        # История
        self.history_file = Path('data/arbitrage_history.json')
        self.history_file.parent.mkdir(exist_ok=True)
        self.history = self._load_history()
        
        # AI модель для семантического анализа
        self.ai_model = None
        if GENAI_AVAILABLE and content_generator and content_generator.model:
            self.ai_model = content_generator.model
        
        logger.info("✅ ArbitrageAgent инициализирован")
    
    def _load_history(self) -> List[Dict]:
        """Загрузка истории арбитража"""
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_history(self):
        """Сохранение истории"""
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history[-1000:], f, ensure_ascii=False, indent=2)
    
    async def scan_for_duplicates(self) -> List[Dict]:
        """Сканирование всех платформ на поиск дубликатов"""
        logger.info("🔍 Запуск арбитражного сканирования...")
        self.stats['total_scans'] += 1
        
        # Получить задания со всех платформ
        all_tasks = self.platform_manager.scan_tasks()
        
        if len(all_tasks) < 2:
            return []
        
        # Группировка по семантической схожести
        duplicates = await self._find_semantic_duplicates(all_tasks)
        
        # Фильтрация по критериям арбитража
        arbitrage_opportunities = self._filter_arbitrage_opportunities(duplicates)
        
        self.stats['duplicates_found'] += len(arbitrage_opportunities)
        
        logger.info(f"✅ Найдено {len(arbitrage_opportunities)} арбитражных возможностей")
        return arbitrage_opportunities
    
    async def _find_semantic_duplicates(self, tasks: List[Dict]) -> List[List[Dict]]:
        """Поиск семантически похожих заданий с помощью AI"""
        duplicates = []
        processed = set()
        
        for i, task1 in enumerate(tasks):
            if task1['id'] in processed:
                continue
            
            group = [task1]
            
            for j, task2 in enumerate(tasks[i+1:], start=i+1):
                if task2['id'] in processed:
                    continue
                
                # Проверка семантической схожести
                similarity = await self._calculate_semantic_similarity(task1, task2)
                
                if similarity >= self.similarity_threshold:
                    group.append(task2)
                    processed.add(task2['id'])
            
            if len(group) > 1:
                duplicates.append(group)
                for task in group:
                    processed.add(task['id'])
        
        return duplicates
    
    async def _calculate_semantic_similarity(self, task1: Dict, task2: Dict) -> float:
        """Расчет семантической схожести двух заданий с помощью AI"""
        
        # Быстрая проверка - если заголовки совпадают на 70%+
        title1 = task1.get('title', '').lower()
        title2 = task2.get('title', '').lower()
        
        words1 = set(title1.split())
        words2 = set(title2.split())
        
        if words1 and words2:
            basic_similarity = len(words1.intersection(words2)) / len(words1.union(words2)) * 100
            
            if basic_similarity < 50:
                return basic_similarity
        
        # AI-анализ для более точной оценки
        if self.ai_model:
            try:
                prompt = f"""
Определи семантическую схожесть двух заданий (0-100%):

Задание 1:
Название: {task1.get('title')}
Описание: {task1.get('description', 'н/д')}
Тип: {task1.get('type')}

Задание 2:
Название: {task2.get('title')}
Описание: {task2.get('description', 'н/д')}
Тип: {task2.get('type')}

Верни только число от 0 до 100 (процент схожести).
Учитывай: суть задания, требования, тематику.
"""
                response = self.ai_model.generate_content(prompt)
                similarity_text = response.text.strip()
                
                # Извлечь число
                import re
                match = re.search(r'\d+', similarity_text)
                if match:
                    return float(match.group())
            except Exception as e:
                logger.error(f"Ошибка AI-анализа схожести: {e}")
        
        # Fallback - базовое сравнение
        return basic_similarity if 'basic_similarity' in locals() else 0.0
    
    def _filter_arbitrage_opportunities(self, duplicates: List[List[Dict]]) -> List[Dict]:
        """Фильтрация дубликатов по критериям арбитража"""
        opportunities = []
        
        for group in duplicates:
            if len(group) < 2:
                continue
            
            # Найти самое дорогое и самое дешевое задание
            sorted_by_price = sorted(group, key=lambda x: x.get('price', 0), reverse=True)
            highest_price_task = sorted_by_price[0]
            lowest_price_task = sorted_by_price[-1]
            
            price_diff = highest_price_task['price'] - lowest_price_task['price']
            price_diff_percent = (price_diff / lowest_price_task['price']) * 100 if lowest_price_task['price'] > 0 else 0
            
            # Проверка критериев
            if price_diff_percent < self.min_price_difference:
                continue
            
            # Проверка времени выполнения
            time1 = highest_price_task.get('duration_minutes', 10)
            time2 = lowest_price_task.get('duration_minutes', 10)
            time_diff_percent = abs(time1 - time2) / max(time1, time2) * 100
            
            if time_diff_percent > 30:
                continue
            
            # Проверка требований к уникальности
            if self._both_require_high_uniqueness(group):
                continue
            
            # Создать арбитражную возможность
            opportunity = {
                'id': f"arb_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'tasks': group,
                'best_task': highest_price_task,
                'reference_task': lowest_price_task,
                'price_difference': price_diff,
                'price_difference_percent': round(price_diff_percent, 1),
                'potential_profit': price_diff * (len(group) - 1),
                'platforms': [t['platform'] for t in group],
                'found_at': datetime.now().isoformat()
            }
            
            opportunities.append(opportunity)
        
        return opportunities
    
    def _both_require_high_uniqueness(self, tasks: List[Dict]) -> bool:
        """Проверка, требуют ли оба задания 100% уникальность"""
        # Простая эвристика - если тип "complex" на обеих платформах
        complex_count = sum(1 for t in tasks if t.get('type') == 'complex')
        return complex_count >= 2
    
    def set_task_queue(self, task_queue):
        """Установить очередь задач"""
        self.task_queue = task_queue
        logger.info("✅ ArbitrageAgent подключен к TaskQueue")
    
    async def execute_arbitrage(self, opportunity: Dict, use_queue: bool = True) -> Dict:
        """Выполнение арбитражной возможности (через очередь задач)"""
        
        if len(self.stats['active_chains']) >= self.max_active_chains:
            logger.warning(f"⚠️ Достигнут лимит активных цепочек ({self.max_active_chains})")
            return {'success': False, 'reason': 'max_chains_reached'}
        
        # Если включена очередь, добавить задачу в очередь
        if use_queue and hasattr(self, 'task_queue'):
            from core.task_queue import Task, TaskPriority
            
            task_id = f"arbitrage_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
            task = Task(
                task_id=task_id,
                task_type='arbitrage_execution',
                priority=TaskPriority.HIGH,
                payload={'opportunity': opportunity}
            )
            
            if self.task_queue.enqueue(task):
                logger.info(f"✅ Задача арбитража добавлена в очередь: {task_id}")
                return {'success': True, 'task_id': task_id, 'queued': True}
            else:
                logger.error("❌ Не удалось добавить задачу в очередь")
                return {'success': False, 'reason': 'queue_error'}
        
        logger.info(f"💰 Начинаю арбитраж: {opportunity['id']}")
        
        # Выполнить самое дешевое задание (или сгенерировать контент)
        reference_task = opportunity['reference_task']
        
        result = self.executor.execute(reference_task)
        
        if not result.get('success'):
            logger.error(f"❌ Не удалось выполнить базовое задание")
            return {'success': False, 'reason': 'execution_failed'}
        
        # Сохранить результат для реюза
        base_content = result.get('content', '')
        
        # Адаптировать и отправить на остальные платформы
        earnings = 0.0
        executed_tasks = []
        
        for task in opportunity['tasks']:
            if task['id'] == reference_task['id']:
                earnings += task['price']
                executed_tasks.append(task)
                continue
            
            # Адаптировать контент (если необходимо)
            adapted_content = await self._adapt_content(base_content, task['platform'])
            
            # Симуляция отправки
            task_result = {
                'success': True,
                'task_id': task['id'],
                'content': adapted_content,
                'price': task['price']
            }
            
            # Отправить задание
            if self.platform_manager.submit_task(task['id'], task_result):
                earnings += task['price']
                executed_tasks.append(task)
                logger.info(f"✅ Задание {task['id']} выполнено (+{task['price']}₽)")
        
        # Обновить статистику
        self.stats['arbitrage_executed'] += 1
        self.stats['total_earned'] += earnings
        self.stats['today_earned'] += earnings
        
        # Сохранить в историю
        self.history.append({
            'opportunity_id': opportunity['id'],
            'executed_at': datetime.now().isoformat(),
            'tasks_count': len(executed_tasks),
            'total_earned': earnings,
            'platforms': opportunity['platforms']
        })
        self._save_history()
        
        logger.info(f"💰 Арбитраж завершен: заработано {earnings}₽")
        
        return {
            'success': True,
            'earnings': earnings,
            'tasks_executed': len(executed_tasks)
        }
    
    async def _adapt_content(self, content: str, platform: str) -> str:
        """Адаптация контента под требования платформы"""
        # Простая парафразировка
        if not content:
            return ""
        
        # Замена синонимов
        synonyms = {
            'отличный': 'прекрасный',
            'хороший': 'качественный',
            'рекомендую': 'советую',
            'использование': 'применение'
        }
        
        adapted = content
        for old, new in synonyms.items():
            adapted = adapted.replace(old, new)
        
        return adapted
    
    def get_stats(self) -> Dict:
        """Получить статистику арбитража"""
        return {
            'enabled': self.enabled,
            'total_scans': self.stats['total_scans'],
            'duplicates_found': self.stats['duplicates_found'],
            'arbitrage_executed': self.stats['arbitrage_executed'],
            'total_earned': round(self.stats['total_earned'], 2),
            'today_earned': round(self.stats['today_earned'], 2),
            'active_chains': len(self.stats['active_chains']),
            'avg_profit_per_chain': round(
                self.stats['today_earned'] / max(self.stats['arbitrage_executed'], 1), 2
            )
        }
    
    def enable(self):
        """Включить арбитраж"""
        self.enabled = True
        logger.info("✅ Арбитраж включен")
    
    def disable(self):
        """Выключить арбитраж"""
        self.enabled = False
        logger.info("🛑 Арбитраж выключен")
    
    def set_threshold(self, threshold: int):
        """Установить порог разницы в цене"""
        if 10 <= threshold <= 100:
            self.min_price_difference = threshold
            logger.info(f"⚙️ Порог арбитража установлен: {threshold}%")
    
    async def _execute_arbitrage_task(self, payload: Dict) -> Dict:
        """Обработчик задачи арбитража (для воркера)"""
        opportunity = payload.get('opportunity')
        
        # Вызвать синхронное выполнение
        result = await self.execute_arbitrage(opportunity, use_queue=False)
        return result
    
    async def auto_scan_loop(self):
        """Автоматический цикл сканирования"""
        while self.enabled:
            try:
                opportunities = await self.scan_for_duplicates()
                
                for opp in opportunities[:self.max_active_chains]:
                    if self.enabled and len(self.stats['active_chains']) < self.max_active_chains:
                        await self.execute_arbitrage(opp)
                
                await asyncio.sleep(self.scan_interval)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле арбитража: {e}")
                await asyncio.sleep(60)
