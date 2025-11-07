"""
TaskPay Platform Integration - Real API Client
Использует Playwright для обхода anti-bot защиты
"""
import asyncio
import json
import logging
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from playwright_stealth import stealth_async

logger = logging.getLogger(__name__)


@dataclass
class Task:
    """Модель задания"""
    id: str
    title: str
    description: str
    price: float
    category: str
    deadline: datetime
    difficulty: str
    requirements: Dict[str, Any]
    platform: str = "TaskPay"


@dataclass
class Session:
    """Модель сессии пользователя"""
    user_id: str
    email: str
    token: str
    cookies: List[Dict]
    is_authenticated: bool
    balance: float = 0.0
    rating: float = 0.0


class FingerprintManager:
    """Менеджер fingerprints для обхода anti-bot"""
    
    def __init__(self, config_path: str = "config/fingerprints.json"):
        self.config_path = Path(config_path)
        self.fingerprints = self._load_fingerprints()
        self.current_index = 0
    
    def _load_fingerprints(self) -> List[Dict]:
        """Загрузка fingerprints из конфига"""
        if not self.config_path.exists():
            logger.warning(f"Fingerprints config not found: {self.config_path}")
            return self._get_default_fingerprints()
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('fingerprints', [])
        except Exception as e:
            logger.error(f"Error loading fingerprints: {e}")
            return self._get_default_fingerprints()
    
    def _get_default_fingerprints(self) -> List[Dict]:
        """Дефолтные fingerprints"""
        return [{
            "id": "fp_default",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "viewport": {"width": 1920, "height": 1080},
            "screen": {"width": 1920, "height": 1080},
            "languages": ["ru-RU", "ru"],
            "timezone": "Europe/Moscow",
            "platform": "Win32",
            "hardware_concurrency": 8
        }]
    
    def get_next_fingerprint(self) -> Dict:
        """Получить следующий fingerprint (round-robin)"""
        if not self.fingerprints:
            return self._get_default_fingerprints()[0]
        
        fp = self.fingerprints[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.fingerprints)
        return fp


