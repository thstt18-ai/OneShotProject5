import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class AccountRotator:
    """Система multi-account rotation для избежания банов"""
    
    def __init__(self):
        self.accounts: Dict[str, List[Dict]] = {
            'taskpay': [
                {'id': 'taskpay_acc1', 'status': 'active', 'last_used': None, 'ban_count': 0},
                {'id': 'taskpay_acc2', 'status': 'active', 'last_used': None, 'ban_count': 0},
                {'id': 'taskpay_acc3', 'status': 'active', 'last_used': None, 'ban_count': 0}
            ],
            'yandex_toloka': [
                {'id': 'toloka_acc1', 'status': 'active', 'last_used': None, 'ban_count': 0},
                {'id': 'toloka_acc2', 'status': 'active', 'last_used': None, 'ban_count': 0},
                {'id': 'toloka_acc3', 'status': 'active', 'last_used': None, 'ban_count': 0}
            ],
            'twocaptcha': [
                {'id': 'captcha_acc1', 'status': 'active', 'last_used': None, 'ban_count': 0}
            ],
            'vktarget': [
                {'id': 'vk_acc1', 'status': 'active', 'last_used': None, 'ban_count': 0},
                {'id': 'vk_acc2', 'status': 'active', 'last_used': None, 'ban_count': 0}
            ]
        }
        
        self.current_accounts: Dict[str, str] = {}
        self.rotation_interval_minutes = 120
        
        logger.info("✅ AccountRotator инициализирован")
    
    def get_account(self, platform: str) -> Optional[Dict]:
        """Получить активный аккаунт для платформы"""
        if platform not in self.accounts:
            logger.warning(f"⚠️ Неизвестная платформа: {platform}")
            return None
        
        if platform in self.current_accounts:
            current_id = self.current_accounts[platform]
            account = next((a for a in self.accounts[platform] if a['id'] == current_id), None)
            
            if account and account['status'] == 'active':
                if self._should_rotate(account):
                    return self._rotate_account(platform)
                return account
        
        return self._rotate_account(platform)
    
    def _should_rotate(self, account: Dict) -> bool:
        """Нужна ли ротация аккаунта"""
        if account['last_used'] is None:
            return False
        
        time_since_use = datetime.now() - account['last_used']
        return time_since_use.total_seconds() >= self.rotation_interval_minutes * 60
    
    def _rotate_account(self, platform: str) -> Optional[Dict]:
        """Ротация на следующий аккаунт"""
        available_accounts = [
            a for a in self.accounts[platform] 
            if a['status'] == 'active'
        ]
        
        if not available_accounts:
            logger.error(f"❌ Нет доступных аккаунтов для {platform}")
            return None
        
        available_accounts.sort(key=lambda a: a['last_used'] if a['last_used'] else datetime.min)
        
        next_account = available_accounts[0]
        next_account['last_used'] = datetime.now()
        self.current_accounts[platform] = next_account['id']
        
        logger.info(f"🔄 Ротация на аккаунт {next_account['id']} для {platform}")
        return next_account
    
    def mark_banned(self, platform: str, account_id: str):
        """Отметить аккаунт как забаненный"""
        if platform not in self.accounts:
            return
        
        for account in self.accounts[platform]:
            if account['id'] == account_id:
                account['status'] = 'banned'
                account['ban_count'] += 1
                logger.error(f"🚫 Аккаунт {account_id} забанен (всего банов: {account['ban_count']})")
                
                if platform in self.current_accounts and self.current_accounts[platform] == account_id:
                    self._rotate_account(platform)
                break
    
    def add_account(self, platform: str, account_id: str):
        """Добавить новый резервный аккаунт"""
        if platform not in self.accounts:
            self.accounts[platform] = []
        
        new_account = {
            'id': account_id,
            'status': 'active',
            'last_used': None,
            'ban_count': 0
        }
        
        self.accounts[platform].append(new_account)
        logger.info(f"➕ Добавлен новый аккаунт {account_id} для {platform}")
    
    def get_stats(self) -> Dict:
        """Статистика по аккаунтам"""
        stats = {}
        
        for platform, accounts in self.accounts.items():
            active_count = sum(1 for a in accounts if a['status'] == 'active')
            banned_count = sum(1 for a in accounts if a['status'] == 'banned')
            total_bans = sum(a['ban_count'] for a in accounts)
            
            stats[platform] = {
                'total': len(accounts),
                'active': active_count,
                'banned': banned_count,
                'total_bans': total_bans
            }
        
        return stats
