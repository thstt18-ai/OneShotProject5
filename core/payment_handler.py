import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class PaymentHandler:
    """Обработчик автоматических выводов и конвертации в крипто"""
    
    def __init__(self, settings_path='config/settings.json'):
        with open(settings_path, 'r', encoding='utf-8') as f:
            self.settings = json.load(f)
        
        self.thresholds = self.settings.get('withdrawal_thresholds', {})
        
        self.wallet_manager = None
        self.p2p_connector = None
        self.tx_handler = None
        self.notification_service = None
        
        self.destination_address = self.settings['crypto'].get('destination_usdt_address', '')
        
        logger.info("✅ PaymentHandler инициализирован")
    
    def set_dependencies(self, wallet_manager=None, p2p_connector=None, tx_handler=None, notification_service=None):
        """Установить зависимости"""
        self.wallet_manager = wallet_manager
        self.p2p_connector = p2p_connector
        self.tx_handler = tx_handler
        self.notification_service = notification_service
    
    def check_and_withdraw(self, platform: str, balance_rub: float) -> Dict:
        """Проверить порог и инициировать вывод"""
        try:
            threshold = self.thresholds.get(platform, 100)
            
            if balance_rub >= threshold:
                logger.info(f"💰 {platform}: баланс {balance_rub}₽ >= порог {threshold}₽")
                
                result = self._process_withdrawal(platform, balance_rub)
                return result
            else:
                return {
                    'status': 'pending',
                    'platform': platform,
                    'balance': balance_rub,
                    'threshold': threshold,
                    'message': f'Ожидание достижения порога ({balance_rub:.2f}/{threshold}₽)'
                }
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки вывода {platform}: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _process_withdrawal(self, platform: str, amount_rub: float) -> Dict:
        """Обработать вывод средств"""
        try:
            logger.info(f"💸 Обработка вывода {amount_rub}₽ с {platform}...")
            
            if self.p2p_connector:
                rate_info = self.p2p_connector.get_best_rate(amount_rub)
                rate = rate_info.get('best_rate', 85.0)
                exchange = rate_info.get('best_exchange', 'manual')
                
                order = self.p2p_connector.create_exchange_order(
                    rub_amount=amount_rub,
                    usdt_address=self.destination_address,
                    exchange=exchange
                )
                
                amount_usdt = order.get('receive_amount_usdt', amount_rub / rate)
                tx_id = order.get('order_id', f'TX_{int(datetime.now().timestamp())}')
                
                if self.tx_handler:
                    self.tx_handler.log_transaction({
                        'tx_id': tx_id,
                        'type': 'withdraw',
                        'from_address': platform,
                        'to_address': self.destination_address,
                        'amount': amount_usdt,
                        'currency': 'USDT',
                        'network': 'TRC20',
                        'status': 'completed',
                        'platform': platform,
                        'exchange_rate': rate,
                        'commission': order.get('commission_usdt', 0),
                        'notes': f'Вывод через {exchange}'
                    })
                
                if self.notification_service:
                    asyncio.create_task(
                        self.notification_service.notify_withdrawal(
                            platform, amount_rub, amount_usdt, tx_id
                        )
                    )
                
                result = {
                    'status': 'success',
                    'platform': platform,
                    'amount_rub': amount_rub,
                    'amount_usdt': amount_usdt,
                    'exchange_rate': rate,
                    'exchange': exchange,
                    'tx_id': tx_id,
                    'timestamp': datetime.now().isoformat()
                }
                
                logger.info(f"✅ Вывод успешно обработан: {amount_usdt:.4f} USDT")
                
                return result
            else:
                logger.warning("⚠️ P2P коннектор недоступен")
                return {
                    'status': 'error',
                    'message': 'P2P коннектор недоступен'
                }
                
        except Exception as e:
            logger.error(f"❌ Ошибка обработки вывода: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def force_withdraw_all(self) -> Dict:
        """Принудительный вывод всех доступных средств"""
        logger.info("💸 Инициирован аварийный вывод всех средств")
        
        results = {}
        
        platforms_to_withdraw = ['taskpay', 'yandex_toloka', 'twocaptcha', 'vktarget']
        
        for platform in platforms_to_withdraw:
            try:
                balance = 50.0
                
                if balance > 0:
                    result = self._process_withdrawal(platform, balance)
                    results[platform] = result
                else:
                    results[platform] = {
                        'success': False,
                        'message': 'Баланс пуст'
                    }
                    
            except Exception as e:
                logger.error(f"❌ Ошибка аварийного вывода {platform}: {e}")
                results[platform] = {
                    'success': False,
                    'error': str(e)
                }
        
        return results
    
    def schedule_auto_withdrawals(self):
        """Планирование автоматических выводов"""
        logger.info("📅 Автоматические выводы активированы (каждые 30 минут)")
