
# Инструкция по настройке AI Earning System v6.0

## Обязательные настройки

### 1. Telegram Bot Token

1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Создайте нового бота командой `/newbot`
3. Скопируйте полученный токен
4. В Replit откройте **Secrets** (🔐 на левой панели)
5. Добавьте секрет:
   - Key: `TELEGRAM_BOT_TOKEN`
   - Value: ваш токен от BotFather

### 2. Admin Telegram ID и PIN-код (обязательно для админ-панели)

1. Напишите боту [@userinfobot](https://t.me/userinfobot)
2. Скопируйте ваш Chat ID
3. В Replit откройте **Secrets** (🔐 на левой панели)
4. Добавьте секреты:
   - Key: `ADMIN_TELEGRAM_ID`, Value: ваш Chat ID
   - Key: `ADMIN_PIN_CODE`, Value: ваш 4-6 значный PIN
   - Key: `EMERGENCY_CONTACTS`, Value: список ID через запятую

**Подробная инструкция:** см. [SECRETS_SETUP.md](SECRETS_SETUP.md)

### 3. Gemini API Key (опционально)

Для AI-генерации контента:

1. Получите API ключ на [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Добавьте в Secrets:
   - Key: `GEMINI_API_KEY`
   - Value: ваш API ключ

## Быстрый старт

После настройки токенов:

1. Нажмите кнопку **Run** ▶️
2. Система автоматически:
   - Запустит Flask API на порту 5000
   - Инициализирует Telegram Bot
   - Начнёт работу оркестратора

3. Откройте вашего бота в Telegram и отправьте `/start`

## Проверка работоспособности

### Flask API доступен:
```
🌐 Flask API запущен на порту 5000
```

### Telegram Bot работает:
```
✅ TelegramUIController инициализирован (aiogram 3.x)
```

### Оркестратор запущен:
```
✅ Earning Orchestrator v6.0 инициализирован
```

## Возможные проблемы

### Ошибка: "No module named 'flask'"
- Решение: Пакеты установятся автоматически при первом запуске
- Или выполните: `pip install flask flask-cors`

### Ошибка: "TELEGRAM_BOT_TOKEN не настроен"
- Решение: Добавьте токен в Secrets (см. пункт 1)

### Mini App не открывается
- Убедитесь, что Flask API запущен (порт 5000)
- Проверьте URL в логах: должен быть `https://your-repl.repl.co/dashboard`

## Режимы работы

Система поддерживает 3 режима:
- **Intelligent** (по умолчанию) - умный автоматический режим
- **Schedule** - работа по расписанию
- **Emergency** - экстренный режим с минимальными рисками

Переключение через Telegram Bot кнопками.
