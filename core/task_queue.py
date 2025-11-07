
"""
Распределенная очередь задач на Redis с приоритетами и DLQ
Поддерживает: critical (выплаты) > high (арбитраж) > medium (генерация) > low (аналитика)
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
from enum import Enum
import traceback

logger = logging.getLogger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("⚠️ redis не установлен, используется in-memory очередь")


class TaskPriority(Enum):
    """Приоритеты задач"""
    CRITICAL = 4  # Выплаты
    HIGH = 3      # Арбитраж
    MEDIUM = 2    # Генерация контента
    LOW = 1       # Аналитика


class TaskStatus(Enum):
    """Статусы задач"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DEAD_LETTER = "dead_letter"


class Task:
    """Задача в очереди"""
    
    def __init__(self, task_id: str, task_type: str, priority: TaskPriority, 
                 payload: Dict, max_retries: int = 3):
        self.task_id = task_id
        self.task_type = task_type
        self.priority = priority
        self.payload = payload
        self.max_retries = max_retries
        self.retry_count = 0
        self.status = TaskStatus.PENDING
        self.created_at = datetime.now().isoformat()
        self.started_at = None
        self.completed_at = None
        self.error_message = None
        self.worker_id = None
    
    def to_dict(self) -> Dict:
        """Сериализация в словарь"""
        return {
            'task_id': self.task_id,
            'task_type': self.task_type,
            'priority': self.priority.value,
            'payload': self.payload,
            'max_retries': self.max_retries,
            'retry_count': self.retry_count,
            'status': self.status.value,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'error_message': self.error_message,
            'worker_id': self.worker_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        """Десериализация из словаря"""
        task = cls(
            task_id=data['task_id'],
            task_type=data['task_type'],
            priority=TaskPriority(data['priority']),
            payload=data['payload'],
            max_retries=data.get('max_retries', 3)
        )
        task.retry_count = data.get('retry_count', 0)
        task.status = TaskStatus(data.get('status', 'pending'))
        task.created_at = data.get('created_at')
        task.started_at = data.get('started_at')
        task.completed_at = data.get('completed_at')
        task.error_message = data.get('error_message')
        task.worker_id = data.get('worker_id')
        return task


class TaskQueue:
    """Распределенная очередь задач на Redis"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379", 
                 task_timeout: int = 300):
        self.redis_url = redis_url
        self.task_timeout = task_timeout
        self.redis_client = None
        
        # In-memory fallback
        self.in_memory_queues = {
            TaskPriority.CRITICAL: [],
            TaskPriority.HIGH: [],
            TaskPriority.MEDIUM: [],
            TaskPriority.LOW: []
        }
        self.in_memory_dlq = []
        self.in_memory_tasks = {}
        
        self._connect()
        
        # Статистика
        self.stats = {
            'total_enqueued': 0,
            'total_processed': 0,
            'total_failed': 0,
            'total_dead_letter': 0,
            'by_priority': {
                'critical': 0,
                'high': 0,
                'medium': 0,
                'low': 0
            }
        }
        
        logger.info("✅ TaskQueue инициализирована")
    
    def _connect(self):
        """Подключение к Redis"""
        if not REDIS_AVAILABLE:
            logger.warning("⚠️ Используется in-memory очередь (Redis недоступен)")
            return
        
        try:
            self.redis_client = redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=5
            )
            self.redis_client.ping()
            logger.info(f"✅ Подключено к Redis: {self.redis_url}")
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Redis: {e}")
            logger.warning("⚠️ Используется in-memory очередь")
            self.redis_client = None
    
    def enqueue(self, task: Task) -> bool:
        """Добавить задачу в очередь"""
        try:
            if self.redis_client:
                # Redis режим
                queue_key = f"queue:{task.priority.name.lower()}"
                task_key = f"task:{task.task_id}"
                
                # Сохранить задачу
                self.redis_client.set(task_key, json.dumps(task.to_dict()))
                
                # Добавить в очередь с приоритетом
                self.redis_client.zadd(
                    queue_key,
                    {task.task_id: time.time()}
                )
            else:
                # In-memory режим
                self.in_memory_queues[task.priority].append(task)
                self.in_memory_tasks[task.task_id] = task
            
            self.stats['total_enqueued'] += 1
            priority_name = task.priority.name.lower()
            self.stats['by_priority'][priority_name] = \
                self.stats['by_priority'].get(priority_name, 0) + 1
            
            logger.info(f"✅ Задача {task.task_id} добавлена в очередь ({task.priority.name})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка добавления задачи: {e}")
            return False
    
    def dequeue(self, priorities: List[TaskPriority] = None) -> Optional[Task]:
        """Извлечь задачу из очереди (в порядке приоритета)"""
        if priorities is None:
            priorities = [
                TaskPriority.CRITICAL,
                TaskPriority.HIGH,
                TaskPriority.MEDIUM,
                TaskPriority.LOW
            ]
        
        try:
            if self.redis_client:
                # Redis режим
                for priority in priorities:
                    queue_key = f"queue:{priority.name.lower()}"
                    
                    # Получить задачу с наибольшим приоритетом
                    result = self.redis_client.zpopmin(queue_key, 1)
                    
                    if result:
                        task_id = result[0][0]
                        task_key = f"task:{task_id}"
                        task_data = self.redis_client.get(task_key)
                        
                        if task_data:
                            task = Task.from_dict(json.loads(task_data))
                            task.status = TaskStatus.PROCESSING
                            task.started_at = datetime.now().isoformat()
                            
                            # Обновить задачу
                            self.redis_client.set(task_key, json.dumps(task.to_dict()))
                            
                            return task
            else:
                # In-memory режим
                for priority in priorities:
                    if self.in_memory_queues[priority]:
                        task = self.in_memory_queues[priority].pop(0)
                        task.status = TaskStatus.PROCESSING
                        task.started_at = datetime.now().isoformat()
                        return task
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Ошибка извлечения задачи: {e}")
            return None
    
    def complete_task(self, task: Task, result: Any = None):
        """Отметить задачу как выполненную"""
        try:
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now().isoformat()
            
            if self.redis_client:
                task_key = f"task:{task.task_id}"
                self.redis_client.set(task_key, json.dumps(task.to_dict()))
                
                # Переместить в completed
                completed_key = f"completed:{task.task_id}"
                self.redis_client.setex(
                    completed_key,
                    86400,  # TTL 24 часа
                    json.dumps(task.to_dict())
                )
            else:
                self.in_memory_tasks[task.task_id] = task
            
            self.stats['total_processed'] += 1
            logger.info(f"✅ Задача {task.task_id} выполнена")
            
        except Exception as e:
            logger.error(f"❌ Ошибка завершения задачи: {e}")
    
    def fail_task(self, task: Task, error: str):
        """Отметить задачу как проваленную"""
        try:
            task.retry_count += 1
            task.error_message = error
            
            if task.retry_count >= task.max_retries:
                # Переместить в DLQ
                self._move_to_dlq(task)
            else:
                # Вернуть в очередь для повтора
                task.status = TaskStatus.PENDING
                self.enqueue(task)
                logger.warning(f"⚠️ Задача {task.task_id} вернулась в очередь (попытка {task.retry_count}/{task.max_retries})")
            
            self.stats['total_failed'] += 1
            
        except Exception as e:
            logger.error(f"❌ Ошибка обработки провала задачи: {e}")
    
    def _move_to_dlq(self, task: Task):
        """Переместить задачу в dead-letter queue"""
        try:
            task.status = TaskStatus.DEAD_LETTER
            
            if self.redis_client:
                dlq_key = "queue:dead_letter"
                self.redis_client.zadd(
                    dlq_key,
                    {task.task_id: time.time()}
                )
                
                task_key = f"task:{task.task_id}"
                self.redis_client.set(task_key, json.dumps(task.to_dict()))
            else:
                self.in_memory_dlq.append(task)
            
            self.stats['total_dead_letter'] += 1
            logger.error(f"💀 Задача {task.task_id} перемещена в DLQ после {task.retry_count} попыток")
            
        except Exception as e:
            logger.error(f"❌ Ошибка перемещения в DLQ: {e}")
    
    def get_queue_sizes(self) -> Dict[str, int]:
        """Получить размеры очередей"""
        sizes = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'dead_letter': 0
        }
        
        try:
            if self.redis_client:
                for priority in ['critical', 'high', 'medium', 'low']:
                    queue_key = f"queue:{priority}"
                    sizes[priority] = self.redis_client.zcard(queue_key)
                
                sizes['dead_letter'] = self.redis_client.zcard("queue:dead_letter")
            else:
                sizes['critical'] = len(self.in_memory_queues[TaskPriority.CRITICAL])
                sizes['high'] = len(self.in_memory_queues[TaskPriority.HIGH])
                sizes['medium'] = len(self.in_memory_queues[TaskPriority.MEDIUM])
                sizes['low'] = len(self.in_memory_queues[TaskPriority.LOW])
                sizes['dead_letter'] = len(self.in_memory_dlq)
            
        except Exception as e:
            logger.error(f"❌ Ошибка получения размеров очередей: {e}")
        
        return sizes
    
    def get_stats(self) -> Dict:
        """Получить статистику очереди"""
        queue_sizes = self.get_queue_sizes()
        
        return {
            **self.stats,
            'queue_sizes': queue_sizes,
            'total_queued': sum(queue_sizes.values())
        }


class Worker:
    """Воркер для обработки задач из очереди"""
    
    def __init__(self, worker_id: str, task_queue: TaskQueue, 
                 task_handlers: Dict[str, Callable], max_workers: int = 3):
        self.worker_id = worker_id
        self.task_queue = task_queue
        self.task_handlers = task_handlers
        self.max_workers = max_workers
        
        self.is_running = False
        self.current_task = None
        self.tasks_processed = 0
        self.tasks_failed = 0
        
        logger.info(f"✅ Worker {worker_id} инициализирован")
    
    async def start(self):
        """Запустить воркер"""
        self.is_running = True
        logger.info(f"🚀 Worker {self.worker_id} запущен")
        
        while self.is_running:
            try:
                # Получить задачу из очереди
                task = self.task_queue.dequeue()
                
                if task:
                    self.current_task = task
                    task.worker_id = self.worker_id
                    
                    logger.info(f"🔄 Worker {self.worker_id} обрабатывает {task.task_id} ({task.task_type})")
                    
                    # Найти обработчик
                    handler = self.task_handlers.get(task.task_type)
                    
                    if handler:
                        try:
                            # Выполнить задачу
                            result = await handler(task.payload)
                            
                            # Отметить как выполненную
                            self.task_queue.complete_task(task, result)
                            self.tasks_processed += 1
                            
                        except Exception as e:
                            error_msg = f"{str(e)}\n{traceback.format_exc()}"
                            logger.error(f"❌ Ошибка выполнения задачи {task.task_id}: {e}")
                            
                            # Отметить как проваленную
                            self.task_queue.fail_task(task, error_msg)
                            self.tasks_failed += 1
                    else:
                        error_msg = f"Обработчик для типа {task.task_type} не найден"
                        logger.error(f"❌ {error_msg}")
                        self.task_queue.fail_task(task, error_msg)
                        self.tasks_failed += 1
                    
                    self.current_task = None
                else:
                    # Нет задач, подождать
                    await asyncio.sleep(1)
                    
            except Exception as e:
                logger.error(f"❌ Критическая ошибка в воркере {self.worker_id}: {e}")
                await asyncio.sleep(5)
    
    def stop(self):
        """Остановить воркер"""
        self.is_running = False
        logger.info(f"🛑 Worker {self.worker_id} остановлен")
    
    def get_status(self) -> Dict:
        """Получить статус воркера"""
        return {
            'worker_id': self.worker_id,
            'is_running': self.is_running,
            'current_task': self.current_task.task_id if self.current_task else None,
            'tasks_processed': self.tasks_processed,
            'tasks_failed': self.tasks_failed
        }