class TaskPayClient:
    """
    Реальный клиент для работы с TaskPay
    Использует Playwright вместо Selenium для лучшей скрытности
    """
    
    BASE_URL = "https://taskpay.ru"  # Замените на реальный URL
    
    def __init__(self, demo_mode: bool = True):
        """
        Args:
            demo_mode: Если True, работает без реальных запросов (для тестирования)
        """
        self.demo_mode = demo_mode
        self.fingerprint_manager = FingerprintManager()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.session: Optional[Session] = None
        
        logger.info(f"TaskPayClient initialized (demo_mode={demo_mode})")
    
    async def _init_browser(self) -> None:
        """Инициализация браузера с anti-detection"""
        if self.browser:
            return
        
        fingerprint = self.fingerprint_manager.get_next_fingerprint()
        
        playwright = await async_playwright().start()
        
        # Запуск браузера в headless режиме с anti-detection
        self.browser = await playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process'
            ]
        )
        
        # Создание контекста с fingerprint
        self.context = await self.browser.new_context(
            user_agent=fingerprint['user_agent'],
            viewport=fingerprint['viewport'],
            locale=fingerprint['languages'][0],
            timezone_id=fingerprint['timezone'],
            permissions=['geolocation'],
            geolocation={'latitude': 55.751244, 'longitude': 37.618423}  # Москва
        )
        
        self.page = await self.context.new_page()
        
        # Применить stealth mode
        await stealth_async(self.page)
        
        logger.info(f"Browser initialized with fingerprint: {fingerprint['id']}")
    
    async def _human_like_delay(self, min_ms: int = 500, max_ms: int = 2000) -> None:
        """Случайная задержка для имитации человека"""
        delay = random.randint(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)
    
    async def login(
        self,
        email: str,
        password: str,
        two_fa_code: Optional[str] = None
    ) -> Session:
        """
        Авторизация на платформе
        
        Args:
            email: Email пользователя
            password: Пароль
            two_fa_code: 2FA код (если включен)
        
        Returns:
            Session с данными пользователя
        """
        if self.demo_mode:
            logger.info(f"[DEMO] Login: {email}")
            return Session(
                user_id="demo_user_001",
                email=email,
                token="demo_token_12345",
                cookies=[],
                is_authenticated=True,
                balance=1250.50,
                rating=4.8
            )
        
        try:
            await self._init_browser()
            
            # Переход на страницу логина
            await self.page.goto(f"{self.BASE_URL}/login")
            await self._human_like_delay()
            
            # Заполнение формы
            await self.page.fill('input[name="email"]', email)
            await self._human_like_delay(200, 500)
            
            await self.page.fill('input[name="password"]', password)
            await self._human_like_delay(200, 500)
            
            # Клик по кнопке входа
            await self.page.click('button[type="submit"]')
            await self.page.wait_for_load_state('networkidle')
            
            # Обработка 2FA если требуется
            if two_fa_code and await self.page.query_selector('input[name="2fa_code"]'):
                await self.page.fill('input[name="2fa_code"]', two_fa_code)
                await self.page.click('button[type="submit"]')
                await self.page.wait_for_load_state('networkidle')
            
            # Проверка успешной авторизации
            if '/dashboard' in self.page.url:
                cookies = await self.context.cookies()
                
                # Извлечение данных пользователя
                user_data = await self.page.evaluate('''() => {
                    return {
                        balance: parseFloat(document.querySelector('.user-balance')?.textContent || 0),
                        rating: parseFloat(document.querySelector('.user-rating')?.textContent || 0),
                        userId: document.querySelector('[data-user-id]')?.dataset.userId
                    }
                }''')
                
                self.session = Session(
                    user_id=user_data.get('userId', 'unknown'),
                    email=email,
                    token=cookies[0]['value'] if cookies else '',
                    cookies=cookies,
                    is_authenticated=True,
                    balance=user_data.get('balance', 0.0),
                    rating=user_data.get('rating', 0.0)
                )
                
                logger.info(f"✅ Successfully logged in: {email}")
                return self.session
            else:
                raise Exception("Login failed - redirect to dashboard not detected")
        
        except Exception as e:
            logger.error(f"❌ Login error: {e}")
            raise
    
    async def get_available_tasks(self, limit: int = 50) -> List[Task]:
        """
        Получить доступные задания
        
        Args:
            limit: Максимальное количество заданий
        
        Returns:
            Список доступных заданий
        """
        if self.demo_mode:
            logger.info(f"[DEMO] Fetching {limit} tasks")
            return self._get_demo_tasks(limit)
        
        try:
            if not self.session or not self.session.is_authenticated:
                raise Exception("Not authenticated. Call login() first")
            
            await self.page.goto(f"{self.BASE_URL}/tasks")
            await self._human_like_delay()
            
            # Парсинг заданий
            tasks_data = await self.page.evaluate('''(limit) => {
                const taskElements = document.querySelectorAll('.task-item');
                const tasks = [];
                
                for (let i = 0; i < Math.min(taskElements.length, limit); i++) {
                    const elem = taskElements[i];
                    tasks.push({
                        id: elem.dataset.taskId,
                        title: elem.querySelector('.task-title')?.textContent,
                        description: elem.querySelector('.task-description')?.textContent,
                        price: parseFloat(elem.querySelector('.task-price')?.textContent || 0),
                        category: elem.querySelector('.task-category')?.textContent,
                        deadline: elem.querySelector('.task-deadline')?.textContent,
                        difficulty: elem.dataset.difficulty || 'medium'
                    });
                }
                
                return tasks;
            }''', limit)
            
            tasks = [
                Task(
                    id=t['id'],
                    title=t['title'],
                    description=t['description'],
                    price=t['price'],
                    category=t['category'],
                    deadline=datetime.fromisoformat(t['deadline']),
                    difficulty=t['difficulty'],
                    requirements={}
                )
                for t in tasks_data
            ]
            
            logger.info(f"✅ Fetched {len(tasks)} tasks")
            return tasks
        
        except Exception as e:
            logger.error(f"❌ Error fetching tasks: {e}")
            return []
    
    def _get_demo_tasks(self, limit: int) -> List[Task]:
        """Генерация демо-заданий для тестирования"""
        demo_tasks = []
        categories = ["Тестирование", "Копирайтинг", "Дизайн", "Программирование", "Маркетинг"]
        difficulties = ["easy", "medium", "hard"]
        
        for i in range(min(limit, 20)):
            demo_tasks.append(Task(
                id=f"demo_task_{i+1:03d}",
                title=f"Демо задание #{i+1}",
                description=f"Описание демо-задания {i+1}. Выполните тестовые действия.",
                price=round(random.uniform(50, 500), 2),
                category=random.choice(categories),
                deadline=datetime.now(),
                difficulty=random.choice(difficulties),
                requirements={"min_rating": 4.0, "experience": "beginner"}
            ))
        
        return demo_tasks
    
    async def execute_task(self, task_id: str, solution_data: Dict[str, Any]) -> bool:
        """
        Выполнить задание
        
        Args:
            task_id: ID задания
            solution_data: Данные решения
        
        Returns:
            True если задание принято
        """
        if self.demo_mode:
            logger.info(f"[DEMO] Executing task: {task_id}")
            await asyncio.sleep(random.uniform(1, 3))  # Имитация работы
            return random.random() > 0.1  # 90% успеха в demo
        
        try:
            if not self.session or not self.session.is_authenticated:
                raise Exception("Not authenticated")
            
            await self.page.goto(f"{self.BASE_URL}/tasks/{task_id}")
            await self._human_like_delay()
            
            # Заполнение формы решения
            for field, value in solution_data.items():
                selector = f'[name="{field}"]'
                if await self.page.query_selector(selector):
                    await self.page.fill(selector, str(value))
                    await self._human_like_delay(200, 500)
            
            # Отправка решения
            await self.page.click('button.submit-task')
            await self.page.wait_for_load_state('networkidle')
            
            # Проверка результата
            success_indicator = await self.page.query_selector('.success-message')
            
            if success_indicator:
                logger.info(f"✅ Task {task_id} executed successfully")
                return True
            else:
                logger.warning(f"⚠️ Task {task_id} execution failed")
                return False
        
        except Exception as e:
            logger.error(f"❌ Error executing task {task_id}: {e}")
            return False
    
    async def withdraw(self, amount: float, wallet: str) -> Optional[str]:
        """
        Вывод средств
        
        Args:
            amount: Сумма вывода
            wallet: Адрес кошелька
        
        Returns:
            ID транзакции или None
        """
        if self.demo_mode:
            logger.info(f"[DEMO] Withdrawal: {amount}₽ to {wallet}")
            return f"demo_tx_{int(datetime.now().timestamp())}"
        
        try:
            if not self.session or not self.session.is_authenticated:
                raise Exception("Not authenticated")
            
            if amount > self.session.balance:
                raise Exception(f"Insufficient balance: {self.session.balance} < {amount}")
            
            await self.page.goto(f"{self.BASE_URL}/wallet/withdraw")
            await self._human_like_delay()
            
            # Заполнение формы вывода
            await self.page.fill('input[name="amount"]', str(amount))
            await self._human_like_delay()
            
            await self.page.fill('input[name="wallet"]', wallet)
            await self._human_like_delay()
            
            # Подтверждение вывода
            await self.page.click('button.confirm-withdrawal')
            await self.page.wait_for_load_state('networkidle')
            
            # Получение ID транзакции
            tx_id = await self.page.evaluate('''() => {
                return document.querySelector('.transaction-id')?.textContent;
            }''')
            
            if tx_id:
                logger.info(f"✅ Withdrawal successful: {tx_id}")
                return tx_id
            else:
                logger.warning("⚠️ Withdrawal failed - no transaction ID")
                return None
        
        except Exception as e:
            logger.error(f"❌ Withdrawal error: {e}")
            return None
    
    async def close(self) -> None:
        """Закрытие браузера"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        logger.info("Browser closed")
    
    async def __aenter__(self):
        """Поддержка async context manager"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Автоматическое закрытие при выходе из контекста"""
        await self.close()
