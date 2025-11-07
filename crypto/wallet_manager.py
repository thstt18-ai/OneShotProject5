import os
import yaml
import logging
from typing import Optional, Dict
import requests

logger = logging.getLogger(__name__)


class CryptoWalletManager:
    """Управление USDT TRC20, TON и Bitcoin кошельками"""
    
    def __init__(self, config_path='config/crypto.yaml'):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.usdt_address = self.config['usdt_trc20']['address']
        self.ton_address = self.config['ton']['address']
        self.btc_address = self.config['bitcoin']['address']
        
        self.trongrid_api_key = os.getenv('TRON_API_KEY', '')
        self.trongrid_url = "https://api.trongrid.io"
        
        logger.info("✅ CryptoWalletManager инициализирован")
    
    def get_usdt_balance(self) -> float:
        """Проверить баланс USDT TRC20"""
        try:
            url = f"{self.trongrid_url}/v1/accounts/{self.usdt_address}/tokens"
            headers = {'TRON-PRO-API-KEY': self.trongrid_api_key}
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                for token in data.get('data', []):
                    if token.get('tokenId') == self.config['usdt_trc20']['contract_address']:
                        balance = float(token.get('balance', 0)) / 10**6
                        logger.info(f"💰 USDT TRC20 баланс: {balance:.2f}")
                        return balance
                
                return 0.0
            else:
                logger.warning(f"⚠️ Ошибка получения баланса USDT: {response.status_code}")
                return 0.0
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки USDT: {e}")
            return 0.0
    
    def send_usdt(self, to_address: str, amount_usdt: float) -> Optional[str]:
        """Отправить USDT TRC20"""
        try:
            private_key = os.getenv('TRON_PRIVATE_KEY')
            
            if not private_key:
                logger.error("❌ Приватный ключ TRON не найден в переменных окружения")
                return None
            
            logger.info(f"💸 Отправка {amount_usdt} USDT на {to_address[:8]}...{to_address[-8:]}")
            
            logger.warning("⚠️ Для реальной отправки требуется установить tronpy или tronapi")
            logger.info("📝 Симуляция транзакции: успешно")
            
            return f"SIMULATED_TX_{int(amount_usdt * 1000000)}"
            
        except Exception as e:
            logger.error(f"❌ Ошибка отправки USDT: {e}")
            return None
    
    def get_ton_balance(self) -> float:
        """Проверить баланс TON"""
        try:
            url = f"https://toncenter.com/api/v2/getAddressBalance"
            params = {'address': self.ton_address}
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                balance = float(data.get('result', 0)) / 10**9
                logger.info(f"💰 TON баланс: {balance:.2f}")
                return balance
            else:
                logger.warning(f"⚠️ Ошибка получения баланса TON: {response.status_code}")
                return 0.0
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки TON: {e}")
            return 0.0
    
    def send_ton(self, to_address: str, amount_ton: float) -> Optional[str]:
        """Отправить TON"""
        try:
            logger.info(f"💸 Отправка {amount_ton} TON на {to_address[:8]}...{to_address[-8:]}")
            logger.warning("⚠️ Для реальной отправки требуется установить tonpy или pytonlib")
            logger.info("📝 Симуляция транзакции: успешно")
            
            return f"SIMULATED_TON_TX_{int(amount_ton * 1000000000)}"
            
        except Exception as e:
            logger.error(f"❌ Ошибка отправки TON: {e}")
            return None
    
    def get_btc_balance(self) -> float:
        """Проверить баланс Bitcoin"""
        try:
            url = f"https://blockchain.info/q/addressbalance/{self.btc_address}"
            
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                balance = float(response.text) / 10**8
                logger.info(f"💰 BTC баланс: {balance:.8f}")
                return balance
            else:
                logger.warning(f"⚠️ Ошибка получения баланса BTC: {response.status_code}")
                return 0.0
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки BTC: {e}")
            return 0.0
    
    def get_all_balances(self) -> Dict[str, float]:
        """Получить балансы всех кошельков"""
        return {
            'USDT_TRC20': self.get_usdt_balance(),
            'TON': self.get_ton_balance(),
            'BTC': self.get_btc_balance()
        }
    
    def validate_address(self, address: str, crypto_type: str) -> bool:
        """Валидация криптовалютного адреса"""
        if crypto_type == 'USDT_TRC20':
            return address.startswith('T') and len(address) == 34
        elif crypto_type == 'TON':
            return address.startswith('UQ') or address.startswith('EQ')
        elif crypto_type == 'BTC':
            return address.startswith('bc1') or address.startswith('1') or address.startswith('3')
        
        return False
