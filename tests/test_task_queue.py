
"""
Тесты для распределенной очереди задач
"""

import asyncio
import pytest
from core.task_queue import TaskQueue, Worker, Task, TaskPriority


async def test_enqueue_dequeue():
    """Тест добавления и извлечения задач"""
    queue = TaskQueue()
    
    # Создать задачи с разными приоритетами
    task1 = Task("task1", "test", TaskPriority.LOW, {"data": 1})
    task2 = Task("task2", "test", TaskPriority.CRITICAL, {"data": 2})
    task3 = Task("task3", "test", TaskPriority.HIGH, {"data": 3})
    
    # Добавить в очередь
    assert queue.enqueue(task1)
    assert queue.enqueue(task2)
    assert queue.enqueue(task3)
    
    # Извлечь (должны вернуться в порядке приоритета)
    dequeued1 = queue.dequeue()
    assert dequeued1.task_id == "task2"  # CRITICAL
    
    dequeued2 = queue.dequeue()
    assert dequeued2.task_id == "task3"  # HIGH
    
    dequeued3 = queue.dequeue()
    assert dequeued3.task_id == "task1"  # LOW
    
    print("✅ test_enqueue_dequeue пройден")


async def test_retry_mechanism():
    """Тест механизма повторов"""
    queue = TaskQueue()
    
    task = Task("retry_task", "test", TaskPriority.MEDIUM, {"data": 1}, max_retries=3)
    queue.enqueue(task)
    
    # Первая попытка
    dequeued = queue.dequeue()
    assert dequeued.retry_count == 0
    
    # Провал задачи
    queue.fail_task(dequeued, "Test error")
    
    # Вторая попытка
    dequeued = queue.dequeue()
    assert dequeued.retry_count == 1
    
    # Провал задачи снова
    queue.fail_task(dequeued, "Test error 2")
    
    # Третья попытка
    dequeued = queue.dequeue()
    assert dequeued.retry_count == 2
    
    # Финальный провал -> DLQ
    queue.fail_task(dequeued, "Test error 3")
    
    # Проверить DLQ
    sizes = queue.get_queue_sizes()
    assert sizes['dead_letter'] == 1
    
    print("✅ test_retry_mechanism пройден")


async def test_worker_processing():
    """Тест обработки задач воркером"""
    queue = TaskQueue()
    
    processed_tasks = []
    
    async def test_handler(payload):
        """Тестовый обработчик"""
        processed_tasks.append(payload)
        await asyncio.sleep(0.1)
        return {"status": "ok"}
    
    handlers = {"test": test_handler}
    worker = Worker("test_worker", queue, handlers)
    
    # Добавить задачи
    for i in range(5):
        task = Task(f"task{i}", "test", TaskPriority.MEDIUM, {"index": i})
        queue.enqueue(task)
    
    # Запустить воркер на короткое время
    worker_task = asyncio.create_task(worker.start())
    await asyncio.sleep(1)
    worker.stop()
    
    try:
        await asyncio.wait_for(worker_task, timeout=2)
    except asyncio.TimeoutError:
        pass
    
    # Проверить, что задачи обработаны
    assert len(processed_tasks) == 5
    assert worker.tasks_processed == 5
    
    print("✅ test_worker_processing пройден")


async def test_100_tasks_no_loss():
    """Тест обработки 100 задач без потерь"""
    queue = TaskQueue()
    
    processed_count = [0]
    
    async def counter_handler(payload):
        """Обработчик-счетчик"""
        processed_count[0] += 1
        await asyncio.sleep(0.01)
        return {"processed": payload['id']}
    
    handlers = {"count": counter_handler}
    
    # Создать 3 воркера
    workers = []
    for i in range(3):
        worker = Worker(f"worker{i}", queue, handlers)
        workers.append(worker)
    
    # Добавить 100 задач
    for i in range(100):
        task = Task(
            f"task{i}", 
            "count", 
            TaskPriority.MEDIUM, 
            {"id": i}
        )
        queue.enqueue(task)
    
    # Запустить воркеры
    worker_tasks = []
    for worker in workers:
        task = asyncio.create_task(worker.start())
        worker_tasks.append(task)
    
    # Ждать обработки всех задач
    timeout = 30
    start_time = asyncio.get_event_loop().time()
    
    while processed_count[0] < 100:
        if asyncio.get_event_loop().time() - start_time > timeout:
            break
        await asyncio.sleep(0.1)
    
    # Остановить воркеры
    for worker in workers:
        worker.stop()
    
    for task in worker_tasks:
        try:
            await asyncio.wait_for(task, timeout=2)
        except asyncio.TimeoutError:
            pass
    
    # Проверить результаты
    assert processed_count[0] == 100, f"Обработано {processed_count[0]}/100 задач"
    
    total_processed = sum(w.tasks_processed for w in workers)
    assert total_processed == 100
    
    stats = queue.get_stats()
    assert stats['total_processed'] == 100
    
    print(f"✅ test_100_tasks_no_loss пройден: обработано {processed_count[0]} задач")


async def main():
    """Запуск всех тестов"""
    print("\n" + "="*60)
    print("🧪 Запуск тестов TaskQueue")
    print("="*60 + "\n")
    
    await test_enqueue_dequeue()
    await test_retry_mechanism()
    await test_worker_processing()
    await test_100_tasks_no_loss()
    
    print("\n" + "="*60)
    print("✅ Все тесты пройдены успешно!")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
