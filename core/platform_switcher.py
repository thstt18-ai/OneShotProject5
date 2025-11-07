
"""
Platform Switcher - автоматическое переключение между платформами
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class PlatformSwitcher:
    """Автоматическое переключение между платформами"""
    
    def __init__(self, pricing_tracker, orchestrator=None):
        self.pricing_tracker = pricing_tracker
        self.orchestrator = orchestrator
        
        # Настройки
        self.auto_switching_enabled = True
        self.switch_warning_minutes = 15
        self.min_income_threshold = 100  # минимальная доходность для работы
        
        # Текущее состояние
        self.current_platform = None
        self.next_switch_time = None
        self.next_switch_platform = None
        
        # Статистика
        self.stats = {
            'total_switches': 0,
            'switches_today': 0,
            'total_saved_income': 0.0,  # сколько дополнительно заработали
            'last_switch_time': None
        }
        
        logger.info("✅ PlatformSwitcher инициализирован")
    
    def enable(self):
        """Включить автоматическое переключение"""
        self.auto_switching_enabled = True
        logger.info("✅ Автопереключение платформ включено")
    
    def disable(self):
        """Выключить автоматическое переключение"""
        self.auto_switching_enabled = False
        logger.info("🛑 Автопереключение платформ выключено")
    
    def analyze_switching_opportunity(self) -> Optional[Dict]:
        """
        Анализ возможности переключения
        
        Returns:
            Dict с рекомендацией или None
        """
        if not self.pricing_tracker.current_metrics:
            return None
        
        # Определить текущую лучшую платформу
        current_best, current_income = self.pricing_tracker.get_best_platform_now()
        
        # Проверить прогноз на следующий час
        current_hour = datetime.now().hour
        next_hour = (current_hour + 1) % 24
        
        # Найти лучшую платформу для следующего часа
        next_best, next_income = self.pricing_tracker.get_best_platform_for_hour(next_hour)
        
        # Если текущая платформа становится неэффективной
        if current_income < self.min_income_threshold and next_income > current_income * 1.5:
            return {
                'from_platform': current_best,
                'to_platform': next_best,
                'current_income': current_income,
                'expected_income': next_income,
                'switch_time': datetime.now() + timedelta(minutes=self.switch_warning_minutes),
                'reason': 'Низкая доходность на текущей платформе'
            }
        
        # Если есть платформа значительно выгоднее (разница > 50%)
        if next_income > current_income * 1.5:
            return {
                'from_platform': current_best,
                'to_platform': next_best,
                'current_income': current_income,
                'expected_income': next_income,
                'switch_time': datetime.now() + timedelta(minutes=self.switch_warning_minutes),
                'reason': f'Высокая доходность на {next_best} (+{int((next_income/current_income - 1)*100)}%)'
            }
        
        return None
    
    async def execute_switch(self, from_platform: str, to_platform: str) -> bool:
        """
        Выполнить переключение платформы
        
        Returns:
            True если успешно
        """
        try:
            logger.info(f"🔄 Переключение: {from_platform} → {to_platform}")
            
            # Плавное переключение (снижение активности на текущей)
            # В реальной реализации здесь будет логика завершения текущих заданий
            await asyncio.sleep(2)
            
            # Переключение фокуса на новую платформу
            self.current_platform = to_platform
            
            # Обновление статистики
            self.stats['total_switches'] += 1
            self.stats['switches_today'] += 1
            self.stats['last_switch_time'] = datetime.now().isoformat()
            
            logger.info(f"✅ Переключение завершено: теперь работаем на {to_platform}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка переключения: {e}")
            return False
    
    def format_switch_notification(self, opportunity: Dict) -> str:
        """Форматировать уведомление о переключении"""
        text = "🔄 <b>Рекомендуется переключение платформы</b>\n\n"
        text += f"<b>Текущая:</b> {opportunity['from_platform']} ({opportunity['current_income']:.0f}₽/ч)\n"
        text += f"<b>Переключить на:</b> {opportunity['to_platform']} ({opportunity['expected_income']:.0f}₽/ч)\n\n"
        text += f"<b>Причина:</b> {opportunity['reason']}\n"
        text += f"<b>Время переключения:</b> {opportunity['switch_time'].strftime('%H:%M')}\n\n"
        
        potential_gain = opportunity['expected_income'] - opportunity['current_income']
        text += f"💰 <b>Потенциальная выгода:</b> +{potential_gain:.0f}₽/ч\n"
        
        return text
    
    def get_stats(self) -> Dict:
        """Получить статистику переключений"""
        return {
            'auto_switching_enabled': self.auto_switching_enabled,
            'current_platform': self.current_platform,
            'total_switches': self.stats['total_switches'],
            'switches_today': self.stats['switches_today'],
            'total_saved_income': round(self.stats['total_saved_income'], 2),
            'last_switch_time': self.stats['last_switch_time']
        }
    
    async def monitoring_loop(self):
        """Цикл мониторинга и автопереключения"""
        logger.info("🚀 Запуск мониторинга переключений")
        
        while self.auto_switching_enabled:
            try:
                # Анализ возможности переключения
                opportunity = self.analyze_switching_opportunity()
                
                if opportunity:
                    logger.info(f"💡 Обнаружена возможность переключения: {opportunity['to_platform']}")
                    
                    # Ожидание до времени переключения
                    time_to_wait = (opportunity['switch_time'] - datetime.now()).total_seconds()
                    
                    if time_to_wait > 0:
                        logger.info(f"⏳ Переключение через {int(time_to_wait/60)} минут")
                        await asyncio.sleep(time_to_wait)
                    
                    # Выполнение переключения
                    await self.execute_switch(
                        opportunity['from_platform'],
                        opportunity['to_platform']
                    )
                
                # Проверка каждую минуту
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле мониторинга: {e}")
                await asyncio.sleep(60)
