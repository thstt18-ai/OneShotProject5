import logging
import yaml
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, List

logger = logging.getLogger(__name__)

class AdminPanel:
    """Админ-панель с ID-аутентификацией и PIN-кодом"""
    
    def __init__(self, config_path: str = 'config/admin.yaml'):
        with open(config_path, 'r', encoding='utf-8') as f:
            config_text = f.read()
        
        # Подставляем переменные окружения
        config_text = self._substitute_env_vars(config_text)
        self.config = yaml.safe_load(config_text)
        
        # Загружаем admin_id из переменной окружения или конфига
        admin_id_str = os.getenv('ADMIN_TELEGRAM_ID') or str(self.config['admin'].get('admin_id', '0'))
        self.admin_id = int(admin_id_str) if admin_id_str.isdigit() else 0
        
        # Загружаем PIN из переменной окружения или конфига
        self.pin_code = os.getenv('ADMIN_PIN_CODE') or self.config['admin'].get('pin_code', '1234')
        
        self.max_attempts = self.config['admin']['max_pin_attempts']
        self.lockout_duration = self.config['admin']['lockout_duration_minutes']
        
        self.failed_attempts: Dict[int, int] = {}
        self.lockout_until: Dict[int, datetime] = {}
        self.admin_actions_log = []
        
        # Загружаем emergency контакты
        self.emergency_contacts = self._load_emergency_contacts()
        
        logger.info(f"✅ AdminPanel инициализирован (Admin ID: {self.admin_id})")
    
    def _substitute_env_vars(self, text: str) -> str:
        """Подстановка переменных окружения в формате ${VAR_NAME}"""
        import re
        
        def replace_var(match):
            var_name = match.group(1)
            return os.getenv(var_name, match.group(0))
        
        return re.sub(r'\$\{([^}]+)\}', replace_var, text)
    
    def _load_emergency_contacts(self) -> List[int]:
        """Загрузка списка emergency контактов"""
        contacts = []
        
        # Из переменной окружения (приоритет)
        contacts_env = os.getenv('EMERGENCY_CONTACTS')
        if contacts_env:
            try:
                contacts = [int(c.strip()) for c in contacts_env.split(',') if c.strip().isdigit()]
            except Exception as e:
                logger.warning(f"⚠️ Ошибка парсинга EMERGENCY_CONTACTS: {e}")
        
        # Из конфига (если не установлено в env)
        if not contacts:
            emergency_config = self.config.get('emergency', {})
            contacts_config = emergency_config.get('emergency_contacts', [])
            if isinstance(contacts_config, list):
                contacts = [int(c) for c in contacts_config if isinstance(c, int)]
        
        return contacts
    
    def is_admin(self, user_id: int) -> bool:
        """Проверка является ли пользователь администратором"""
        return user_id == self.admin_id
    
    def is_locked_out(self, user_id: int) -> bool:
        """Проверка блокировки после неудачных попыток"""
        if user_id in self.lockout_until:
            if datetime.now() < self.lockout_until[user_id]:
                return True
            else:
                del self.lockout_until[user_id]
                self.failed_attempts[user_id] = 0
        return False
    
    def verify_pin(self, user_id: int, pin: str) -> bool:
        """Проверка PIN-кода"""
        if not self.is_admin(user_id):
            logger.warning(f"⚠️ Попытка доступа от не-админа: {user_id}")
            return False
        
        if self.is_locked_out(user_id):
            lockout_time = self.lockout_until[user_id]
            remaining = (lockout_time - datetime.now()).seconds // 60
            logger.warning(f"🔒 Админ заблокирован. Осталось {remaining} минут")
            return False
        
        if pin == self.pin_code:
            self.failed_attempts[user_id] = 0
            logger.info(f"✅ PIN-код подтвержден для админа {user_id}")
            return True
        else:
            self.failed_attempts[user_id] = self.failed_attempts.get(user_id, 0) + 1
            logger.warning(f"❌ Неверный PIN. Попытка {self.failed_attempts[user_id]}/{self.max_attempts}")
            
            if self.failed_attempts[user_id] >= self.max_attempts:
                self.lockout_until[user_id] = datetime.now() + timedelta(minutes=self.lockout_duration)
                logger.error(f"🔒 Админ заблокирован на {self.lockout_duration} минут")
            
            return False
    
    def log_action(self, user_id: int, action: str, details: str = ""):
        """Логирование действий администратора"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'user_id': user_id,
            'action': action,
            'details': details
        }
        self.admin_actions_log.append(log_entry)
        logger.info(f"📝 Админ-действие: {action} | {details}")
    
    def get_remaining_attempts(self, user_id: int) -> int:
        """Сколько попыток осталось"""
        return self.max_attempts - self.failed_attempts.get(user_id, 0)
    
    def get_lockout_time(self, user_id: int) -> Optional[int]:
        """Время до разблокировки в минутах"""
        if user_id in self.lockout_until:
            remaining = (self.lockout_until[user_id] - datetime.now()).seconds // 60
            return max(0, remaining)
        return None
    
    def export_logs(self) -> str:
        """Экспорт логов админских действий"""
        if not self.admin_actions_log:
            return "Логов пока нет"
        
        export = "📊 ЛОГИ АДМИНСКИХ ДЕЙСТВИЙ\n\n"
        for entry in self.admin_actions_log[-50:]:
            export += f"🕒 {entry['timestamp']}\n"
            export += f"   {entry['action']}\n"
            if entry['details']:
                export += f"   Детали: {entry['details']}\n"
            export += "\n"
        
        return export
