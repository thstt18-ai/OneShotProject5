"""
Production-level Security Manager
Шифрование, rate limiting, audit log, 2FA
"""
import hashlib
import hmac
import json
import logging
import os
import time
from collections import defaultdict
from cryptography.fernet import Fernet, InvalidToken
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import base64

logger = logging.getLogger(__name__)


@dataclass
class AuditLogEntry:
    """Запись audit log"""
    timestamp: float
    user_id: str
    action: str
    resource: str
    status: str  # 'success' or 'failed'
    ip_address: Optional[str] = None
    details: Optional[Dict] = None
    signature: Optional[str] = None


class EncryptionManager:
    """Менеджер шифрования для секретов"""
    
    def __init__(self, master_key: Optional[str] = None):
        """
        Args:
            master_key: Мастер-ключ для шифрования (из env MASTER_KEY)
        """
        # Получить или создать master key
        if master_key:
            self.master_key = master_key
        else:
            self.master_key = os.getenv('MASTER_KEY')
            if not self.master_key:
                # КРИТИЧНО: Никогда не логируем MASTER_KEY!
                logger.error("❌ MASTER_KEY not set in environment!")
                logger.error("⚠️ SECURITY: System cannot start without MASTER_KEY")
                logger.info("💡 Generate key: python3 -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"")
                logger.info("💡 Then add to .env: MASTER_KEY=<your_generated_key>")
                raise ValueError("MASTER_KEY environment variable is required for production")
        
        # Создать cipher
        try:
            # Преобразовать ключ в 32-byte формат для Fernet
            key_bytes = self.master_key.encode() if isinstance(self.master_key, str) else self.master_key
            key_hash = hashlib.sha256(key_bytes).digest()
            self.fernet = Fernet(base64.urlsafe_b64encode(key_hash))
            logger.info("✅ Encryption manager initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize encryption: {e}")
            raise
    
    def encrypt(self, plaintext: str) -> str:
        """
        Зашифровать текст
        
        Args:
            plaintext: Исходный текст
        
        Returns:
            Зашифрованный текст (base64)
        """
        try:
            encrypted = self.fernet.encrypt(plaintext.encode())
            return encrypted.decode()
        except Exception as e:
            logger.error(f"❌ Encryption failed: {e}")
            raise
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Расшифровать текст
        
        Args:
            ciphertext: Зашифрованный текст
        
        Returns:
            Исходный текст
        """
        try:
            decrypted = self.fernet.decrypt(ciphertext.encode())
            return decrypted.decode()
        except InvalidToken:
            logger.error("❌ Invalid encryption key or corrupted data")
            raise
        except Exception as e:
            logger.error(f"❌ Decryption failed: {e}")
            raise
    
    def encrypt_dict(self, data: Dict) -> str:
        """Зашифровать словарь"""
        json_str = json.dumps(data)
        return self.encrypt(json_str)
    
    def decrypt_dict(self, ciphertext: str) -> Dict:
        """Расшифровать в словарь"""
        json_str = self.decrypt(ciphertext)
        return json.loads(json_str)


class RateLimiter:
    """Rate limiting для защиты от брутфорса"""
    
    def __init__(
        self,
        max_attempts: int = 10,
        window_seconds: int = 3600,  # 1 час
        use_redis: bool = False
    ):
        """
        Args:
            max_attempts: Макс. попыток в окне
            window_seconds: Размер окна (секунды)
            use_redis: Использовать Redis (для распределенного лимита)
        """
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.use_redis = use_redis
        
        # In-memory storage
        self._attempts: Dict[str, List[float]] = defaultdict(list)
        
        # TODO: Redis support
        if use_redis:
            logger.warning("⚠️ Redis rate limiting not implemented, using in-memory")
        
        logger.info(f"✅ Rate limiter initialized ({max_attempts} attempts per {window_seconds}s)")
    
    def check_limit(self, identifier: str) -> Tuple[bool, int]:
        """
        Проверить лимит
        
        Args:
            identifier: Идентификатор (user_id, IP, etc.)
        
        Returns:
            (allowed, remaining_attempts)
        """
        now = time.time()
        cutoff = now - self.window_seconds
        
        # Очистить старые попытки
        self._attempts[identifier] = [
            ts for ts in self._attempts[identifier]
            if ts > cutoff
        ]
        
        current_attempts = len(self._attempts[identifier])
        remaining = max(0, self.max_attempts - current_attempts)
        
        allowed = current_attempts < self.max_attempts
        
        if not allowed:
            logger.warning(f"⚠️ Rate limit exceeded for: {identifier}")
        
        return allowed, remaining
    
    def record_attempt(self, identifier: str) -> None:
        """Записать попытку"""
        self._attempts[identifier].append(time.time())
    
    def reset(self, identifier: str) -> None:
        """Сбросить счетчик для идентификатора"""
        if identifier in self._attempts:
            del self._attempts[identifier]
            logger.info(f"✅ Rate limit reset for: {identifier}")


class AuditLogger:
    """Audit log с HMAC подписью"""
    
    def __init__(
        self,
        log_file: str = "logs/audit.log",
        secret_key: Optional[str] = None
    ):
        """
        Args:
            log_file: Путь к файлу лога
            secret_key: Секретный ключ для HMAC
        """
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Secret key для HMAC
        self.secret_key = secret_key or os.getenv('AUDIT_SECRET_KEY') or 'default_secret'
        if self.secret_key == 'default_secret':
            logger.warning("⚠️ Using default audit secret key! Set AUDIT_SECRET_KEY in .env")
        
        logger.info(f"✅ Audit logger initialized: {log_file}")
    
    def _sign_entry(self, entry: AuditLogEntry) -> str:
        """Создать HMAC подпись для записи"""
        message = f"{entry.timestamp}|{entry.user_id}|{entry.action}|{entry.resource}|{entry.status}"
        signature = hmac.new(
            self.secret_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def log(
        self,
        user_id: str,
        action: str,
        resource: str,
        status: str = 'success',
        ip_address: Optional[str] = None,
        details: Optional[Dict] = None
    ) -> None:
        """
        Записать событие в audit log
        
        Args:
            user_id: ID пользователя
            action: Действие ('login', 'withdraw', 'config_change', etc.)
            resource: Ресурс ('telegram_bot', 'wallet', 'admin_panel', etc.)
            status: Статус ('success' или 'failed')
            ip_address: IP адрес
            details: Дополнительные детали
        """
        entry = AuditLogEntry(
            timestamp=time.time(),
            user_id=user_id,
            action=action,
            resource=resource,
            status=status,
            ip_address=ip_address,
            details=details or {}
        )
        
        # Создать подпись
        entry.signature = self._sign_entry(entry)
        
        # Записать в файл
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                log_line = json.dumps({
                    'timestamp': entry.timestamp,
                    'datetime': datetime.fromtimestamp(entry.timestamp).isoformat(),
                    'user_id': entry.user_id,
                    'action': entry.action,
                    'resource': entry.resource,
                    'status': entry.status,
                    'ip_address': entry.ip_address,
                    'details': entry.details,
                    'signature': entry.signature
                }, ensure_ascii=False)
                f.write(log_line + '\n')
            
            logger.debug(f"Audit: {user_id} {action} {resource} -> {status}")
        
        except Exception as e:
            logger.error(f"❌ Failed to write audit log: {e}")
    
    def verify_entry(self, entry_json: str) -> bool:
        """Проверить подпись записи"""
        try:
            data = json.loads(entry_json)
            entry = AuditLogEntry(**data)
            expected_signature = self._sign_entry(entry)
            return hmac.compare_digest(entry.signature, expected_signature)
        except Exception as e:
            logger.error(f"❌ Entry verification failed: {e}")
            return False
    
    def get_recent_logs(self, limit: int = 100) -> List[Dict]:
        """Получить последние записи"""
        try:
            if not self.log_file.exists():
                return []
            
            with open(self.log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                recent = lines[-limit:] if len(lines) > limit else lines
                return [json.loads(line) for line in recent]
        
        except Exception as e:
            logger.error(f"❌ Failed to read audit log: {e}")
            return []


class TwoFactorAuth:
    """2FA для Telegram (TOTP-подобная система упрощенная)"""
    
    def __init__(self):
        """Инициализация 2FA"""
        self.enabled_users: Dict[str, str] = {}  # user_id -> secret
        self.pending_codes: Dict[str, Tuple[str, float]] = {}  # user_id -> (code, expiry)
        self.code_lifetime = 300  # 5 минут
        
        logger.info("✅ 2FA manager initialized")
    
    def enable_2fa(self, user_id: str) -> str:
        """
        Включить 2FA для пользователя
        
        Returns:
            Secret для настройки (показать QR код)
        """
        secret = base64.b32encode(os.urandom(10)).decode('utf-8')
        self.enabled_users[user_id] = secret
        logger.info(f"✅ 2FA enabled for user: {user_id}")
        return secret
    
    def disable_2fa(self, user_id: str) -> None:
        """Отключить 2FA"""
        if user_id in self.enabled_users:
            del self.enabled_users[user_id]
            logger.info(f"✅ 2FA disabled for user: {user_id}")
    
    def generate_code(self, user_id: str) -> Optional[str]:
        """Сгенерировать временный код"""
        if user_id not in self.enabled_users:
            return None
        
        # Простая генерация 6-значного кода
        code = str(hash(f"{user_id}{time.time()}"))[-6:]
        expiry = time.time() + self.code_lifetime
        
        self.pending_codes[user_id] = (code, expiry)
        logger.info(f"✅ 2FA code generated for: {user_id}")
        
        return code
    
    def verify_code(self, user_id: str, code: str) -> bool:
        """Проверить код"""
        if user_id not in self.pending_codes:
            return False
        
        expected_code, expiry = self.pending_codes[user_id]
        
        # Проверка срока действия
        if time.time() > expiry:
            del self.pending_codes[user_id]
            logger.warning(f"⚠️ 2FA code expired for: {user_id}")
            return False
        
        # Проверка кода
        if code == expected_code:
            del self.pending_codes[user_id]
            logger.info(f"✅ 2FA verified for: {user_id}")
            return True
        else:
            logger.warning(f"⚠️ Invalid 2FA code for: {user_id}")
            return False
    
    def is_enabled(self, user_id: str) -> bool:
        """Проверка включен ли 2FA"""
        return user_id in self.enabled_users


class SecurityManager:
    """
    Центральный менеджер безопасности
    Объединяет все компоненты безопасности
    """
    
    def __init__(
        self,
        master_key: Optional[str] = None,
        rate_limit_attempts: int = 10,
        rate_limit_window: int = 3600,
        demo_mode: bool = True
    ):
        """
        Args:
            master_key: Мастер-ключ шифрования
            rate_limit_attempts: Макс попыток
            rate_limit_window: Окно rate limiting (сек)
            demo_mode: Демо режим
        """
        self.demo_mode = demo_mode
        
        # Инициализация компонентов
        self.encryption = EncryptionManager(master_key)
        self.rate_limiter = RateLimiter(rate_limit_attempts, rate_limit_window)
        self.audit_logger = AuditLogger()
        self.two_factor = TwoFactorAuth()
        
        # Emergency код для критических ситуаций (НИКОГДА не логируется!)
        self.emergency_code = self._generate_emergency_code()
        self._emergency_code_retrieved = False  # Флаг для одноразового использования
        
        logger.info(f"✅ Security Manager initialized (demo_mode={demo_mode})")
        # КРИТИЧНО: Emergency code НЕ логируется для безопасности
    
    def _generate_emergency_code(self) -> str:
        """Генерация одноразового emergency кода"""
        return hashlib.sha256(os.urandom(32)).hexdigest()[:12].upper()
    
    def get_emergency_code_secure(self, admin_user_id: str) -> Optional[str]:
        """
        Безопасное получение emergency кода (только для админа, однократно)
        
        Args:
            admin_user_id: ID администратора
        
        Returns:
            Emergency код или None если уже был получен
        """
        if self._emergency_code_retrieved:
            logger.warning(f"⚠️ Emergency code already retrieved, regenerating new one")
            self.emergency_code = self._generate_emergency_code()
            self._emergency_code_retrieved = False
        
        self._emergency_code_retrieved = True
        
        self.audit_logger.log(
            user_id=admin_user_id,
            action='emergency_code_request',
            resource='security_manager',
            status='success',
            details={'code_length': len(self.emergency_code)}
        )
        
        logger.info(f"🔐 Emergency code requested by admin: {admin_user_id}")
        return self.emergency_code
    
    def verify_pin(
        self,
        user_id: str,
        pin: str,
        ip_address: Optional[str] = None
    ) -> bool:
        """
        Проверить PIN-код с rate limiting и audit log
        
        Args:
            user_id: ID пользователя
            pin: PIN-код
            ip_address: IP адрес
        
        Returns:
            True если PIN верный
        """
        # Проверка rate limit
        allowed, remaining = self.rate_limiter.check_limit(f"pin_{user_id}")
        
        if not allowed:
            self.audit_logger.log(
                user_id=user_id,
                action='pin_verify',
                resource='admin_panel',
                status='failed',
                ip_address=ip_address,
                details={'reason': 'rate_limit_exceeded'}
            )
            return False
        
        # Запись попытки
        self.rate_limiter.record_attempt(f"pin_{user_id}")
        
        # Проверка PIN (зашифрованный в конфиге)
        # TODO: Загрузить зашифрованный PIN из config/admin.yaml
        expected_pin = "1234"  # Заглушка для демо
        
        if pin == expected_pin or pin == self.emergency_code:
            self.audit_logger.log(
                user_id=user_id,
                action='pin_verify',
                resource='admin_panel',
                status='success',
                ip_address=ip_address
            )
            
            # Сброс rate limit при успехе
            self.rate_limiter.reset(f"pin_{user_id}")
            
            # Emergency код одноразовый
            if pin == self.emergency_code:
                logger.warning(f"⚠️ Emergency code used by {user_id}")
                self.emergency_code = self._generate_emergency_code()
            
            return True
        else:
            self.audit_logger.log(
                user_id=user_id,
                action='pin_verify',
                resource='admin_panel',
                status='failed',
                ip_address=ip_address,
                details={'remaining_attempts': remaining - 1}
            )
            return False
    
    def encrypt_private_key(self, private_key: str) -> str:
        """Зашифровать приватный ключ кошелька"""
        return self.encryption.encrypt(private_key)
    
    def decrypt_private_key(self, encrypted_key: str) -> str:
        """Расшифровать приватный ключ"""
        return self.encryption.decrypt(encrypted_key)
    
    def get_security_stats(self) -> Dict:
        """Получить статистику безопасности"""
        return {
            'rate_limit_active': len(self.rate_limiter._attempts),
            '2fa_enabled_users': len(self.two_factor.enabled_users),
            'recent_audit_logs': len(self.audit_logger.get_recent_logs(100)),
            'demo_mode': self.demo_mode
        }
