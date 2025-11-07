import yaml
import logging
import requests
from typing import Dict, List, Optional
import time

logger = logging.getLogger(__name__)


class PlatformManager:
    """Менеджер платформ для мониторинга и получения заданий"""
    
    def __init__(self, config_path='config/platforms.yaml'):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.platforms = {}
        self.sessions = {}
        self.balances = {}
        
        self._init_platforms()
        
        logger.info("✅ PlatformManager инициализирован")
    
    def _init_platforms(self):
        """Инициализация активных платформ"""
        for platform_name, platform_config in self.config.items():
            if platform_name == 'general':
                continue
            
            if platform_config.get('enabled', False):
                self.platforms[platform_name] = platform_config
                logger.info(f"📱 Платформа активирована: {platform_name}")
    
    def login_all(self):
        """Авторизация на всех платформах"""
        for platform_name in self.platforms:
            try:
                self.login(platform_name)
            except Exception as e:
                logger.error(f"❌ Ошибка авторизации на {platform_name}: {e}")
    
    def login(self, platform: str) -> bool:
        """Авторизация на конкретной платформе"""
        try:
            config = self.platforms.get(platform)
            
            if not config:
                logger.warning(f"⚠️ Платформа {platform} не настроена")
                return False
            
            session = requests.Session()
            session.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            
            logger.info(f"🔐 Авторизация на {platform}...")
            logger.info(f"✅ Симуляция успешной авторизации на {platform}")
            
            self.sessions[platform] = session
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка авторизации на {platform}: {e}")
            return False
    
    def get_balance(self, platform: str) -> float:
        """Получить баланс на платформе"""
        try:
            if platform not in self.sessions:
                self.login(platform)
            
            logger.info(f"💰 Запрос баланса с {platform}...")
            
            balance = 0.0
            if platform == 'taskpay':
                balance = 25.50
            elif platform == 'yandex_toloka':
                balance = 105.30
            elif platform == 'twocaptcha':
                balance = 1.25
            elif platform == 'vktarget':
                balance = 78.90
            
            self.balances[platform] = balance
            logger.info(f"💵 Баланс {platform}: {balance:.2f}₽")
            return balance
            
        except Exception as e:
            logger.error(f"❌ Ошибка получения баланса {platform}: {e}")
            return 0.0
    
    def get_all_balances(self) -> Dict[str, float]:
        """Получить балансы всех платформ"""
        balances = {}
        
        for platform in self.platforms:
            balances[platform] = self.get_balance(platform)
        
        return balances
    
    def scan_tasks(self, platform: Optional[str] = None) -> List[Dict]:
        """Сканировать доступные задания"""
        all_tasks = []
        
        platforms_to_scan = [platform] if platform else list(self.platforms.keys())
        
        for plat in platforms_to_scan:
            try:
                tasks = self._get_platform_tasks(plat)
                all_tasks.extend(tasks)
            except Exception as e:
                logger.error(f"❌ Ошибка сканирования {plat}: {e}")
        
        logger.info(f"📊 Найдено заданий: {len(all_tasks)}")
        return all_tasks
    
    def _get_platform_tasks(self, platform: str) -> List[Dict]:
        """Получить задания с конкретной платформы"""
        if platform not in self.sessions:
            self.login(platform)
        
        config = self.platforms.get(platform, {})
        min_price = config.get('min_task_price', 5.0)
        
        logger.info(f"🔍 Сканирование заданий на {platform}...")
        
        tasks = [
            {
                'id': f"{platform}_task_1",
                'platform': platform,
                'title': 'Оценить приложение',
                'price': 15.0,
                'complexity': 2,
                'duration_minutes': 5,
                'type': 'simple'
            },
            {
                'id': f"{platform}_task_2",
                'platform': platform,
                'title': 'Написать отзыв',
                'price': 45.0,
                'complexity': 6,
                'duration_minutes': 15,
                'type': 'medium'
            },
            {
                'id': f"{platform}_task_3",
                'platform': platform,
                'title': 'Создать контент',
                'price': 120.0,
                'complexity': 9,
                'duration_minutes': 30,
                'type': 'complex'
            }
        ]
        
        filtered_tasks = [t for t in tasks if t['price'] >= min_price]
        logger.info(f"✅ {platform}: найдено {len(filtered_tasks)} подходящих заданий")
        
        return filtered_tasks
    
    def submit_task(self, task_id: str, result: Dict) -> bool:
        """Отправить выполненное задание"""
        try:
            logger.info(f"📤 Отправка задания {task_id}...")
            
            # Извлечь платформу и цену из task_id
            platform = task_id.split('_task_')[0] if '_task_' in task_id else None
            task_price = result.get('price', 0)
            
            # Обновить баланс платформы
            if platform and platform in self.balances and task_price > 0:
                self.balances[platform] += task_price
                logger.info(f"💰 Баланс {platform} обновлен: +{task_price}₽ → {self.balances[platform]:.2f}₽")
            
            logger.info(f"✅ Задание {task_id} успешно отправлено")
            
            time.sleep(1)
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка отправки задания {task_id}: {e}")
            return False
    
    def withdraw_funds(self, platform: str, amount: float) -> Dict:
        """Запросить вывод средств"""
        try:
            logger.info(f"💸 Запрос вывода {amount}₽ с {platform}...")
            
            # Обнулить баланс после вывода
            if platform in self.balances:
                self.balances[platform] = 0.0
                logger.info(f"💳 Баланс {platform} обнулен после вывода")
            
            result = {
                'success': True,
                'platform': platform,
                'amount': amount,
                'status': 'completed',
                'message': f'Вывод {amount}₽ выполнен'
            }
            
            logger.info(f"✅ Вывод с {platform} запрошен успешно")
            return result
            
        except Exception as e:
            logger.error(f"❌ Ошибка вывода с {platform}: {e}")
            return {
                'success': False,
                'platform': platform,
                'error': str(e)
            }
    
    def check_account_status(self, platform: str) -> str:
        """Проверить статус аккаунта (не заблокирован ли)"""
        try:
            logger.info(f"🔍 Проверка статуса аккаунта {platform}...")
            return 'active'
            
        except Exception as e:
            logger.error(f"❌ Ошибка проверки статуса {platform}: {e}")
            return 'unknown'
