import logging
import json
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import Callable, Any

logger = logging.getLogger(__name__)

class InlineEditors:
    """Inline-редактирование настроек через Telegram"""
    
    def __init__(self, settings_path: str = 'config/settings.json'):
        self.settings_path = settings_path
        self.load_settings()
        logger.info("✅ InlineEditors инициализирован")
    
    def load_settings(self):
        """Загрузка настроек"""
        try:
            with open(self.settings_path, 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
        except FileNotFoundError:
            self.settings = self.get_default_settings()
            self.save_settings()
    
    def save_settings(self):
        """Сохранение настроек"""
        with open(self.settings_path, 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)
        logger.info("💾 Настройки сохранены")
    
    def get_default_settings(self) -> dict:
        """Настройки по умолчанию"""
        return {
            "daily_target_rub": 3000,
            "work_schedule": {
                "enabled": True,
                "start_hour": 8,
                "end_hour": 22,
                "work_days": [0, 1, 2, 3, 4, 5, 6]
            },
            "withdrawal_limits": {
                "min_balance_rub": 100,
                "max_per_day_rub": 5000,
                "auto_withdraw": True
            },
            "mode": "intelligent",
            "platforms_enabled": ["taskpay", "yandex_toloka", "twocaptcha", "vktarget"]
        }
    
    def get_daily_target(self) -> int:
        """Получить текущую цель дня"""
        return self.settings.get('daily_target_rub', 3000)
    
    def set_daily_target(self, value: int) -> bool:
        """Установить цель дня"""
        if 500 <= value <= 10000:
            self.settings['daily_target_rub'] = value
            self.save_settings()
            logger.info(f"🎯 Цель дня обновлена: {value}₽")
            return True
        return False
    
    def get_work_schedule(self) -> dict:
        """Получить график работы"""
        return self.settings.get('work_schedule', {})
    
    def set_work_hours(self, start_hour: int, end_hour: int) -> bool:
        """Установить рабочие часы"""
        if 0 <= start_hour <= 23 and 0 <= end_hour <= 23 and start_hour < end_hour:
            if 'work_schedule' not in self.settings:
                self.settings['work_schedule'] = {}
            self.settings['work_schedule']['start_hour'] = start_hour
            self.settings['work_schedule']['end_hour'] = end_hour
            self.save_settings()
            logger.info(f"⏰ График работы: {start_hour}:00 - {end_hour}:00")
            return True
        return False
    
    def get_withdrawal_limits(self) -> dict:
        """Получить лимиты вывода"""
        return self.settings.get('withdrawal_limits', {})
    
    def set_min_balance(self, value: int) -> bool:
        """Установить минимальный баланс для вывода"""
        if 10 <= value <= 1000:
            if 'withdrawal_limits' not in self.settings:
                self.settings['withdrawal_limits'] = {}
            self.settings['withdrawal_limits']['min_balance_rub'] = value
            self.save_settings()
            logger.info(f"💰 Минимальный баланс: {value}₽")
            return True
        return False
    
    def set_mode(self, mode: str) -> bool:
        """Установить режим работы"""
        valid_modes = ['intelligent', 'schedule', 'emergency']
        if mode in valid_modes:
            self.settings['mode'] = mode
            self.save_settings()
            logger.info(f"🔧 Режим работы: {mode}")
            return True
        return False
    
    def get_mode(self) -> str:
        """Получить текущий режим"""
        return self.settings.get('mode', 'intelligent')
    
    def create_edit_keyboard(self, setting_name: str, current_value: Any) -> InlineKeyboardMarkup:
        """Создать клавиатуру для редактирования настройки"""
        keyboard = InlineKeyboardMarkup()
        
        if setting_name == 'daily_target':
            keyboard.add(
                InlineKeyboardButton(f"Текущее: {current_value}₽", callback_data="ignore")
            )
            keyboard.add(
                InlineKeyboardButton("- 500₽", callback_data="daily_target_-500"),
                InlineKeyboardButton("+ 500₽", callback_data="daily_target_+500")
            )
            keyboard.add(
                InlineKeyboardButton("Ввести значение", callback_data="daily_target_input")
            )
        
        elif setting_name == 'min_balance':
            keyboard.add(
                InlineKeyboardButton(f"Текущее: {current_value}₽", callback_data="ignore")
            )
            keyboard.add(
                InlineKeyboardButton("- 10₽", callback_data="min_balance_-10"),
                InlineKeyboardButton("+ 10₽", callback_data="min_balance_+10")
            )
        
        keyboard.add(InlineKeyboardButton("✅ Готово", callback_data="edit_complete"))
        return keyboard
