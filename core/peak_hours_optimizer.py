"""
Peak Hours Optimizer
Работает только в пиковые часы платформ для максимальной доходности
"""

import logging
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)


class PeakHoursOptimizer:
    """Оптимизатор работы в пиковые часы"""
    
    def __init__(self):
        self.peak_hours = {
            'taskpay': {
                'hours': list(range(18, 24)),
                'bonus_percentage': 35,
                'description': '18:00-23:00 МСК'
            },
            'yandex_toloka': {
                'hours': list(range(10, 15)),
                'bonus_percentage': 25,
                'description': '10:00-14:00 МСК'
            },
            'vktarget': {
                'hours': list(range(20, 25)) + [0, 1],
                'bonus_percentage': 15,
                'description': '20:00-01:00 МСК'
            },
            'twocaptcha': {
                'hours': list(range(0, 24)),
                'bonus_percentage': 0,
                'description': '24/7 (без пиков)'
            },
            'kwork': {
                'hours': list(range(9, 22)),
                'bonus_percentage': 10,
                'description': '09:00-21:00 МСК'
            }
        }
        
        self.strict_mode = False
        
        logger.info("✅ PeakHoursOptimizer инициализирован")
    
    def is_peak_hour(self, platform: str, hour: int = None) -> bool:
        """
        Проверить, является ли текущий час пиковым для платформы
        
        Args:
            platform: Название платформы
            hour: Час (0-23), если None - текущий час
            
        Returns:
            bool: True если пиковый час
        """
        if hour is None:
            hour = datetime.now().hour
        
        if platform not in self.peak_hours:
            logger.warning(f"⚠️ Платформа {platform} не настроена, работаем 24/7")
            return True
        
        peak_info = self.peak_hours[platform]
        hour_adjusted = hour % 24
        
        is_peak = hour_adjusted in peak_info['hours']
        
        if is_peak:
            logger.debug(f"✅ {platform}: пиковый час ({hour}:00, бонус +{peak_info['bonus_percentage']}%)")
        else:
            logger.debug(f"⏸ {platform}: непиковый час ({hour}:00)")
        
        return is_peak
    
    def should_work_now(self, platform: str) -> bool:
        """
        Определить, нужно ли работать на платформе сейчас
        
        Args:
            platform: Название платформы
            
        Returns:
            bool: True если нужно работать
        """
        if not self.strict_mode:
            return True
        
        return self.is_peak_hour(platform)
    
    def get_expected_bonus(self, platform: str) -> float:
        """
        Получить ожидаемый бонус доходности для текущего часа
        
        Args:
            platform: Название платформы
            
        Returns:
            float: Множитель доходности (1.0 - 1.35)
        """
        if not self.is_peak_hour(platform):
            return 1.0
        
        if platform not in self.peak_hours:
            return 1.0
        
        bonus_pct = self.peak_hours[platform]['bonus_percentage']
        return 1 + (bonus_pct / 100)
    
    def get_next_peak_hour(self, platform: str) -> Dict:
        """
        Получить информацию о следующем пиковом часе
        
        Args:
            platform: Название платформы
            
        Returns:
            dict: {hour, minutes_until, bonus_percentage}
        """
        current_hour = datetime.now().hour
        current_minute = datetime.now().minute
        
        if platform not in self.peak_hours:
            return {'hour': current_hour, 'minutes_until': 0, 'bonus_percentage': 0}
        
        peak_info = self.peak_hours[platform]
        peak_hours_list = sorted(peak_info['hours'])
        
        for peak_hour in peak_hours_list:
            if peak_hour > current_hour:
                minutes_until = (peak_hour - current_hour) * 60 - current_minute
                return {
                    'hour': peak_hour,
                    'minutes_until': minutes_until,
                    'bonus_percentage': peak_info['bonus_percentage']
                }
        
        next_peak = peak_hours_list[0]
        hours_until = (24 - current_hour) + next_peak
        minutes_until = hours_until * 60 - current_minute
        
        return {
            'hour': next_peak,
            'minutes_until': minutes_until,
            'bonus_percentage': peak_info['bonus_percentage']
        }
    
    def get_all_peak_info(self) -> Dict:
        """Получить информацию о пиковых часах всех платформ"""
        return {
            platform: {
                'description': info['description'],
                'bonus': f"+{info['bonus_percentage']}%",
                'is_peak_now': self.is_peak_hour(platform),
                'next_peak': self.get_next_peak_hour(platform)
            }
            for platform, info in self.peak_hours.items()
        }
    
    def enable_strict_mode(self):
        """Включить строгий режим (работа только в пиковые часы)"""
        self.strict_mode = True
        logger.info("🔒 Строгий режим активирован: работа только в пиковые часы")
    
    def disable_strict_mode(self):
        """Выключить строгий режим"""
        self.strict_mode = False
        logger.info("🔓 Строгий режим деактивирован: работа 24/7")
