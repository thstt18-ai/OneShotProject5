"""
Proxy Manager для IP-ротации
Управление прокси-серверами для избежания блокировок
"""

import random
import logging
from typing import Optional, List, Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ProxyManager:
    """Менеджер прокси-серверов"""
    
    def __init__(self, proxies_file: str = 'config/proxies.txt'):
        self.proxies_file = proxies_file
        self.proxies = []
        self.current_proxy_index = 0
        self.proxy_stats = {}
        
        self.rotation_counter = 0
        self.tasks_per_rotation = 7
        
        self._load_proxies()
    
    def _load_proxies(self):
        """Загрузить список прокси из файла"""
        try:
            with open(self.proxies_file, 'r') as f:
                proxies_raw = [line.strip() for line in f if line.strip()]
                
            for proxy in proxies_raw:
                self.proxies.append({
                    'address': proxy,
                    'type': self._detect_proxy_type(proxy),
                    'failures': 0,
                    'successes': 0,
                    'last_used': None
                })
            
            if self.proxies:
                logger.info(f"✅ Загружено {len(self.proxies)} прокси")
            else:
                logger.warning("⚠️ Прокси не загружены, работа без прокси")
                self._add_fallback_proxies()
                
        except FileNotFoundError:
            logger.warning(f"Файл {self.proxies_file} не найден, используются fallback прокси")
            self._add_fallback_proxies()
    
    def _detect_proxy_type(self, proxy_str: str) -> str:
        """Определить тип прокси"""
        if proxy_str.startswith('socks5://'):
            return 'socks5'
        elif proxy_str.startswith('socks4://'):
            return 'socks4'
        elif proxy_str.startswith('http://'):
            return 'http'
        elif proxy_str.startswith('https://'):
            return 'https'
        else:
            return 'http'
    
    def _add_fallback_proxies(self):
        """Добавить fallback прокси (mock)"""
        self.proxies = [
            {
                'address': '185.162.228.100:3128',
                'type': 'http',
                'failures': 0,
                'successes': 0,
                'last_used': None
            },
            {
                'address': '45.67.231.58:8080',
                'type': 'http',
                'failures': 0,
                'successes': 0,
                'last_used': None
            }
        ]
        logger.info(f"📝 Добавлены {len(self.proxies)} fallback прокси (для демо)")
    
    def get_current_proxy(self) -> Optional[Dict]:
        """Получить текущий прокси"""
        if not self.proxies:
            return None
        
        return self.proxies[self.current_proxy_index]
    
    def rotate_proxy(self) -> str:
        """Ротировать прокси"""
        if not self.proxies:
            return "direct"
        
        self.rotation_counter += 1
        
        available_proxies = [p for p in self.proxies if p['failures'] < 3]
        
        if not available_proxies:
            logger.warning("⚠️ Все прокси заблокированы, сброс счётчиков")
            for proxy in self.proxies:
                proxy['failures'] = 0
            available_proxies = self.proxies
        
        next_proxy = random.choice(available_proxies)
        self.current_proxy_index = self.proxies.index(next_proxy)
        
        next_proxy['last_used'] = datetime.now()
        
        logger.info(f"🔄 Ротация прокси: {next_proxy['address']}")
        
        return next_proxy['address']
    
    def should_rotate(self) -> bool:
        """Проверить, нужна ли ротация"""
        return self.rotation_counter >= self.tasks_per_rotation
    
    def mark_proxy_success(self, proxy_address: Optional[str] = None):
        """Отметить успешное использование прокси"""
        if not proxy_address:
            proxy = self.get_current_proxy()
        else:
            proxy = next((p for p in self.proxies if p['address'] == proxy_address), None)
        
        if proxy:
            proxy['successes'] += 1
            logger.debug(f"✅ Прокси {proxy['address']}: успех #{proxy['successes']}")
    
    def mark_proxy_failure(self, proxy_address: Optional[str] = None):
        """Отметить неудачу прокси"""
        if not proxy_address:
            proxy = self.get_current_proxy()
        else:
            proxy = next((p for p in self.proxies if p['address'] == proxy_address), None)
        
        if proxy:
            proxy['failures'] += 1
            logger.warning(f"❌ Прокси {proxy['address']}: провал #{proxy['failures']}")
            
            if proxy['failures'] >= 3:
                logger.error(f"🚫 Прокси {proxy['address']} временно отключён")
    
    def get_proxy_for_requests(self) -> Optional[Dict]:
        """Получить прокси для библиотеки requests"""
        current = self.get_current_proxy()
        
        if not current:
            return None
        
        proxy_dict = {
            'http': current['address'],
            'https': current['address']
        }
        
        return proxy_dict
    
    def get_proxy_for_selenium(self) -> Optional[str]:
        """Получить прокси для Selenium"""
        current = self.get_current_proxy()
        
        if not current:
            return None
        
        return current['address']
    
    def get_stats(self) -> Dict:
        """Получить статистику прокси"""
        if not self.proxies:
            return {'total': 0, 'active': 0, 'blocked': 0}
        
        blocked = sum(1 for p in self.proxies if p['failures'] >= 3)
        active = len(self.proxies) - blocked
        
        return {
            'total': len(self.proxies),
            'active': active,
            'blocked': blocked,
            'current': self.get_current_proxy()['address'] if self.get_current_proxy() else 'none',
            'rotation_count': self.rotation_counter
        }
    
    def reset_all_failures(self):
        """Сбросить все счётчики провалов"""
        for proxy in self.proxies:
            proxy['failures'] = 0
        logger.info("🔄 Все счётчики провалов сброшены")
