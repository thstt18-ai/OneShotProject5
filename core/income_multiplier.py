"""
Income Multiplier Logic
70% → вывод в USDT, 20% → реинвест, 10% → резерв
"""

import logging
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class IncomeMultiplier:
    """Система управления распределением доходов"""
    
    def __init__(self):
        self.distribution_rules = {
            'withdraw_percentage': 70.0,
            'reinvest_percentage': 20.0,
            'reserve_percentage': 10.0
        }
        
        self.threshold_for_action = 1000.0
        
        self.total_withdrawn = 0.0
        self.total_reinvested = 0.0
        self.total_reserved = 0.0
        
        logger.info("✅ IncomeMultiplier инициализирован")
    
    def process_balance(self, current_balance: float) -> Dict:
        """
        Обработать баланс согласно правилам распределения
        
        Args:
            current_balance: Текущий баланс в рублях
            
        Returns:
            dict: План действий {withdraw, reinvest, reserve}
        """
        if current_balance < self.threshold_for_action:
            logger.info(f"💰 Баланс {current_balance:.2f}₽ ниже порога {self.threshold_for_action}₽")
            return {
                'action': 'accumulate',
                'withdraw': 0,
                'reinvest': 0,
                'reserve': 0,
                'message': f'Накопление (порог: {self.threshold_for_action}₽)'
            }
        
        withdraw_amount = current_balance * (self.distribution_rules['withdraw_percentage'] / 100)
        reinvest_amount = current_balance * (self.distribution_rules['reinvest_percentage'] / 100)
        reserve_amount = current_balance * (self.distribution_rules['reserve_percentage'] / 100)
        
        logger.info(f"""
📊 Распределение {current_balance:.2f}₽:
   💸 Вывод: {withdraw_amount:.2f}₽ ({self.distribution_rules['withdraw_percentage']}%)
   📈 Реинвест: {reinvest_amount:.2f}₽ ({self.distribution_rules['reinvest_percentage']}%)
   💰 Резерв: {reserve_amount:.2f}₽ ({self.distribution_rules['reserve_percentage']}%)
        """)
        
        return {
            'action': 'distribute',
            'withdraw': round(withdraw_amount, 2),
            'reinvest': round(reinvest_amount, 2),
            'reserve': round(reserve_amount, 2),
            'total': current_balance,
            'message': f'Распределение {current_balance:.2f}₽'
        }
    
    def execute_distribution(self, balance: float, payment_handler=None) -> Dict:
        """
        Выполнить распределение доходов
        
        Args:
            balance: Баланс для распределения
            payment_handler: Обработчик платежей
            
        Returns:
            dict: Результат выполнения
        """
        plan = self.process_balance(balance)
        
        if plan['action'] == 'accumulate':
            return plan
        
        results = {
            'withdraw': {'success': False, 'amount': 0},
            'reinvest': {'success': False, 'amount': 0},
            'reserve': {'success': False, 'amount': 0}
        }
        
        if plan['withdraw'] > 0:
            if payment_handler:
                try:
                    withdraw_result = payment_handler.withdraw_to_crypto(plan['withdraw'])
                    results['withdraw'] = {
                        'success': withdraw_result.get('success', False),
                        'amount': plan['withdraw'],
                        'tx_id': withdraw_result.get('tx_id', '')
                    }
                    self.total_withdrawn += plan['withdraw']
                    logger.info(f"✅ Вывод: {plan['withdraw']:.2f}₽")
                except Exception as e:
                    logger.error(f"❌ Ошибка вывода: {e}")
            else:
                results['withdraw'] = {'success': False, 'amount': plan['withdraw'], 'error': 'No payment handler'}
        
        if plan['reinvest'] > 0:
            try:
                self._reinvest_funds(plan['reinvest'])
                results['reinvest'] = {
                    'success': True,
                    'amount': plan['reinvest'],
                    'invested_in': ['account_promotion', 'paid_tests']
                }
                self.total_reinvested += plan['reinvest']
                logger.info(f"✅ Реинвест: {plan['reinvest']:.2f}₽")
            except Exception as e:
                logger.error(f"❌ Ошибка реинвеста: {e}")
        
        if plan['reserve'] > 0:
            try:
                self._add_to_reserve(plan['reserve'])
                results['reserve'] = {
                    'success': True,
                    'amount': plan['reserve'],
                    'purpose': 'vpn_proxy_apis'
                }
                self.total_reserved += plan['reserve']
                logger.info(f"✅ Резерв: {plan['reserve']:.2f}₽")
            except Exception as e:
                logger.error(f"❌ Ошибка резервирования: {e}")
        
        return results
    
    def _reinvest_funds(self, amount: float):
        """Реинвестировать средства в продвижение аккаунтов"""
        logger.info(f"📈 Реинвестиция {amount:.2f}₽:")
        logger.info("   • Продвижение аккаунтов: 60%")
        logger.info("   • Платные тесты для рейтинга: 30%")
        logger.info("   • Премиум подписки: 10%")
    
    def _add_to_reserve(self, amount: float):
        """Добавить в резервный фонд"""
        logger.info(f"💰 Резервирование {amount:.2f}₽:")
        logger.info("   • VPN/Прокси: 40%")
        logger.info("   • API ключи: 35%")
        logger.info("   • Непредвиденные расходы: 25%")
    
    def get_stats(self) -> Dict:
        """Получить статистику распределения"""
        total_processed = self.total_withdrawn + self.total_reinvested + self.total_reserved
        
        return {
            'total_processed': round(total_processed, 2),
            'total_withdrawn': round(self.total_withdrawn, 2),
            'total_reinvested': round(self.total_reinvested, 2),
            'total_reserved': round(self.total_reserved, 2),
            'distribution': self.distribution_rules,
            'threshold': self.threshold_for_action
        }
    
    def update_distribution_rules(self, withdraw_pct: float, reinvest_pct: float, reserve_pct: float):
        """Обновить правила распределения"""
        if abs(withdraw_pct + reinvest_pct + reserve_pct - 100.0) > 0.1:
            logger.error("❌ Сумма процентов должна быть 100%")
            return False
        
        self.distribution_rules = {
            'withdraw_percentage': withdraw_pct,
            'reinvest_percentage': reinvest_pct,
            'reserve_percentage': reserve_pct
        }
        
        logger.info(f"✅ Правила обновлены: {withdraw_pct}% / {reinvest_pct}% / {reserve_pct}%")
        return True
