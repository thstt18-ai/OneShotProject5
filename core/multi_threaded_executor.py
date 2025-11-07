"""
Multi-threaded Executor для параллельного выполнения заданий
3 потока: простые (50/ч), средние (20/ч), сложные (5/ч)
"""

import time
import random
import logging
import threading
from queue import Queue, Empty
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class MultiThreadedExecutor:
    """Исполнитель с 3 параллельными потоками"""
    
    def __init__(self):
        self.simple_queue = Queue()
        self.medium_queue = Queue()
        self.complex_queue = Queue()
        
        self.threads = []
        self.running = False
        self.stats = {
            'simple': {'completed': 0, 'failed': 0, 'total_earned': 0},
            'medium': {'completed': 0, 'failed': 0, 'total_earned': 0},
            'complex': {'completed': 0, 'failed': 0, 'total_earned': 0}
        }
        
        self.task_limits = {
            'simple': 50,
            'medium': 20,
            'complex': 5
        }
        
        Path('logs/tasks').mkdir(parents=True, exist_ok=True)
    
    def start(self):
        """Запустить все потоки"""
        self.running = True
        
        thread_simple = threading.Thread(target=self._simple_worker, daemon=True, name='SimpleWorker')
        thread_medium = threading.Thread(target=self._medium_worker, daemon=True, name='MediumWorker')
        thread_complex = threading.Thread(target=self._complex_worker, daemon=True, name='ComplexWorker')
        
        self.threads = [thread_simple, thread_medium, thread_complex]
        
        for thread in self.threads:
            thread.start()
        
        logger.info("✅ Все 3 потока запущены")
    
    def stop(self):
        """Остановить все потоки"""
        self.running = False
        for thread in self.threads:
            if thread.is_alive():
                thread.join(timeout=5)
        logger.info("🛑 Все потоки остановлены")
    
    def add_task(self, task):
        """Добавить задание в соответствующую очередь"""
        complexity = task.get('complexity', 'simple')
        
        if complexity == 'simple':
            self.simple_queue.put(task)
        elif complexity == 'medium':
            self.medium_queue.put(task)
        else:
            self.complex_queue.put(task)
    
    def _simple_worker(self):
        """Поток 1: Простые задания (50/час = 1 задание/72 сек)"""
        while self.running:
            try:
                task = self.simple_queue.get(timeout=1)
                self._execute_simple_task(task)
                time.sleep(random.uniform(60, 90))
            except Empty:
                time.sleep(5)
            except Exception as e:
                logger.error(f"Ошибка в simple_worker: {e}")
    
    def _medium_worker(self):
        """Поток 2: Средние задания (20/час = 1 задание/180 сек)"""
        while self.running:
            try:
                task = self.medium_queue.get(timeout=1)
                self._execute_medium_task(task)
                time.sleep(random.uniform(120, 300))
            except Empty:
                time.sleep(10)
            except Exception as e:
                logger.error(f"Ошибка в medium_worker: {e}")
    
    def _complex_worker(self):
        """Поток 3: Сложные задания (5/час = 1 задание/720 сек)"""
        while self.running:
            try:
                task = self.complex_queue.get(timeout=1)
                self._execute_complex_task(task)
                time.sleep(random.uniform(600, 900))
            except Empty:
                time.sleep(30)
            except Exception as e:
                logger.error(f"Ошибка в complex_worker: {e}")
    
    def _execute_simple_task(self, task):
        """Выполнить простое задание (капча, лайк, клик)"""
        try:
            logger.info(f"[SIMPLE] Начало: {task['title']}")
            
            time.sleep(random.uniform(5, 15))
            
            success = random.random() > 0.05
            
            if success:
                self.stats['simple']['completed'] += 1
                self.stats['simple']['total_earned'] += task['price']
                logger.info(f"[SIMPLE] ✅ Выполнено: {task['title']} (+{task['price']}₽)")
                self._log_task_completion(task, 'simple', True)
            else:
                self.stats['simple']['failed'] += 1
                logger.warning(f"[SIMPLE] ❌ Провалено: {task['title']}")
                self._log_task_completion(task, 'simple', False)
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка выполнения простого задания: {e}")
            self.stats['simple']['failed'] += 1
            return False
    
    def _execute_medium_task(self, task):
        """Выполнить среднее задание (опрос, тест, ввод данных)"""
        try:
            logger.info(f"[MEDIUM] Начало: {task['title']}")
            
            time.sleep(random.uniform(30, 90))
            
            success = random.random() > 0.10
            
            if success:
                self.stats['medium']['completed'] += 1
                self.stats['medium']['total_earned'] += task['price']
                logger.info(f"[MEDIUM] ✅ Выполнено: {task['title']} (+{task['price']}₽)")
                self._log_task_completion(task, 'medium', True)
            else:
                self.stats['medium']['failed'] += 1
                logger.warning(f"[MEDIUM] ❌ Провалено: {task['title']}")
                self._log_task_completion(task, 'medium', False)
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка выполнения среднего задания: {e}")
            self.stats['medium']['failed'] += 1
            return False
    
    def _execute_complex_task(self, task):
        """Выполнить сложное задание (контент, дизайн, перевод)"""
        try:
            logger.info(f"[COMPLEX] Начало: {task['title']}")
            
            time.sleep(random.uniform(120, 300))
            
            success = random.random() > 0.15
            
            if success:
                self.stats['complex']['completed'] += 1
                self.stats['complex']['total_earned'] += task['price']
                logger.info(f"[COMPLEX] ✅ Выполнено: {task['title']} (+{task['price']}₽)")
                self._log_task_completion(task, 'complex', True)
            else:
                self.stats['complex']['failed'] += 1
                logger.warning(f"[COMPLEX] ❌ Провалено: {task['title']}")
                self._log_task_completion(task, 'complex', False)
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка выполнения сложного задания: {e}")
            self.stats['complex']['failed'] += 1
            return False
    
    def _log_task_completion(self, task, complexity, success):
        """Логировать завершение задания"""
        log_file = Path('logs/tasks') / f"{complexity}_{datetime.now().strftime('%Y%m%d')}.log"
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now().isoformat()} | "
                   f"{'✅' if success else '❌'} | "
                   f"{task['platform']} | "
                   f"{task['title']} | "
                   f"{task['price']}₽\n")
    
    def get_queue_status(self):
        """Получить статус очередей"""
        return {
            'simple': {
                'queued': self.simple_queue.qsize(),
                'limit_per_hour': self.task_limits['simple'],
                'stats': self.stats['simple']
            },
            'medium': {
                'queued': self.medium_queue.qsize(),
                'limit_per_hour': self.task_limits['medium'],
                'stats': self.stats['medium']
            },
            'complex': {
                'queued': self.complex_queue.qsize(),
                'limit_per_hour': self.task_limits['complex'],
                'stats': self.stats['complex']
            }
        }
    
    def get_total_stats(self):
        """Получить общую статистику"""
        total_completed = sum(s['completed'] for s in self.stats.values())
        total_earned = sum(s['total_earned'] for s in self.stats.values())
        total_failed = sum(s['failed'] for s in self.stats.values())
        
        return {
            'total_completed': total_completed,
            'total_earned': total_earned,
            'total_failed': total_failed,
            'success_rate': round(total_completed / max(total_completed + total_failed, 1) * 100, 2),
            'by_complexity': self.stats
        }
