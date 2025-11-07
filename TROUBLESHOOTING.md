
# 🔧 Руководство по устранению проблем

## Текущие проблемы и решения

### 1. ❌ ModuleNotFoundError: No module named 'jwt'

**Проблема:** PyJWT установлен, но импорт не работает.

**Решение:**
```bash
pip install python-jose[cryptography]
```

Код обновлен для использования `python-jose` как альтернативы.

---

### 2. ⚠️ Redis не установлен

**Проблема:** TaskQueue работает в in-memory режиме.

**Решение (опционально):**
```bash
pip install redis
```

Или использовать встроенную in-memory очередь (текущий режим).

---

### 3. ⚠️ Telegram Bot Token не настроен

**Проблема:** Telegram бот не работает.

**Решение:**
1. Получить токен от [@BotFather](https://t.me/BotFather)
2. Добавить в Secrets: `TELEGRAM_BOT_TOKEN=ваш_токен`
3. Перезапустить приложение

---

### 4. ⚠️ GEMINI_API_KEY не настроен

**Проблема:** AI генерация работает в демо-режиме.

**Решение:**
1. Получить API ключ: https://makersuite.google.com/app/apikey
2. Добавить в Secrets: `GEMINI_API_KEY=ваш_ключ`
3. Перезапустить приложение

---

## Проверка зависимостей

Выполните команду для проверки всех зависимостей:

```bash
python -c "
import sys
missing = []

# Критические зависимости
try: import flask
except: missing.append('flask')

try: import aiogram
except: missing.append('aiogram')

try: from jose import jwt
except: 
    try: import jwt
    except: missing.append('python-jose или PyJWT')

try: import pandas
except: missing.append('pandas')

try: import fastapi
except: missing.append('fastapi')

if missing:
    print('❌ Отсутствуют:', ', '.join(missing))
    print('📦 Установите: pip install', ' '.join(missing))
else:
    print('✅ Все зависимости установлены')
"
```

---

## Быстрая установка всех зависимостей

```bash
pip install python-jose[cryptography] flask flask-cors aiogram pandas fastapi uvicorn python-socketio redis
```

---

## Минимальная конфигурация для запуска

### .env (минимум)
```env
# Опционально - система работает без них
TELEGRAM_BOT_TOKEN=not_set
GEMINI_API_KEY=not_set
```

### Secrets (рекомендуется)
Добавьте в Replit Secrets:
- `TELEGRAM_BOT_TOKEN` - для Telegram управления
- `GEMINI_API_KEY` - для AI генерации контента
- `JWT_SECRET` - для Dashboard аутентификации (будет сгенерирован автоматически)

---

## Тестирование компонентов

### 1. Проверка Dashboard
```bash
python dashboard/app.py --port 8080
```
Откройте: http://0.0.0.0:8080/dashboard

### 2. Проверка основной системы
```bash
python main_v6.py
```

### 3. Проверка Telegram бота
После настройки `TELEGRAM_BOT_TOKEN` отправьте `/start` боту.

---

## Известные ограничения

1. **Без Redis** - очередь задач работает в памяти (данные теряются при перезапуске)
2. **Без Telegram токена** - нет UI управления через Telegram
3. **Без Gemini API** - AI генерация в демо-режиме (шаблонный контент)
4. **Proxy** - используются демо-прокси (могут не работать в продакшене)

---

## Логи и отладка

### Просмотр логов
```bash
tail -f logs/orchestrator_v6.log
```

### Включить DEBUG режим
В `main_v6.py` измените:
```python
logging.basicConfig(level=logging.DEBUG, ...)
```

---

## Поддержка

При возникновении проблем проверьте:
1. Логи в `logs/orchestrator_v6.log`
2. Консольный вывод
3. Secrets в Replit настроены корректно
4. Все зависимости установлены
