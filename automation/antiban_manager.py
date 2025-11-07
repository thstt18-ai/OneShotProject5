"""
Anti-Ban Manager
Управление браузерными профилями, User-Agent, IP-ротацией для избежания блокировок
"""

import random
import time
import logging
from typing import Dict, Optional

try:
    from fake_useragent import UserAgent
    FAKE_UA_AVAILABLE = True
except ImportError:
    FAKE_UA_AVAILABLE = False

logger = logging.getLogger(__name__)


class AntiBanManager:
    """Менеджер анти-бан протоколов"""
    
    def __init__(self, proxy_manager=None):
        self.proxy_manager = proxy_manager
        
        if FAKE_UA_AVAILABLE:
            self.ua_generator = UserAgent()
        else:
            self.ua_generator = None
        
        self.current_profile = None
        self.tasks_with_current_profile = 0
        self.profile_rotation_threshold = 7
        
        self.break_counter = 0
        self.tasks_per_break = 12
        
        self.platform_limits = {
            'taskpay': {'max_per_hour': 20, 'current': 0, 'reset_time': time.time()},
            'yandex_toloka': {'max_per_hour': 18, 'current': 0, 'reset_time': time.time()},
            'vktarget': {'max_per_hour': 15, 'current': 0, 'reset_time': time.time()},
            'twocaptcha': {'max_per_hour': 25, 'current': 0, 'reset_time': time.time()},
            'kwork': {'max_per_hour': 10, 'current': 0, 'reset_time': time.time()}
        }
    
    def generate_browser_profile(self) -> Dict:
        """Создать уникальный браузерный профиль"""
        if self.ua_generator and FAKE_UA_AVAILABLE:
            user_agent = self.ua_generator.random
        else:
            user_agent = self._get_fallback_user_agent()
        
        profile = {
            'user_agent': user_agent,
            'screen_resolution': random.choice([
                '1920x1080', '1366x768', '1440x900', 
                '1536x864', '1280x720', '1600x900'
            ]),
            'timezone': 'Europe/Moscow',
            'languages': random.choice([
                'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
                'ru-RU,ru;q=0.9',
                'ru;q=0.9,en-US;q=0.8'
            ]),
            'platform': random.choice(['Win32', 'Linux x86_64', 'MacIntel']),
            'vendor': random.choice(['Google Inc.', '', 'Apple Computer, Inc.']),
            'webgl_vendor': random.choice(['Intel Inc.', 'NVIDIA Corporation', 'AMD']),
            'hardware_concurrency': random.choice([2, 4, 8, 16]),
            'device_memory': random.choice([4, 8, 16]),
            'color_depth': 24,
            'pixel_ratio': random.choice([1, 1.5, 2])
        }
        
        self.current_profile = profile
        self.tasks_with_current_profile = 0
        
        logger.info(f"🆕 Новый браузерный профиль создан")
        
        return profile
    
    def _get_fallback_user_agent(self) -> str:
        """Fallback User-Agent если библиотека недоступна"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        return random.choice(user_agents)
    
    def apply_profile_to_selenium(self, driver, profile: Optional[Dict] = None):
        """Применить профиль к Selenium WebDriver"""
        if profile is None:
            profile = self.current_profile or self.generate_browser_profile()
        
        try:
            driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                'userAgent': profile['user_agent'],
                'platform': profile['platform']
            })
            
            driver.execute_script(f"""
                Object.defineProperty(navigator, 'webdriver', {{get: () => undefined}});
                Object.defineProperty(navigator, 'languages', {{get: () => {profile['languages'].split(',')} }});
                Object.defineProperty(navigator, 'hardwareConcurrency', {{get: () => {profile['hardware_concurrency']} }});
            """)
            
            logger.info("✅ Профиль применён к браузеру")
            
        except Exception as e:
            logger.warning(f"Не удалось применить полный профиль: {e}")
    
    def should_rotate_profile(self) -> bool:
        """Проверить, нужно ли ротировать профиль"""
        self.tasks_with_current_profile += 1
        return self.tasks_with_current_profile >= self.profile_rotation_threshold
    
    def rotate_if_needed(self, driver=None):
        """Ротировать профиль если необходимо"""
        if self.should_rotate_profile():
            logger.info("🔄 Ротация профиля...")
            
            new_profile = self.generate_browser_profile()
            
            if self.proxy_manager:
                new_ip = self.proxy_manager.rotate_proxy()
                logger.info(f"🌍 Новый IP: {new_ip}")
            
            if driver:
                self.apply_profile_to_selenium(driver, new_profile)
            
            time.sleep(random.uniform(30, 60))
            
            return new_profile
        
        return self.current_profile
    
    def get_humanized_delay(self, task_type: str) -> float:
        """Получить человекоподобную задержку между действиями"""
        delays = {
            'simple': (30, 90),
            'medium': (120, 300),
            'complex': (600, 900),
            'between_clicks': (0.5, 2.5),
            'typing': (0.1, 0.3)
        }
        
        min_delay, max_delay = delays.get(task_type, (1, 5))
        return random.uniform(min_delay, max_delay)
    
    def check_and_take_break(self) -> bool:
        """Проверить и взять перерыв если нужно"""
        self.break_counter += 1
        
        if self.break_counter >= self.tasks_per_break:
            logger.info("☕ Искусственный перерыв (10 минут)...")
            self.break_counter = 0
            time.sleep(random.uniform(540, 660))
            return True
        
        return False
    
    def can_execute_task(self, platform: str) -> bool:
        """Проверить, можно ли выполнять задание на платформе (лимиты)"""
        if platform not in self.platform_limits:
            return True
        
        limits = self.platform_limits[platform]
        
        current_time = time.time()
        if current_time - limits['reset_time'] >= 3600:
            limits['current'] = 0
            limits['reset_time'] = current_time
        
        max_allowed = int(limits['max_per_hour'] * 0.4)
        
        if limits['current'] >= max_allowed:
            logger.warning(f"⚠️ Достигнут лимит на {platform}: {limits['current']}/{max_allowed}")
            return False
        
        return True
    
    def register_task_execution(self, platform: str):
        """Зарегистрировать выполнение задания"""
        if platform in self.platform_limits:
            self.platform_limits[platform]['current'] += 1
    
    def get_safe_limits_status(self) -> Dict:
        """Получить статус безопасных лимитов"""
        status = {}
        
        for platform, limits in self.platform_limits.items():
            max_allowed = int(limits['max_per_hour'] * 0.4)
            remaining = max_allowed - limits['current']
            
            status[platform] = {
                'current': limits['current'],
                'max_safe': max_allowed,
                'remaining': max(0, remaining),
                'percentage_used': round((limits['current'] / max_allowed) * 100, 1) if max_allowed > 0 else 0
            }
        
        return status
    
    def reset_limits(self, platform: Optional[str] = None):
        """Сбросить лимиты"""
        if platform:
            if platform in self.platform_limits:
                self.platform_limits[platform]['current'] = 0
                self.platform_limits[platform]['reset_time'] = time.time()
        else:
            for limits in self.platform_limits.values():
                limits['current'] = 0
                limits['reset_time'] = time.time()
