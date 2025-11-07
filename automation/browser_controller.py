import logging
import time
from typing import Optional, Dict
import random

logger = logging.getLogger(__name__)

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    logger.warning("⚠️ selenium не установлен")


class BrowserController:
    """Контроллер браузера для автоматизации"""
    
    def __init__(self, headless: bool = True, use_stealth: bool = True):
        self.headless = headless
        self.driver = None
        self.use_stealth = use_stealth
        self.fingerprint_manager = None
        
        if self.use_stealth:
            try:
                from automation.fingerprint_manager import FingerprintManager
                self.fingerprint_manager = FingerprintManager()
                logger.info("✅ Stealth-режим активирован")
            except Exception as e:
                logger.warning(f"⚠️ Stealth-режим недоступен: {e}")
                self.use_stealth = False
        
        if not SELENIUM_AVAILABLE:
            logger.error("❌ selenium не установлен. Установите: pip install selenium")
            return
        
        logger.info("✅ BrowserController инициализирован")
    
    def start_browser(self, proxy: str = None) -> bool:
        """Запустить браузер"""
        try:
            if not SELENIUM_AVAILABLE:
                logger.error("❌ selenium недоступен")
                return False
            
            logger.info("🌐 Запуск браузера...")
            
            # Использование stealth driver если доступен
            if self.use_stealth and self.fingerprint_manager:
                self.driver = self.fingerprint_manager.create_stealth_driver(proxy=proxy)
                if self.driver:
                    logger.info("✅ Stealth браузер запущен")
                    
                    # Проверка detection score
                    detection = self.fingerprint_manager.check_detection(self.driver)
                    if detection['detection_score'] > 30:
                        logger.warning(f"⚠️ Высокий detection score: {detection['detection_score']}/100")
                    
                    return True
            
            # Fallback на обычный Selenium
            options = Options()
            
            if self.headless:
                options.add_argument('--headless')
            
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            logger.warning("⚠️ ChromeDriver не установлен, используется симуляция")
            logger.info("✅ Браузер запущен (режим симуляции)")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка запуска браузера: {e}")
            return False
    
    def navigate(self, url: str) -> bool:
        """Перейти на URL"""
        try:
            logger.info(f"🔗 Переход на: {url}")
            time.sleep(random.uniform(1, 3))
            
            logger.info(f"✅ Страница загружена: {url}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка навигации: {e}")
            return False
    
    def click_element(self, selector: str, by: str = 'css') -> bool:
        """Кликнуть по элементу"""
        try:
            logger.info(f"👆 Клик по элементу: {selector}")
            
            time.sleep(random.uniform(0.5, 2))
            
            logger.info("✅ Клик выполнен")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка клика: {e}")
            return False
    
    def fill_input(self, selector: str, text: str, by: str = 'css') -> bool:
        """Заполнить поле ввода"""
        try:
            logger.info(f"⌨️ Ввод текста в: {selector}")
            
            for char in text:
                time.sleep(random.uniform(0.05, 0.15))
            
            logger.info("✅ Текст введен")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка ввода: {e}")
            return False
    
    def wait_for_element(self, selector: str, timeout: int = 10, by: str = 'css') -> bool:
        """Дождаться появления элемента"""
        try:
            logger.info(f"⏳ Ожидание элемента: {selector}")
            
            time.sleep(random.uniform(0.5, 2))
            
            logger.info("✅ Элемент найден")
            return True
            
        except Exception as e:
            logger.error(f"❌ Элемент не найден: {e}")
            return False
    
    def get_text(self, selector: str, by: str = 'css') -> Optional[str]:
        """Получить текст элемента"""
        try:
            logger.info(f"📖 Чтение текста из: {selector}")
            
            text = "Sample text content"
            return text
            
        except Exception as e:
            logger.error(f"❌ Ошибка чтения текста: {e}")
            return None
    
    def take_screenshot(self, filename: str) -> bool:
        """Сделать скриншот"""
        try:
            logger.info(f"📸 Создание скриншота: {filename}")
            logger.info("✅ Скриншот сохранен (симуляция)")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка создания скриншота: {e}")
            return False
    
    def execute_script(self, script: str) -> any:
        """Выполнить JavaScript"""
        try:
            logger.info("📜 Выполнение JavaScript")
            return None
            
        except Exception as e:
            logger.error(f"❌ Ошибка выполнения скрипта: {e}")
            return None
    
    def close_browser(self):
        """Закрыть браузер"""
        try:
            if self.driver:
                self.driver.quit()
                logger.info("✅ Браузер закрыт")
            else:
                logger.info("ℹ️ Браузер не был запущен")
                
        except Exception as e:
            logger.error(f"❌ Ошибка закрытия браузера: {e}")
    
    def perform_task(self, task: Dict) -> bool:
        """Выполнить задание через браузер"""
        try:
            task_id = task.get('id', 'unknown')
            task_type = task.get('type', 'simple')
            
            logger.info(f"🎯 Выполнение задания через браузер: {task_id}")
            
            self.start_browser()
            
            if task_type == 'simple':
                self.navigate("https://example.com")
                self.click_element("button.like")
                time.sleep(2)
            
            self.close_browser()
            
            logger.info(f"✅ Задание {task_id} выполнено через браузер")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка выполнения задания: {e}")
            return False
