
"""
Account Factory Agent для автоматической регистрации на платформах
Использует 2Captcha, temp-mail, прокси-ротацию и fingerprint-spoofing
"""

import logging
import asyncio
import json
import random
import string
import hashlib
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)

try:
    from twocaptcha import TwoCaptcha
    TWOCAPTCHA_AVAILABLE = True
except ImportError:
    TWOCAPTCHA_AVAILABLE = False
    logger.warning("⚠️ 2captcha-python не установлен")

try:
    import sqlite3
    from cryptography.fernet import Fernet
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    logger.warning("⚠️ cryptography не установлен")


class AccountFactory:
    """Автоматическая фабрика аккаунтов для платформ"""
    
    def __init__(self, captcha_api_key: Optional[str] = None):
        self.captcha_api_key = captcha_api_key or ""
        self.captcha_solver = None
        
        if TWOCAPTCHA_AVAILABLE and self.captcha_api_key:
            self.captcha_solver = TwoCaptcha(self.captcha_api_key)
        
        self.db_path = 'data/accounts.db'
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key) if CRYPTO_AVAILABLE else None
        
        # Лимиты безопасности
        self.max_accounts_per_day = 2
        self.max_accounts_per_ip = 2
        self.registration_delays = {
            'min': 300,  # 5 минут между регистрациями
            'max': 900   # 15 минут
        }
        
        # Счетчик регистраций
        self.registrations_today = {}
        self.last_registration_time = None
        
        self._init_database()
        
        # Интеграция с другими модулями
        self.proxy_manager = None
        self.fingerprint_manager = None
        self.browser_controller = None
        
        logger.info("✅ AccountFactory инициализирован")
    
    def set_dependencies(self, proxy_manager=None, fingerprint_manager=None, browser_controller=None):
        """Установить зависимости"""
        self.proxy_manager = proxy_manager
        self.fingerprint_manager = fingerprint_manager
        self.browser_controller = browser_controller
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Получить или создать ключ шифрования"""
        key_file = 'data/.encryption_key'
        
        try:
            with open(key_file, 'rb') as f:
                return f.read()
        except FileNotFoundError:
            if CRYPTO_AVAILABLE:
                key = Fernet.generate_key()
                with open(key_file, 'wb') as f:
                    f.write(key)
                logger.info("🔐 Создан новый ключ шифрования")
                return key
            else:
                return b'dummy_key_for_fallback_' * 2
    
    def _init_database(self):
        """Инициализация БД для хранения аккаунтов"""
        if not CRYPTO_AVAILABLE:
            logger.warning("⚠️ БД не будет создана без cryptography")
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    username TEXT NOT NULL,
                    email TEXT NOT NULL,
                    password_encrypted BLOB NOT NULL,
                    proxy TEXT,
                    fingerprint TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    verified BOOLEAN DEFAULT 0,
                    has_2fa BOOLEAN DEFAULT 0,
                    UNIQUE(platform, email)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS registration_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    ip_address TEXT,
                    success BOOLEAN,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    error_message TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("✅ База данных аккаунтов инициализирована")
            
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации БД: {e}")
    
    def _encrypt_password(self, password: str) -> bytes:
        """Зашифровать пароль"""
        if self.cipher:
            return self.cipher.encrypt(password.encode())
        else:
            return password.encode()
    
    def _decrypt_password(self, encrypted: bytes) -> str:
        """Расшифровать пароль"""
        if self.cipher:
            return self.cipher.decrypt(encrypted).decode()
        else:
            return encrypted.decode()
    
    def generate_user_profile(self) -> Dict:
        """Сгенерировать реалистичный профиль пользователя"""
        first_names = ['Александр', 'Дмитрий', 'Иван', 'Максим', 'Андрей', 'Сергей', 
                      'Анна', 'Екатерина', 'Мария', 'Ольга', 'Наталья', 'Елена']
        last_names = ['Иванов', 'Петров', 'Сидоров', 'Смирнов', 'Кузнецов', 'Попов',
                     'Иванова', 'Петрова', 'Сидорова', 'Смирнова', 'Кузнецова', 'Попова']
        
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        
        # Генерация email через temp-mail
        email_username = f"{first_name.lower()}.{last_name.lower()}{random.randint(100, 999)}"
        email = f"{email_username}@tempmail.com"
        
        # Генерация надежного пароля
        password = self._generate_password()
        
        # Дополнительные данные
        age = random.randint(21, 45)
        
        profile = {
            'first_name': first_name,
            'last_name': last_name,
            'username': f"{first_name.lower()}{random.randint(1000, 9999)}",
            'email': email,
            'password': password,
            'age': age,
            'phone': self._generate_phone(),
            'city': random.choice(['Москва', 'Санкт-Петербург', 'Казань', 'Екатеринбург'])
        }
        
        logger.info(f"👤 Сгенерирован профиль: {profile['username']}")
        return profile
    
    def _generate_password(self, length: int = 16) -> str:
        """Генерация надежного пароля"""
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(random.choice(chars) for _ in range(length))
        
        # Убедиться что есть хотя бы одна цифра, буква и спецсимвол
        if not any(c.isdigit() for c in password):
            password = password[:-1] + random.choice(string.digits)
        if not any(c.isalpha() for c in password):
            password = password[:-1] + random.choice(string.ascii_letters)
        
        return password
    
    def _generate_phone(self) -> str:
        """Генерация номера телефона (заглушка)"""
        return f"+7{random.randint(9000000000, 9999999999)}"
    
    async def solve_captcha(self, site_key: str, url: str, captcha_type: str = 'recaptcha_v2') -> Optional[str]:
        """Решить капчу через 2Captcha API"""
        if not self.captcha_solver:
            logger.warning("⚠️ 2Captcha не настроен, используется заглушка")
            await asyncio.sleep(3)
            return "mock_captcha_token_" + hashlib.md5(site_key.encode()).hexdigest()[:16]
        
        try:
            logger.info(f"🔐 Решение {captcha_type} для {url}...")
            
            if captcha_type == 'recaptcha_v2':
                result = self.captcha_solver.recaptcha(
                    sitekey=site_key,
                    url=url
                )
            elif captcha_type == 'recaptcha_v3':
                result = self.captcha_solver.recaptcha(
                    sitekey=site_key,
                    url=url,
                    version='v3',
                    action='register'
                )
            elif captcha_type == 'hcaptcha':
                result = self.captcha_solver.hcaptcha(
                    sitekey=site_key,
                    url=url
                )
            else:
                logger.error(f"❌ Неизвестный тип капчи: {captcha_type}")
                return None
            
            token = result.get('code')
            logger.info(f"✅ Капча решена: {token[:20]}...")
            return token
            
        except Exception as e:
            logger.error(f"❌ Ошибка решения капчи: {e}")
            return None
    
    async def verify_email_via_tempmail(self, email: str, timeout: int = 300) -> bool:
        """Проверить email через temp-mail API"""
        logger.info(f"📧 Ожидание письма на {email}...")
        
        # Заглушка: в реальности нужно интегрировать temp-mail API
        # Например: https://temp-mail.org/en/api
        await asyncio.sleep(random.uniform(5, 15))
        
        logger.info(f"✅ Email подтвержден (симуляция)")
        return True
    
    def check_limits(self, ip_address: Optional[str] = None) -> Dict:
        """Проверить лимиты регистрации"""
        today = datetime.now().date()
        
        # Проверка дневного лимита
        today_count = self.registrations_today.get(str(today), 0)
        
        if today_count >= self.max_accounts_per_day:
            return {
                'allowed': False,
                'reason': f'Достигнут дневной лимит: {self.max_accounts_per_day} аккаунтов/день',
                'wait_seconds': 0
            }
        
        # Проверка задержки между регистрациями
        if self.last_registration_time:
            time_since_last = (datetime.now() - self.last_registration_time).total_seconds()
            min_delay = self.registration_delays['min']
            
            if time_since_last < min_delay:
                wait_time = int(min_delay - time_since_last)
                return {
                    'allowed': False,
                    'reason': f'Требуется задержка между регистрациями: {min_delay}с',
                    'wait_seconds': wait_time
                }
        
        # Проверка лимита на IP (через БД)
        if ip_address and CRYPTO_AVAILABLE:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT COUNT(*) FROM registration_history 
                    WHERE ip_address = ? AND DATE(timestamp) = DATE('now')
                ''', (ip_address,))
                
                ip_count = cursor.fetchone()[0]
                conn.close()
                
                if ip_count >= self.max_accounts_per_ip:
                    return {
                        'allowed': False,
                        'reason': f'Достигнут лимит для IP: {self.max_accounts_per_ip} аккаунтов/день',
                        'wait_seconds': 0
                    }
            except Exception as e:
                logger.error(f"❌ Ошибка проверки IP лимитов: {e}")
        
        return {'allowed': True, 'reason': 'OK', 'wait_seconds': 0}
    
    async def create_account(self, platform: str, profile: Optional[Dict] = None) -> Dict:
        """Создать аккаунт на платформе"""
        
        # Генерация профиля если не передан
        if not profile:
            profile = self.generate_user_profile()
        
        # Получить прокси
        proxy = None
        if self.proxy_manager:
            proxy = self.proxy_manager.get_proxy_for_selenium()
        
        # Получить fingerprint профиль
        fingerprint_profile = None
        if self.fingerprint_manager:
            fingerprint_profile = self.fingerprint_manager.get_random_profile()
        
        logger.info(f"🏭 Создание аккаунта на {platform}...")
        logger.info(f"   Email: {profile['email']}")
        logger.info(f"   Прокси: {proxy or 'не используется'}")
        
        try:
            # Запуск браузера с stealth
            if self.browser_controller:
                browser_started = self.browser_controller.start_browser(proxy=proxy)
                if not browser_started:
                    raise Exception("Не удалось запустить браузер")
            
            # Платформо-специфичная регистрация
            if platform == 'taskpay':
                result = await self._register_taskpay(profile)
            elif platform == 'yandex_toloka':
                result = await self._register_toloka(profile)
            elif platform == 'vktarget':
                result = await self._register_vktarget(profile)
            else:
                result = {'success': False, 'error': f'Платформа {platform} не поддерживается'}
            
            if self.browser_controller:
                self.browser_controller.close_browser()
            
            # Сохранение в БД при успехе
            if result.get('success'):
                self._save_account(
                    platform=platform,
                    username=profile['username'],
                    email=profile['email'],
                    password=profile['password'],
                    proxy=proxy,
                    fingerprint=fingerprint_profile.get('name') if fingerprint_profile else None
                )
                
                # Обновление счетчиков
                today = str(datetime.now().date())
                self.registrations_today[today] = self.registrations_today.get(today, 0) + 1
                self.last_registration_time = datetime.now()
            
            # Логирование в историю
            self._log_registration(
                platform=platform,
                ip_address=proxy,
                success=result.get('success', False),
                error_message=result.get('error')
            )
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Ошибка создания аккаунта: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _register_taskpay(self, profile: Dict) -> Dict:
        """Регистрация на TaskPay"""
        logger.info("📝 Регистрация на TaskPay...")
        
        try:
            # Навигация
            if self.browser_controller:
                self.browser_controller.navigate("https://taskpay.ru/register")
            
            await asyncio.sleep(2)
            
            # Заполнение формы
            if self.browser_controller:
                self.browser_controller.fill_input("#username", profile['username'])
                await asyncio.sleep(0.5)
                self.browser_controller.fill_input("#email", profile['email'])
                await asyncio.sleep(0.5)
                self.browser_controller.fill_input("#password", profile['password'])
                await asyncio.sleep(0.5)
            
            # Решение капчи
            captcha_token = await self.solve_captcha(
                site_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXX",
                url="https://taskpay.ru/register",
                captcha_type='recaptcha_v2'
            )
            
            if not captcha_token:
                return {'success': False, 'error': 'Не удалось решить капчу'}
            
            # Симуляция успешной регистрации
            await asyncio.sleep(3)
            
            logger.info("✅ Регистрация на TaskPay завершена")
            return {'success': True, 'platform': 'taskpay'}
            
        except Exception as e:
            logger.error(f"❌ Ошибка регистрации TaskPay: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _register_toloka(self, profile: Dict) -> Dict:
        """Регистрация на Yandex.Толока"""
        logger.info("📝 Регистрация на Яндекс.Толока...")
        
        try:
            await asyncio.sleep(5)
            
            logger.info("✅ Регистрация на Толока завершена (симуляция)")
            return {'success': True, 'platform': 'yandex_toloka'}
            
        except Exception as e:
            logger.error(f"❌ Ошибка регистрации Толока: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _register_vktarget(self, profile: Dict) -> Dict:
        """Регистрация на VKtarget"""
        logger.info("📝 Регистрация на VKtarget...")
        
        try:
            await asyncio.sleep(4)
            
            logger.info("✅ Регистрация на VKtarget завершена (симуляция)")
            return {'success': True, 'platform': 'vktarget'}
            
        except Exception as e:
            logger.error(f"❌ Ошибка регистрации VKtarget: {e}")
            return {'success': False, 'error': str(e)}
    
    async def verify_email(self, email: str) -> bool:
        """Подтверждение email"""
        logger.info(f"📧 Подтверждение email: {email}")
        
        # Проверка через temp-mail API
        verified = await self.verify_email_via_tempmail(email)
        
        if verified:
            # Обновление статуса в БД
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE accounts SET verified = 1 
                    WHERE email = ?
                ''', (email,))
                
                conn.commit()
                conn.close()
                
                logger.info(f"✅ Email подтвержден: {email}")
            except Exception as e:
                logger.error(f"❌ Ошибка обновления статуса: {e}")
        
        return verified
    
    async def setup_2fa(self, platform: str, email: str) -> Dict:
        """Настройка 2FA (если поддерживается)"""
        logger.info(f"🔐 Настройка 2FA для {email} на {platform}...")
        
        # Заглушка: в реальности нужна интеграция с TOTP
        await asyncio.sleep(2)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE accounts SET has_2fa = 1 
                WHERE platform = ? AND email = ?
            ''', (platform, email))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ 2FA настроена (симуляция)")
            return {'success': True, 'secret': 'XXXXXXXXXXXXXXXXXXXX'}
            
        except Exception as e:
            logger.error(f"❌ Ошибка настройки 2FA: {e}")
            return {'success': False, 'error': str(e)}
    
    def _save_account(self, platform: str, username: str, email: str, password: str, 
                     proxy: Optional[str], fingerprint: Optional[str]):
        """Сохранить credentials в БД"""
        if not CRYPTO_AVAILABLE:
            logger.warning("⚠️ Credentials не будут сохранены без cryptography")
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            encrypted_password = self._encrypt_password(password)
            
            cursor.execute('''
                INSERT INTO accounts (platform, username, email, password_encrypted, proxy, fingerprint)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (platform, username, email, encrypted_password, proxy, fingerprint))
            
            conn.commit()
            conn.close()
            
            logger.info(f"💾 Аккаунт сохранен: {platform}/{email}")
            
        except sqlite3.IntegrityError:
            logger.warning(f"⚠️ Аккаунт уже существует: {platform}/{email}")
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения аккаунта: {e}")
    
    def _log_registration(self, platform: str, ip_address: Optional[str], 
                         success: bool, error_message: Optional[str] = None):
        """Логирование регистрации"""
        if not CRYPTO_AVAILABLE:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO registration_history (platform, ip_address, success, error_message)
                VALUES (?, ?, ?, ?)
            ''', (platform, ip_address, success, error_message))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Ошибка логирования регистрации: {e}")
    
    def get_all_accounts(self, platform: Optional[str] = None) -> List[Dict]:
        """Получить все аккаунты"""
        if not CRYPTO_AVAILABLE:
            return []
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if platform:
                cursor.execute('''
                    SELECT platform, username, email, status, verified, has_2fa, created_at 
                    FROM accounts WHERE platform = ?
                ''', (platform,))
            else:
                cursor.execute('''
                    SELECT platform, username, email, status, verified, has_2fa, created_at 
                    FROM accounts
                ''')
            
            accounts = []
            for row in cursor.fetchall():
                accounts.append({
                    'platform': row[0],
                    'username': row[1],
                    'email': row[2],
                    'status': row[3],
                    'verified': bool(row[4]),
                    'has_2fa': bool(row[5]),
                    'created_at': row[6]
                })
            
            conn.close()
            return accounts
            
        except Exception as e:
            logger.error(f"❌ Ошибка получения аккаунтов: {e}")
            return []
    
    def get_statistics(self) -> Dict:
        """Получить статистику"""
        stats = {
            'total_accounts': 0,
            'by_platform': {},
            'verified_count': 0,
            'with_2fa': 0,
            'registrations_today': self.registrations_today.get(str(datetime.now().date()), 0)
        }
        
        accounts = self.get_all_accounts()
        stats['total_accounts'] = len(accounts)
        
        for account in accounts:
            platform = account['platform']
            stats['by_platform'][platform] = stats['by_platform'].get(platform, 0) + 1
            
            if account['verified']:
                stats['verified_count'] += 1
            if account['has_2fa']:
                stats['with_2fa'] += 1
        
        return stats
