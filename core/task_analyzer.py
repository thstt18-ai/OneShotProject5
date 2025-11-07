import logging
from typing import List, Dict
import json

logger = logging.getLogger(__name__)


class TaskAnalyzer:
    """Анализатор заданий для оптимизации выбора с Dynamic Pricing"""
    
    def __init__(self, settings_path='config/settings.json'):
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.warning(f"⚠️ Ошибка загрузки {settings_path}: {e}, используются defaults")
            self.settings = {}
        
        self.complexity_weights = {
            'simple': 1.5,
            'medium': 1.2,
            'complex': 1.0
        }
        
        self.dynamic_pricing_enabled = True
        self.pricing_adjustments = {
            'high_rating_bonus': 1.15,
            'fast_response_bonus': 1.20,
            'low_competition_bonus': 1.30,
            'completed_100plus_bonus': 1.25
        }
        
        logger.info("✅ TaskAnalyzer с Dynamic Pricing инициализирован")
    
    def filter_tasks(self, tasks: List[Dict], max_tasks: int = 10) -> List[Dict]:
        """Фильтровать и сортировать задания по приоритету"""
        try:
            if not tasks:
                return []
            
            scored_tasks = []
            
            for task in tasks:
                score = self._calculate_task_score(task)
                scored_tasks.append({
                    **task,
                    'priority_score': score
                })
            
            sorted_tasks = sorted(scored_tasks, key=lambda x: x['priority_score'], reverse=True)
            
            top_tasks = sorted_tasks[:max_tasks]
            
            logger.info(f"📊 Отфильтровано {len(top_tasks)} лучших заданий из {len(tasks)}")
            
            return top_tasks
            
        except Exception as e:
            logger.error(f"❌ Ошибка фильтрации заданий: {e}")
            return tasks[:max_tasks]
    
    def _calculate_task_score(self, task: Dict) -> float:
        """Рассчитать приоритет задания"""
        try:
            price = task.get('price', 0)
            duration = task.get('duration_minutes', 10)
            complexity = task.get('complexity', 5)
            task_type = task.get('type', 'medium')
            
            price_per_minute = price / max(duration, 1)
            
            complexity_weight = self.complexity_weights.get(task_type, 1.0)
            
            difficulty_penalty = 1 - (complexity / 20)
            
            score = price_per_minute * complexity_weight * (0.5 + difficulty_penalty * 0.5)
            
            return score
            
        except Exception as e:
            logger.error(f"❌ Ошибка расчета приоритета: {e}")
            return 0.0
    
    def analyze_task_complexity(self, task: Dict) -> str:
        """Определить уровень сложности задания"""
        complexity = task.get('complexity', 5)
        
        if complexity <= 3:
            return 'simple'
        elif complexity <= 7:
            return 'medium'
        else:
            return 'complex'
    
    def should_execute_task(self, task: Dict) -> bool:
        """Определить, стоит ли выполнять задание"""
        try:
            price = task.get('price', 0)
            complexity = task.get('complexity', 5)
            
            if price < 5:
                logger.debug(f"❌ Задание отклонено: цена слишком низкая ({price}₽)")
                return False
            
            if complexity > 9:
                logger.debug(f"⚠️ Задание {task.get('id')} очень сложное, требуется AI")
                return True
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка анализа задания: {e}")
            return False
    
    def estimate_execution_time(self, task: Dict) -> int:
        """Оценить время выполнения в минутах"""
        try:
            complexity = task.get('complexity', 5)
            task_type = task.get('type', 'medium')
            
            base_time = task.get('duration_minutes', 10)
            
            if task_type == 'simple':
                return int(base_time * 0.7)
            elif task_type == 'complex':
                return int(base_time * 1.5)
            
            return base_time
            
        except Exception as e:
            logger.error(f"❌ Ошибка оценки времени: {e}")
            return 10
    
    def calculate_dynamic_price_adjustment(self, platform_stats: Dict) -> float:
        """
        Рассчитать динамическую корректировку цены на основе статистики
        
        Args:
            platform_stats: Статистика платформы (рейтинг, задания, конкуренция)
            
        Returns:
            float: Множитель для цены (1.0 - 1.50)
        """
        if not self.dynamic_pricing_enabled:
            return 1.0
        
        multiplier = 1.0
        
        if platform_stats.get('my_rating', 0) > 4.8:
            multiplier *= self.pricing_adjustments['high_rating_bonus']
            logger.debug(f"➕ Бонус за высокий рейтинг: +{(self.pricing_adjustments['high_rating_bonus'] - 1) * 100:.0f}%")
        
        if platform_stats.get('total_completed', 0) > 100:
            multiplier *= self.pricing_adjustments['completed_100plus_bonus']
            logger.debug(f"➕ Бонус за 100+ заданий: +{(self.pricing_adjustments['completed_100plus_bonus'] - 1) * 100:.0f}%")
        
        if platform_stats.get('avg_response_time_minutes', 999) < 2:
            multiplier *= self.pricing_adjustments['fast_response_bonus']
            logger.debug(f"➕ Бонус за быстрый ответ: +{(self.pricing_adjustments['fast_response_bonus'] - 1) * 100:.0f}%")
        
        if platform_stats.get('competitors_online', 999) < 5:
            multiplier *= self.pricing_adjustments['low_competition_bonus']
            logger.debug(f"➕ Бонус за низкую конкуренцию: +{(self.pricing_adjustments['low_competition_bonus'] - 1) * 100:.0f}%")
        
        return min(multiplier, 1.50)
    
    def adjust_task_price_dynamically(self, task: Dict, platform_stats: Dict) -> Dict:
        """
        Автоматически скорректировать цену задания на основе условий
        
        Args:
            task: Задание
            platform_stats: Статистика платформы
            
        Returns:
            dict: Задание с обновленной ценой
        """
        original_price = task.get('price', 0)
        adjustment = self.calculate_dynamic_price_adjustment(platform_stats)
        
        if adjustment > 1.0:
            task['price'] = round(original_price * adjustment, 2)
            task['original_price'] = original_price
            task['price_adjustment'] = adjustment
            logger.info(f"💰 Цена скорректирована: {original_price}₽ → {task['price']}₽ (x{adjustment:.2f})")
        
        return task
    
    def get_best_platform(self, tasks: List[Dict]) -> str:
        """Определить наиболее выгодную платформу"""
        try:
            if not tasks:
                return ""
            
            platform_earnings = {}
            
            for task in tasks:
                platform = task.get('platform', '')
                price = task.get('price', 0)
                
                if platform not in platform_earnings:
                    platform_earnings[platform] = 0
                
                platform_earnings[platform] += price
            
            best_platform = max(platform_earnings, key=platform_earnings.get)
            
            logger.info(f"💰 Лучшая платформа: {best_platform}")
            return best_platform
            
        except Exception as e:
            logger.error(f"❌ Ошибка определения лучшей платформы: {e}")
            return ""
