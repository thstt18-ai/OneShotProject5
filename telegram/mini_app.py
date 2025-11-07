
"""
Telegram Mini App Controller
Веб-приложение внутри Telegram для визуального управления системой
"""

import logging
from typing import Optional
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

logger = logging.getLogger(__name__)


class MiniAppController:
    """Контроллер Telegram Mini App"""
    
    def __init__(self, bot: Bot, orchestrator=None):
        self.bot = bot
        self.orchestrator = orchestrator
        # Для разработки используем localhost, для продакшена нужно указать Replit URL
        import os
        repl_slug = os.getenv('REPL_SLUG', '')
        repl_owner = os.getenv('REPL_OWNER', '')
        if repl_slug and repl_owner:
            self.web_app_url = f"https://{repl_slug}.{repl_owner}.repl.co/dashboard"
        else:
            self.web_app_url = "http://localhost:5000/dashboard"
        
        logger.info(f"✅ MiniAppController инициализирован (URL: {self.web_app_url})")
    
    def set_orchestrator(self, orchestrator):
        """Установить оркестратор"""
        self.orchestrator = orchestrator
    
    async def send_mini_app_button(self, chat_id: int):
        """Отправить кнопку для открытия Mini App"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="📱 Открыть панель управления",
                web_app=WebAppInfo(url=self.web_app_url)
            )],
            [InlineKeyboardButton(
                text="⚡ Быстрые действия",
                callback_data="quick_actions"
            )]
        ])
        
        await self.bot.send_message(
            chat_id=chat_id,
            text="🎛️ <b>Полный контроль в одном окне</b>\n\n"
                 "📊 Визуальный дашборд с графиками\n"
                 "📅 Конструктор графика работы\n"
                 "👤 Управление аккаунтами\n"
                 "🎯 Маркетплейс стратегий",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def handle_quick_actions(self, chat_id: int):
        """Обработать быстрые действия"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏸ Пауза 30 мин", callback_data="pause_30")],
            [InlineKeyboardButton(text="💸 Вывести 50 USDT", callback_data="withdraw_50")],
            [InlineKeyboardButton(text="🔄 Сменить IP", callback_data="change_ip")],
            [InlineKeyboardButton(text="📄 Отчет в PDF", callback_data="report_pdf")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ])
        
        await self.bot.send_message(
            chat_id=chat_id,
            text="⚡ <b>Быстрые действия</b>\n\nВыберите действие:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    def get_dashboard_data(self) -> dict:
        """Получить данные для дашборда"""
        if not self.orchestrator:
            return {
                'error': 'Orchestrator not initialized'
            }
        
        # Получить данные из оркестратора
        try:
            status = self.orchestrator.get_status() if hasattr(self.orchestrator, 'get_status') else {}
            balances = self.orchestrator.get_all_balances() if hasattr(self.orchestrator, 'get_all_balances') else {}
        
        # Получить статистику из агентов
            arbitrage_stats = {}
            if hasattr(self.orchestrator, 'arbitrage_agent') and self.orchestrator.arbitrage_agent:
                arbitrage_stats = self.orchestrator.arbitrage_agent.get_stats()
            
            reputation_stats = {}
            if hasattr(self.orchestrator, 'reputation_agent') and self.orchestrator.reputation_agent:
                reputation_stats = self.orchestrator.reputation_agent.get_stats()
            
            pricing_stats = {}
            if hasattr(self.orchestrator, 'pricing_tracker') and self.orchestrator.pricing_tracker:
                pricing_stats = self.orchestrator.pricing_tracker.get_stats()
            
            return {
                'system_status': status,
                'balances': balances,
                'total_balance_rub': sum(balances.values()) if balances else 0,
                'total_balance_usdt': sum(balances.values()) / 85 if balances else 0,
                'arbitrage': arbitrage_stats,
                'reputation': reputation_stats,
                'pricing': pricing_stats,
                'earned_today': status.get('earned_today', 0),
                'cycle_count': status.get('cycle_count', 0),
                'mode': status.get('mode', 'intelligent')
            }
        except Exception as e:
            logger.error(f"Ошибка получения данных дашборда: {e}")
            return {
                'error': str(e),
                'total_balance_rub': 0,
                'total_balance_usdt': 0
            }
    
    def get_strategies_marketplace(self) -> list:
        """Получить список стратегий из маркетплейса"""
        return [
            {
                'id': 'conservative',
                'name': 'Консервативная',
                'description': 'Низкий риск, стабильный доход',
                'expected_income': '2000-2500₽/день',
                'risk_level': 'low',
                'rating': 4.8,
                'users': 1234
            },
            {
                'id': 'aggressive',
                'name': 'Агрессивная',
                'description': 'Максимальный доход, высокая нагрузка',
                'expected_income': '4000-6000₽/день',
                'risk_level': 'high',
                'rating': 4.5,
                'users': 567
            },
            {
                'id': 'night',
                'name': 'Ночная',
                'description': 'Работа в ночное время (22:00-06:00)',
                'expected_income': '1500-2000₽/день',
                'risk_level': 'medium',
                'rating': 4.6,
                'users': 890
            },
            {
                'id': 'balanced',
                'name': 'Сбалансированная',
                'description': 'Оптимальный баланс риска и дохода',
                'expected_income': '3000-4000₽/день',
                'risk_level': 'medium',
                'rating': 4.9,
                'users': 2345
            }
        ]
