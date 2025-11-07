
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
from pathlib import Path

logger = logging.getLogger(__name__)

class ReputationAgent:
    """AI-агент для управления репутацией и общения с заказчиками"""
    
    def __init__(self, content_generator=None):
        self.content_generator = content_generator
        self.enabled = True
        
        # Статистика
        self.stats = {
            'total_messages': 0,
            'auto_replies': 0,
            'disputes_resolved': 0,
            'reviews_collected': 0,
            'bans_appealed': 0,
            'today_messages': 0,
            'avg_response_time': 0
        }
        
        # Рейтинги по платформам
        self.ratings = {
            'taskpay': 4.5,
            'yandex_toloka': 4.5,
            'kwork': 4.5,
            'vktarget': 4.5,
            'twocaptcha': 4.5
        }
        
        # История сообщений (для ограничения 3 сообщения/день)
        self.message_history = {}
        
        # Непрочитанные сообщения
        self.unread_messages = []
        
        # Настройки
        self.max_messages_per_day = 3
        self.review_request_delay_hours = 24
        self.no_response_timeout_hours = 48
        self.target_rating = 4.9
        
        logger.info("✅ ReputationAgent инициализирован")
    
    def enable(self):
        """Включить агента"""
        self.enabled = True
        logger.info("✅ ReputationAgent включен")
    
    def disable(self):
        """Выключить агента"""
        self.enabled = False
        logger.info("🛑 ReputationAgent выключен")
    
    def get_stats(self) -> Dict:
        """Получить статистику"""
        return {
            'enabled': self.enabled,
            'total_messages': self.stats['total_messages'],
            'auto_replies': self.stats['auto_replies'],
            'disputes_resolved': self.stats['disputes_resolved'],
            'reviews_collected': self.stats['reviews_collected'],
            'bans_appealed': self.stats['bans_appealed'],
            'today_messages': self.stats['today_messages'],
            'avg_response_time': self.stats['avg_response_time'],
            'ratings': self.ratings,
            'unread_count': len(self.unread_messages)
        }
    
    async def generate_response(self, message: str, context: Dict) -> List[str]:
        """
        Генерировать 3 варианта ответа на сообщение
        
        Args:
            message: Сообщение от заказчика
            context: Контекст (платформа, задание, история)
        
        Returns:
            Список из 3 вариантов ответа
        """
        if not self.content_generator:
            # Демо-режим: простые шаблоны
            return [
                f"Здравствуйте! Спасибо за сообщение. {message[:20]}... - обработаю в ближайшее время ✅",
                f"Добрый день! Уже работаю над вашим вопросом: '{message[:30]}...' 😊",
                f"Привет! Понял вас, '{message[:25]}...' - сейчас разберусь 👍"
            ]
        
        # AI-генерация через Gemini
        prompt = f"""
        Ты - профессиональный менеджер по работе с клиентами на фриланс-платформе.
        
        Сообщение от заказчика: "{message}"
        
        Контекст:
        - Платформа: {context.get('platform', 'неизвестно')}
        - Задание: {context.get('task_description', 'неизвестно')}
        - Статус: {context.get('task_status', 'в работе')}
        
        Сгенерируй 3 варианта ответа:
        1. Деловой и краткий
        2. Дружелюбный и развернутый
        3. С эмпатией и предложением помощи
        
        Правила:
        - Не спорить, всегда предлагать решение
        - Использовать смайлики умеренно
        - Быть грамотным и вежливым
        - Максимум 2-3 предложения
        """
        
        try:
            response = await self.content_generator.generate_content(
                prompt=prompt,
                category='chat_response'
            )
            
            # Парсим 3 варианта из ответа
            variants = response.split('\n\n')[:3]
            return variants if len(variants) == 3 else [response, response, response]
            
        except Exception as e:
            logger.error(f"Ошибка генерации ответа: {e}")
            return self.generate_response(message, context)  # Fallback к демо-режиму
    
    async def handle_task_rejected(self, platform: str, task_id: str, reason: str) -> str:
        """
        Обработать отклонение задания - написать в поддержку
        
        Returns:
            Текст апелляции
        """
        if not self.content_generator:
            appeal = f"Здравствуйте! Прошу пересмотреть задание {task_id}. Причина отклонения: '{reason}'. Задание выполнено согласно требованиям. Прикрепляю доказательства."
        else:
            prompt = f"""
            Задание №{task_id} на платформе {platform} было отклонено.
            Причина: "{reason}"
            
            Напиши профессиональное обращение в поддержку с просьбой пересмотреть решение.
            Будь вежливым, но настойчивым. Укажи, что задание выполнено качественно.
            Максимум 4-5 предложений.
            """
            appeal = await self.content_generator.generate_content(prompt, 'appeal')
        
        self.stats['disputes_resolved'] += 1
        logger.info(f"✍️ Создана апелляция для {platform} задание {task_id}")
        
        return appeal
    
    async def request_review(self, platform: str, customer_id: str, task_id: str) -> str:
        """
        Запросить отзыв через 24 часа после выполнения
        
        Returns:
            Текст запроса отзыва
        """
        if not self.content_generator:
            message = f"Спасибо за работу! Буду рад вашему отзыву о задании {task_id} 😊"
        else:
            prompt = f"""
            Задание {task_id} было успешно выполнено 24 часа назад.
            Напиши дружелюбный запрос отзыва заказчику.
            Будь благодарным, но не навязчивым.
            2-3 предложения с позитивным настроением.
            """
            message = await self.content_generator.generate_content(prompt, 'review_request')
        
        self.stats['reviews_collected'] += 1
        logger.info(f"📨 Запрос отзыва отправлен на {platform}")
        
        return message
    
    async def appeal_ban(self, platform: str, ban_reason: str) -> str:
        """
        Автоматическая апелляция бана
        
        Returns:
            Текст апелляции
        """
        if not self.content_generator:
            appeal = f"Здравствуйте! Получил блокировку на {platform}. Причина: '{ban_reason}'. Считаю решение ошибочным. Всегда соблюдал правила платформы. Прошу пересмотреть."
        else:
            prompt = f"""
            Аккаунт заблокирован на платформе {platform}.
            Причина: "{ban_reason}"
            
            Напиши убедительную апелляцию с просьбой разблокировки.
            Укажи, что:
            1. Всегда соблюдал правила
            2. Имеешь высокий рейтинг
            3. Готов исправить ошибки (если были)
            
            Тон: уважительный, но твердый.
            Максимум 5-6 предложений.
            """
            appeal = await self.content_generator.generate_content(prompt, 'ban_appeal')
        
        self.stats['bans_appealed'] += 1
        logger.info(f"🚨 Апелляция бана создана для {platform}")
        
        return appeal
    
    def can_send_message(self, customer_id: str) -> bool:
        """Проверить можно ли отправить сообщение (лимит 3/день)"""
        today = datetime.now().date()
        
        if customer_id not in self.message_history:
            self.message_history[customer_id] = {'date': today, 'count': 0}
        
        history = self.message_history[customer_id]
        
        # Сброс счетчика если новый день
        if history['date'] != today:
            history['date'] = today
            history['count'] = 0
        
        return history['count'] < self.max_messages_per_day
    
    def record_message_sent(self, customer_id: str):
        """Записать отправку сообщения"""
        if customer_id in self.message_history:
            self.message_history[customer_id]['count'] += 1
        
        self.stats['total_messages'] += 1
        self.stats['today_messages'] += 1
    
    async def auto_respond_to_messages(self):
        """Автоматически отвечать на непрочитанные сообщения"""
        if not self.enabled:
            return
        
        for msg in self.unread_messages[:]:
            customer_id = msg.get('customer_id')
            
            if not self.can_send_message(customer_id):
                logger.warning(f"⚠️ Лимит сообщений для {customer_id} исчерпан")
                continue
            
            # Генерация ответа
            context = {
                'platform': msg.get('platform'),
                'task_description': msg.get('task_description'),
                'task_status': msg.get('task_status')
            }
            
            responses = await self.generate_response(msg['text'], context)
            
            # В реальной реализации здесь отправка через Platform API
            logger.info(f"✉️ Автоответ отправлен: {responses[0][:50]}...")
            
            self.record_message_sent(customer_id)
            self.stats['auto_replies'] += 1
            self.unread_messages.remove(msg)
    
    def update_rating(self, platform: str, new_rating: float):
        """Обновить рейтинг платформы"""
        old_rating = self.ratings.get(platform, 0)
        self.ratings[platform] = new_rating
        
        if new_rating >= self.target_rating:
            logger.info(f"🎯 Целевой рейтинг {self.target_rating} достигнут на {platform}!")
        elif new_rating < old_rating:
            logger.warning(f"⚠️ Рейтинг на {platform} снизился: {old_rating} → {new_rating}")
    
    async def run_cycle(self):
        """Один цикл работы агента"""
        if not self.enabled:
            return
        
        logger.info("💬 ReputationAgent: запуск цикла")
        
        # Автоответы на сообщения
        await self.auto_respond_to_messages()
        
        # Здесь можно добавить:
        # - Проверку новых отзывов
        # - Мониторинг рейтингов
        # - Запросы отзывов для давно выполненных заданий
        
        logger.info("💬 ReputationAgent: цикл завершен")

