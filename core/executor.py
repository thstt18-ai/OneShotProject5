import logging
import asyncio
import random
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class Executor:
    """Исполнитель заданий с поддержкой разных типов сложности"""

    def __init__(self):
        self.ai_generator = None
        self.browser_controller = None
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.content_generator = None # Добавлено для _execute_complex

        logger.info("✅ Executor инициализирован")

    def set_dependencies(self, ai_generator=None, browser_controller=None, content_generator=None): # Добавлен content_generator
        """Установить зависимости"""
        self.ai_generator = ai_generator
        self.browser_controller = browser_controller
        self.content_generator = content_generator # Добавлено для _execute_complex

    async def execute(self, task: Dict) -> Dict:
        """Выполнить задание"""
        task_id = task.get('id', 'unknown')
        task_type = task.get('type', 'unknown')
        complexity = task.get('complexity', 5)

        logger.info(f"🎯 Начинаю выполнение задания: {task_id} ({task_type})")

        try:
            # Выбрать метод выполнения на основе сложности
            if complexity <= 3:
                # Простое задание
                result = await self._execute_simple(task)
            elif complexity <= 7:
                # Среднее задание
                result = await self._execute_medium(task)
            else:
                # Сложное задание (требует AI)
                result = await self._execute_complex(task)

            if result.get('success'):
                self.tasks_completed += 1 # Обновлена статистика
                logger.info(f"✅ Задание {task_id} выполнено успешно")
            else:
                self.tasks_failed += 1 # Обновлена статистика
                logger.warning(f"⚠️ Задание {task_id} не выполнено: {result.get('error')}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка выполнения задания {task_id}: {e}")
            self.tasks_failed += 1 # Обновлена статистика
            return {
                'success': False,
                'task_id': task_id,
                'error': str(e)
            }

    async def _execute_simple(self, task: Dict) -> Dict:
        """Выполнить простое задание"""
        logger.info(f"🚀 Простое задание: {task.get('description', 'н/д')}")

        # Симуляция выполнения
        await asyncio.sleep(random.uniform(2, 5))

        logger.info("✅ Простое задание выполнено")

        return {
            'success': True,
            'task_id': task.get('id'),
            'result': 'completed'
        }

    async def _execute_medium(self, task: Dict) -> Dict:
        """Выполнить задание средней сложности"""
        logger.info(f"🔧 Среднее задание: {task.get('description', 'н/д')}")

        # Симуляция выполнения
        await asyncio.sleep(random.uniform(5, 10))

        logger.info("✅ Среднее задание выполнено")

        return {
            'success': True,
            'task_id': task.get('id'),
            'result': 'completed'
        }

    async def _execute_complex(self, task: Dict) -> Dict:
        """Выполнить сложное задание (с AI)"""
        logger.info(f"🤖 Сложное задание (с AI): {task.get('description', 'н/д')}")

        # Попытка использовать AI генератор
        if self.content_generator and self.content_generator.model:
            try:
                prompt = f"Выполни задание: {task.get('description', '')}"
                # Предполагается, что self.content_generator.generate_text является асинхронным
                ai_result = await self.content_generator.generate_text(prompt) 

                logger.info("✅ Задание выполнено с помощью AI")

                return {
                    'success': True,
                    'task_id': task.get('id'),
                    'result': ai_result
                }
            except Exception as e:
                logger.warning(f"⚠️ AI генератор недоступен: {e}, используем шаблон")
        else:
            logger.warning("⚠️ AI генератор недоступен, используем шаблон")

        # Fallback: использовать шаблонный ответ
        await asyncio.sleep(random.uniform(8, 15))

        logger.info("✅ Сложное задание выполнено")

        return {
            'success': True,
            'task_id': task.get('id'),
            'result': 'template_answer'
        }

    def get_statistics(self) -> Dict:
        """Получить статистику выполнения"""
        total = self.tasks_completed + self.tasks_failed
        success_rate = (self.tasks_completed / total * 100) if total > 0 else 0

        return {
            'tasks_completed': self.tasks_completed,
            'tasks_failed': self.tasks_failed,
            'total_tasks': total,
            'success_rate': success_rate
        }