import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class TransactionHandler:
    """Обработчик и логирование крипто-транзакций"""
    
    def __init__(self, log_file='logs/crypto_txs.json'):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.log_file.exists():
            self._save_transactions([])
        
        logger.info("✅ TransactionHandler инициализирован")
    
    def _load_transactions(self) -> List[Dict]:
        """Загрузить историю транзакций"""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки транзакций: {e}")
            return []
    
    def _save_transactions(self, transactions: List[Dict]):
        """Сохранить историю транзакций"""
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(transactions, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения транзакций: {e}")
    
    def log_transaction(self, tx_data: Dict) -> str:
        """Записать транзакцию в лог"""
        try:
            transactions = self._load_transactions()
            
            transaction = {
                'tx_id': tx_data.get('tx_id', f"TX_{int(time.time())}"),
                'type': tx_data.get('type', 'unknown'),
                'from_address': tx_data.get('from_address', ''),
                'to_address': tx_data.get('to_address', ''),
                'amount': tx_data.get('amount', 0.0),
                'currency': tx_data.get('currency', 'USDT'),
                'network': tx_data.get('network', 'TRC20'),
                'status': tx_data.get('status', 'pending'),
                'timestamp': datetime.now().isoformat(),
                'platform': tx_data.get('platform', ''),
                'exchange_rate': tx_data.get('exchange_rate', 0.0),
                'commission': tx_data.get('commission', 0.0),
                'notes': tx_data.get('notes', '')
            }
            
            transactions.append(transaction)
            self._save_transactions(transactions)
            
            logger.info(f"📝 Транзакция записана: {transaction['tx_id']}")
            return transaction['tx_id']
            
        except Exception as e:
            logger.error(f"❌ Ошибка записи транзакции: {e}")
            return ""
    
    def get_transaction(self, tx_id: str) -> Optional[Dict]:
        """Получить транзакцию по ID"""
        transactions = self._load_transactions()
        
        for tx in transactions:
            if tx['tx_id'] == tx_id:
                return tx
        
        return None
    
    def get_recent_transactions(self, limit: int = 10) -> List[Dict]:
        """Получить последние транзакции"""
        transactions = self._load_transactions()
        return transactions[-limit:] if len(transactions) > limit else transactions
    
    def get_transactions_by_platform(self, platform: str) -> List[Dict]:
        """Получить транзакции по платформе"""
        transactions = self._load_transactions()
        return [tx for tx in transactions if tx.get('platform') == platform]
    
    def get_total_earned(self, currency: str = 'USDT') -> float:
        """Получить общий заработок в указанной валюте"""
        transactions = self._load_transactions()
        
        total = sum(
            tx['amount'] for tx in transactions 
            if tx['currency'] == currency and tx['type'] == 'withdraw' and tx['status'] == 'completed'
        )
        
        return total
    
    def get_daily_stats(self) -> Dict:
        """Получить статистику за день"""
        transactions = self._load_transactions()
        today = datetime.now().date()
        
        today_txs = [
            tx for tx in transactions 
            if datetime.fromisoformat(tx['timestamp']).date() == today
        ]
        
        stats = {
            'total_transactions': len(today_txs),
            'total_withdrawn_usdt': sum(
                tx['amount'] for tx in today_txs 
                if tx['type'] == 'withdraw' and tx['currency'] == 'USDT'
            ),
            'total_commission': sum(tx.get('commission', 0.0) for tx in today_txs),
            'platforms': list(set(tx.get('platform', '') for tx in today_txs if tx.get('platform'))),
            'successful_txs': len([tx for tx in today_txs if tx['status'] == 'completed']),
            'failed_txs': len([tx for tx in today_txs if tx['status'] == 'failed'])
        }
        
        return stats
    
    def update_transaction_status(self, tx_id: str, status: str) -> bool:
        """Обновить статус транзакции"""
        try:
            transactions = self._load_transactions()
            
            for tx in transactions:
                if tx['tx_id'] == tx_id:
                    tx['status'] = status
                    tx['updated_at'] = datetime.now().isoformat()
                    
                    self._save_transactions(transactions)
                    logger.info(f"✅ Статус транзакции {tx_id} обновлен на {status}")
                    return True
            
            logger.warning(f"⚠️ Транзакция {tx_id} не найдена")
            return False
            
        except Exception as e:
            logger.error(f"❌ Ошибка обновления статуса: {e}")
            return False
    
    def export_to_csv(self, output_file: str = 'logs/transactions_export.csv'):
        """Экспортировать транзакции в CSV"""
        try:
            import csv
            
            transactions = self._load_transactions()
            
            if not transactions:
                logger.warning("⚠️ Нет транзакций для экспорта")
                return False
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                fieldnames = transactions[0].keys()
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                writer.writerows(transactions)
            
            logger.info(f"✅ Транзакции экспортированы в {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка экспорта: {e}")
            return False
