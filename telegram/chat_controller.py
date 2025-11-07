
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class ChatController:
    """Контроллер для управления чатами с заказчиками через Telegram"""
    
    def __init__(self, reputation_agent=None):
        self.reputation_agent = reputation_agent
        self.active_chats = {}
        
        logger.info("✅ ChatController инициализирован")
    
    def get_chat_list(self) -> Dict:
        """Получить список чатов с заказчиками"""
        if not self.reputation_agent:
            return {
                'chats': [],
                'unread_count': 0,
                'ratings': {}
            }
        
        stats = self.reputation_agent.get_stats()
        
        return {
            'chats': self.reputation_agent.unread_messages,
            'unread_count': stats['unread_count'],
            'ratings': stats['ratings']
        }
    
    async def generate_ai_responses(self, message_id: str) -> List[str]:
        """
        Генерировать 3 варианта AI-ответа на сообщение
        
        Args:
            message_id: ID сообщения
        
        Returns:
            Список из 3 вариантов ответа
        """
        if not self.reputation_agent:
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        # Найти сообщение
        message = None
        for msg in self.reputation_agent.unread_messages:
            if msg.get('id') == message_id:
                message = msg
                break
        
        if not message:
            logger.warning(f"⚠️ Сообщение {message_id} не найдено")
            return []
        
        context = {
            'platform': message.get('platform'),
            'task_description': message.get('task_description'),
            'task_status': message.get('task_status')
        }
        
        return await self.reputation_agent.generate_response(message['text'], context)
    
    async def send_response(self, message_id: str, response_text: str):
        """
        Отправить ответ на сообщение
        
        Args:
            message_id: ID сообщения
            response_text: Текст ответа
        """
        # В реальной реализации здесь отправка через Platform API
        logger.info(f"📤 Отправлен ответ на сообщение {message_id}: {response_text[:50]}...")
        
        if self.reputation_agent:
            # Найти сообщение и записать ответ
            for msg in self.reputation_agent.unread_messages:
                if msg.get('id') == message_id:
                    customer_id = msg.get('customer_id')
                    self.reputation_agent.record_message_sent(customer_id)
                    self.reputation_agent.unread_messages.remove(msg)
                    break
    
    def close_chat(self, customer_id: str):
        """Закрыть чат с заказчиком"""
        if customer_id in self.active_chats:
            del self.active_chats[customer_id]
            logger.info(f"🏁 Чат с {customer_id} закрыт")
    
    def block_customer(self, customer_id: str):
        """Заблокировать заказчика"""
        # В реальной реализации здесь блокировка через Platform API
        logger.info(f"🚫 Заказчик {customer_id} заблокирован")
        self.close_chat(customer_id)

