
# 🏭 Account Factory Implementation

## Обзор

Account Factory - автоматический агент для регистрации новых аккаунтов на платформах с использованием:
- 2Captcha API для решения reCAPTCHA v2/v3 и hCaptcha
- Генерация реалистичных user-profiles
- Temp-mail API для подтверждения email
- Прокси-ротация и fingerprint-spoofing
- Зашифрованное хранение credentials в SQLite

## Установка зависимостей

```bash
pip install 2captcha-python cryptography
```

## Конфигурация

### 1. Добавить API ключ 2Captcha в .env:

```
TWOCAPTCHA_API_KEY=your_api_key_here
```

### 2. Настроить лимиты в agents/account_factory.py:

```python
self.max_accounts_per_day = 2  # Максимум в день
self.max_accounts_per_ip = 2   # Максимум на IP
```

## Workflow регистрации

1. **check_limits()** - проверка дневных лимитов и задержек
2. **generate_user_profile()** - генерация реалистичного профиля
3. **create_account()** - регистрация с использованием:
   - Прокси-ротация
   - Fingerprint spoofing
   - 2Captcha для капчи
4. **verify_email()** - подтверждение через temp-mail API
5. **setup_2fa()** - настройка двухфакторной аутентификации
6. **_save_account()** - зашифрованное сохранение в БД

## Telegram команды

- `/scale` - статистика аккаунтов
- `/new_account` - создать новый аккаунт
- `/create_taskpay` - регистрация на TaskPay
- `/create_toloka` - регистрация на Толока
- `/create_vktarget` - регистрация на VKtarget
- `/accounts` - список всех аккаунтов

## База данных

**Таблица accounts:**
- platform, username, email
- password_encrypted (зашифрован Fernet)
- proxy, fingerprint
- status, verified, has_2fa
- created_at

**Таблица registration_history:**
- platform, ip_address
- success, timestamp
- error_message

## Безопасность

✅ Пароли шифруются Fernet (symmetric encryption)
✅ Ключ хранится в `data/.encryption_key`
✅ Лимиты: 2 аккаунта/день, 2 на IP
✅ Задержка между регистрациями: 5-15 минут
✅ Прокси-ротация на каждую регистрацию

## Поддерживаемые платформы

1. **TaskPay** - полная интеграция
2. **Yandex.Толока** - базовая поддержка
3. **VKtarget** - базовая поддержка

## Пример использования

```python
from agents.account_factory import AccountFactory

factory = AccountFactory(captcha_api_key="your_key")

# Проверка лимитов
limits = factory.check_limits()
if limits['allowed']:
    # Создание аккаунта
    result = await factory.create_account('taskpay')
    
    if result['success']:
        # Подтверждение email
        await factory.verify_email(result['email'])
        
        # Настройка 2FA
        await factory.setup_2fa('taskpay', result['email'])
```

## Расширение

Для добавления новой платформы:

1. Создать метод `_register_<platform>(profile)`
2. Добавить логику заполнения формы
3. Интегрировать решение капчи
4. Обновить `create_account()` для роутинга

## Мониторинг

Статистика доступна через:
```python
stats = factory.get_statistics()
# {
#   'total_accounts': 12,
#   'by_platform': {'taskpay': 5, 'toloka': 4, 'vktarget': 3},
#   'verified_count': 10,
#   'with_2fa': 6,
#   'registrations_today': 2
# }
```

## Критерии готовности

✅ Успешная регистрация на 3+ платформах
✅ Credentials в зашифрованном виде в data/accounts.db
✅ UI показывает прогресс в реальном времени
✅ Соблюдение лимитов безопасности
