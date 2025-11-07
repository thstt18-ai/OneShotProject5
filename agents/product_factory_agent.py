
"""
AI Product Factory Agent v1.0
Автоматическое создание и продажа цифровых продуктов на маркетплейсах
"""

import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
import json
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from google import genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


class ProductFactoryAgent:
    """Агент для создания и продажи цифровых продуктов"""
    
    def __init__(self, content_generator=None):
        self.content_generator = content_generator
        
        # Конфигурация
        self.enabled = False
        self.max_active_products = 5
        self.min_price = 200  # минимальная цена
        self.min_uniqueness = 90  # минимальная уникальность
        
        # Типы продуктов
        self.product_types = {
            'excel': {'name': 'Excel шаблоны', 'base_price': 300},
            'python': {'name': 'Python скрипты', 'base_price': 500},
            'pdf': {'name': 'PDF гайды', 'base_price': 400},
            'checklist': {'name': 'Чек-листы', 'base_price': 250}
        }
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'active_products': 0,
            'total_sales': 0,
            'today_sales': 0,
            'today_income': 0.0,
            'total_income': 0.0
        }
        
        # История
        self.history_file = Path('data/products_history.json')
        self.history_file.parent.mkdir(exist_ok=True)
        self.history = self._load_history()
        
        # Активные продукты
        self.active_products = []
        
        # AI модель
        self.ai_model = None
        if GENAI_AVAILABLE and content_generator and content_generator.model:
            self.ai_model = content_generator.model
        
        logger.info("✅ ProductFactoryAgent инициализирован")
    
    def _load_history(self) -> List[Dict]:
        """Загрузка истории продуктов"""
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_history(self):
        """Сохранение истории"""
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history[-1000:], f, ensure_ascii=False, indent=2)
    
    async def analyze_trends(self, marketplace: str = 'kwork') -> List[Dict]:
        """Анализ трендов на маркетплейсе"""
        logger.info(f"🔍 Анализ трендов на {marketplace}...")
        
        # Симуляция анализа (в реальной версии - парсинг)
        trends = [
            {'keyword': 'excel шаблоны', 'demand': 85, 'avg_price': 350},
            {'keyword': 'python скрипты', 'demand': 72, 'avg_price': 550},
            {'keyword': 'pdf гайды', 'demand': 68, 'avg_price': 420},
            {'keyword': 'чек-листы', 'demand': 55, 'avg_price': 280}
        ]
        
        logger.info(f"✅ Найдено {len(trends)} трендов")
        return trends
    
    def set_task_queue(self, task_queue):
        """Установить очередь задач"""
        self.task_queue = task_queue
        logger.info("✅ ProductFactoryAgent подключен к TaskQueue")
    
    async def create_product(self, product_type: str, title: str, use_queue: bool = True) -> Dict:
        """Создание продукта с помощью AI (через очередь задач)"""
        logger.info(f"🏭 Создание продукта: {product_type} - {title}")
        
        if not self.ai_model:
            return {'success': False, 'error': 'AI модель недоступна'}
        
        if len(self.active_products) >= self.max_active_products:
            return {'success': False, 'error': 'Достигнут лимит активных продуктов'}
        
        # Если включена очередь, добавить задачу в очередь
        if use_queue and hasattr(self, 'task_queue'):
            from core.task_queue import Task, TaskPriority
            
            task_id = f"product_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
            task = Task(
                task_id=task_id,
                task_type='product_generation',
                priority=TaskPriority.MEDIUM,
                payload={
                    'product_type': product_type,
                    'title': title
                }
            )
            
            if self.task_queue.enqueue(task):
                logger.info(f"✅ Задача создания продукта добавлена в очередь: {task_id}")
                return {'success': True, 'task_id': task_id, 'queued': True}
            else:
                logger.error("❌ Не удалось добавить задачу в очередь")
                return {'success': False, 'error': 'Ошибка добавления в очередь'}
        
        # Синхронное выполнение
        try:
            # Генерация контента в зависимости от типа
            if product_type == 'excel':
                content = await self._generate_excel_template(title)
            elif product_type == 'python':
                content = await self._generate_python_script(title)
            elif product_type == 'pdf':
                content = await self._generate_pdf_guide(title)
            elif product_type == 'checklist':
                content = await self._generate_checklist(title)
            else:
                return {'success': False, 'error': 'Неизвестный тип продукта'}
            
            # Проверка уникальности
            uniqueness = await self._check_uniqueness(content)
            
            if uniqueness < self.min_uniqueness:
                logger.warning(f"⚠️ Уникальность слишком низкая: {uniqueness}%")
                return {'success': False, 'error': f'Уникальность {uniqueness}% < {self.min_uniqueness}%'}
            
            # Создание продукта
            product = {
                'id': f"prod_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'type': product_type,
                'title': title,
                'content': content,
                'uniqueness': uniqueness,
                'price': self._calculate_price(product_type),
                'created_at': datetime.now().isoformat(),
                'status': 'draft'
            }
            
            self.active_products.append(product)
            self.stats['total_products'] += 1
            self.stats['active_products'] = len(self.active_products)
            
            logger.info(f"✅ Продукт создан: {product['id']}")
            return {'success': True, 'product': product}
            
        except Exception as e:
            logger.error(f"❌ Ошибка создания продукта: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _execute_product_generation(self, payload: Dict) -> Dict:
        """Обработчик задачи генерации продукта (для воркера)"""
        product_type = payload.get('product_type')
        title = payload.get('title')
        
        # Вызвать синхронное создание
        result = await self.create_product(product_type, title, use_queue=False)
        return result
    
    async def _generate_excel_template(self, title: str) -> str:
        """Генерация Excel шаблона"""
        prompt = f"""
Создай детальное описание Excel шаблона "{title}".
Включи:
- Назначение и применение
- Список листов и их содержимое
- Формулы и функции
- Форматирование и стили
- Инструкцию по использованию

Сделай описание уникальным и полезным (минимум 500 слов).
"""
        response = self.ai_model.generate_content(prompt)
        return response.text
    
    async def _generate_python_script(self, title: str) -> str:
        """Генерация Python скрипта"""
        prompt = f"""
Создай полноценный Python скрипт для "{title}".
Включи:
- Полный рабочий код
- Docstrings и комментарии
- Обработку ошибок
- Примеры использования
- README с инструкцией

Код должен быть качественным и уникальным.
"""
        response = self.ai_model.generate_content(prompt)
        return response.text
    
    async def _generate_pdf_guide(self, title: str) -> str:
        """Генерация PDF гайда"""
        prompt = f"""
Создай подробный гайд на тему "{title}".
Структура (минимум 50 страниц контента):
- Введение
- 10+ глав с подробным содержанием
- Примеры и кейсы
- Чек-листы и шаблоны
- Заключение и ресурсы

Сделай контент уникальным, структурированным и полезным.
"""
        response = self.ai_model.generate_content(prompt)
        return response.text
    
    async def _generate_checklist(self, title: str) -> str:
        """Генерация чек-листа"""
        prompt = f"""
Создай детальный чек-лист "{title}".
Включи:
- 50+ пунктов
- Группировку по категориям
- Описание каждого пункта
- Советы и рекомендации
- Визуальное оформление (структура)

Сделай чек-лист практичным и уникальным.
"""
        response = self.ai_model.generate_content(prompt)
        return response.text
    
    async def _check_uniqueness(self, content: str) -> float:
        """Проверка уникальности контента"""
        # Симуляция (в реальной версии - API plagiat.ru)
        import random
        uniqueness = random.uniform(85.0, 98.0)
        logger.info(f"🔍 Уникальность: {uniqueness:.1f}%")
        return uniqueness
    
    def _calculate_price(self, product_type: str) -> float:
        """Расчет цены на основе типа и конкурентов"""
        base_price = self.product_types.get(product_type, {}).get('base_price', 300)
        
        # Добавляем небольшую вариацию
        import random
        variation = random.uniform(0.9, 1.2)
        price = base_price * variation
        
        return max(price, self.min_price)
    
    async def publish_product(self, product_id: str, marketplace: str = 'kwork') -> Dict:
        """Публикация продукта на маркетплейсе"""
        product = next((p for p in self.active_products if p['id'] == product_id), None)
        
        if not product:
            return {'success': False, 'error': 'Продукт не найден'}
        
        logger.info(f"📤 Публикация продукта {product_id} на {marketplace}...")
        
        # Симуляция публикации (в реальной версии - API маркетплейса)
        product['status'] = 'published'
        product['marketplace'] = marketplace
        product['published_at'] = datetime.now().isoformat()
        
        # Добавить watermark
        product['watermarked'] = True
        
        self._save_history()
        
        logger.info(f"✅ Продукт опубликован: {product['title']}")
        return {'success': True, 'product': product}
    
    async def process_sale(self, product_id: str) -> Dict:
        """Обработка продажи и автоматическая доставка"""
        product = next((p for p in self.active_products if p['id'] == product_id), None)
        
        if not product or product['status'] != 'published':
            return {'success': False, 'error': 'Продукт недоступен'}
        
        logger.info(f"💰 Обработка продажи: {product['title']}")
        
        # Статистика
        self.stats['total_sales'] += 1
        self.stats['today_sales'] += 1
        self.stats['today_income'] += product['price']
        self.stats['total_income'] += product['price']
        
        # Сохранить в историю
        self.history.append({
            'product_id': product_id,
            'title': product['title'],
            'price': product['price'],
            'sold_at': datetime.now().isoformat()
        })
        self._save_history()
        
        # Автоматическая доставка (симуляция)
        logger.info(f"📧 Файл автоматически доставлен покупателю")
        
        return {
            'success': True,
            'product': product,
            'earnings': product['price']
        }
    
    def get_stats(self) -> Dict:
        """Получить статистику фабрики"""
        return {
            'enabled': self.enabled,
            'total_products': self.stats['total_products'],
            'active_products': self.stats['active_products'],
            'total_sales': self.stats['total_sales'],
            'today_sales': self.stats['today_sales'],
            'today_income': round(self.stats['today_income'], 2),
            'total_income': round(self.stats['total_income'], 2),
            'avg_price': round(
                self.stats['total_income'] / max(self.stats['total_sales'], 1), 2
            )
        }
    
    def get_products(self, status: str = 'all') -> List[Dict]:
        """Получить список продуктов"""
        if status == 'all':
            return self.active_products
        return [p for p in self.active_products if p['status'] == status]
    
    def enable(self):
        """Включить фабрику"""
        self.enabled = True
        logger.info("✅ Product Factory включена")
    
    def disable(self):
        """Выключить фабрику"""
        self.enabled = False
        logger.info("🛑 Product Factory выключена")
