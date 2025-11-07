import logging
import os
import json
import asyncio
from typing import Dict, Optional

logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("⚠️ google-generativeai не установлен")


class ContentGenerator:
    """Генератор контента через Gemini AI"""
    
    def __init__(self, settings_path='config/settings.json'):
        # Graceful degradation - работаем даже без конфига
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.warning(f"⚠️ Не удалось загрузить {settings_path}: {e}, используются defaults")
            self.settings = {}
        
        self.ai_settings = self.settings.get('ai', {})
        self.model_name = self.ai_settings.get('gemini_model', 'gemini-1.5-pro')
        
        api_key = os.getenv('GEMINI_API_KEY', '')
        
        if not GENAI_AVAILABLE:
            logger.warning("⚠️ google-generativeai не установлен, работаем в демо-режиме")
            self.model = None
            return
        
        if not api_key:
            logger.warning("⚠️ GEMINI_API_KEY не настроен, используется демо-режим")
            self.model = None
        else:
            try:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel(self.model_name)
                logger.info(f"✅ ContentGenerator инициализирован ({self.model_name})")
            except Exception as e:
                logger.error(f"❌ Ошибка инициализации Gemini: {e}, переход в демо-режим")
                self.model = None
    
    async def generate_content(self, task: Dict) -> str:
        """Сгенерировать контент для задания (async)"""
        try:
            task_title = task.get('title', '')
            task_type = task.get('type', 'medium')
            
            if not self.model:
                logger.warning("⚠️ Gemini недоступен, используется шаблон")
                return self._generate_template_content(task)
            
            prompt = self._create_prompt(task)
            
            logger.info("🧠 Генерация контента через Gemini AI...")
            
            # Запускаем в executor чтобы не блокировать event loop
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            content = response.text
            
            logger.info(f"✅ Контент сгенерирован ({len(content)} символов)")
            return content
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации контента: {e}")
            return self._generate_template_content(task)
    
    def _create_prompt(self, task: Dict) -> str:
        """Создать промпт для Gemini"""
        task_title = task.get('title', 'Выполнить задание')
        task_description = task.get('description', 'Нужен качественный контент')
        
        prompt = f"""
Ты - профессиональный копирайтер. Создай качественный уникальный контент для следующего задания:

Задание: {task_title}
Описание: {task_description}

Требования:
- Уникальность >90%
- Естественный стиль написания
- Грамотный русский язык
- Релевантность теме
- Объем: 300-500 символов

Создай контент:
"""
        
        return prompt
    
    def _generate_template_content(self, task: Dict) -> str:
        """Сгенерировать контент по шаблону (без AI)"""
        task_title = task.get('title', 'Выполнение задания')
        
        templates = [
            f"Отличное {task_title.lower()}! Качественно выполненная работа с вниманием к деталям. Рекомендую!",
            f"Прекрасный опыт использования. {task_title} выполнено профессионально и в срок.",
            f"Высокое качество работы. {task_title} соответствует всем требованиям и ожиданиям.",
        ]
        
        import random
        content = random.choice(templates)
        
        logger.info("📝 Использован шаблонный контент")
        return content
    
    def generate_review(self, product_name: str, rating: int = 5) -> str:
        """Сгенерировать отзыв"""
        try:
            if not self.model:
                return f"Отличный {product_name}! Рекомендую! Оценка: {rating}/5"
            
            prompt = f"""
Напиши естественный положительный отзыв на русском языке о продукте "{product_name}".
Оценка: {rating} из 5 звезд.
Отзыв должен быть уникальным, от 150 до 250 символов.
Пиши как реальный пользователь, без спама.
"""
            
            response = self.model.generate_content(prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации отзыва: {e}")
            return f"Отличный {product_name}! Качественный продукт, рекомендую!"
    
    def generate_comment(self, topic: str, sentiment: str = 'positive') -> str:
        """Сгенерировать комментарий"""
        try:
            if not self.model:
                return f"Интересная тема! Спасибо за информацию о {topic}."
            
            prompt = f"""
Напиши короткий {sentiment} комментарий на русском языке по теме "{topic}".
Длина: 50-100 символов.
Стиль: естественный, дружелюбный.
"""
            
            response = self.model.generate_content(prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации комментария: {e}")
            return f"Интересно! {topic} - актуальная тема."
