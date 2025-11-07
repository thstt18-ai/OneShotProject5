
# Real-Time Web Dashboard Implementation

## Описание

Веб-дашборд реального времени для мониторинга AI Earning Orchestrator с использованием FastAPI, Socket.IO и JWT аутентификацией.

## Возможности

### 🔐 Безопасность
- **JWT аутентификация** с привязкой к Telegram ID
- Токены действительны 7 дней
- Все endpoints защищены Bearer-токенами

### 📊 Вкладки

1. **📈 Доход**
   - Статистика: сегодня, неделя, месяц
   - ML-прогноз дохода
   - График дохода (день/неделя/месяц)
   - ROI по платформам

2. **🤖 Агенты**
   - Статус ArbitrageAgent
   - Статус ProductFactoryAgent
   - Статус ReputationAgent

3. **💼 Аккаунты**
   - Список всех аккаунтов
   - Статистика по платформам

4. **⚙️ Настройки**
   - Управление режимом работы
   - Конфигурация системы

### 🔄 Real-Time обновления
- Socket.IO для live-данных
- Обновление каждые 5 секунд
- Индикатор подключения

### 📱 Адаптивность
- Поддержка экранов от 375px
- Оптимизация для мобильных устройств

## Установка

```bash
pip install fastapi uvicorn python-socketio python-jwt pandas
```

## Запуск

### Standalone режим
```bash
python dashboard/app.py --port 8080
```

### Интеграция с main_v6.py
Дашборд автоматически инициализируется при запуске системы.

## Endpoints

### Аутентификация
- `POST /auth/telegram` - получить JWT токен
  ```json
  {"telegram_id": 123456}
  ```

### API (требуется JWT)
- `GET /api/stats` - общая статистика
- `GET /api/transactions?limit=100&platform=taskpay` - история транзакций
- `GET /api/agents` - статус агентов
- `GET /api/queue` - статус очереди задач
- `GET /api/chart/income?period=day` - данные для графика
- `GET /api/accounts` - список аккаунтов
- `POST /api/settings` - обновить настройки

### Dashboard UI
- `GET /dashboard` - веб-интерфейс

## Socket.IO Events

### Client → Server
- `subscribe_stats` - подписаться на обновления

### Server → Client
- `connected` - успешное подключение
- `stats_update` - обновление статистики (каждые 5 сек)

## Использование

1. **Войти в систему:**
   - Открыть `http://localhost:8080/dashboard`
   - Ввести Telegram ID
   - Нажать "Войти"

2. **Навигация:**
   - Переключаться между вкладками
   - Менять период графика (день/неделя/месяц)

3. **Мониторинг:**
   - Следить за живым индикатором подключения
   - Проверять обновления статистики

## Безопасность

### Продакшн рекомендации:
1. Установить сложный `JWT_SECRET` в переменные окружения
2. Включить HTTPS
3. Добавить проверку Telegram ID через Bot API
4. Настроить rate limiting
5. Использовать CORS с конкретными доменами

## Примеры

### Получение токена
```bash
curl -X POST http://localhost:8080/auth/telegram \
  -H "Content-Type: application/json" \
  -d '{"telegram_id": 123456}'
```

### Запрос статистики
```bash
curl http://localhost:8080/api/stats \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Зависимости
- FastAPI - веб-фреймворк
- uvicorn - ASGI сервер
- python-socketio - WebSocket поддержка
- PyJWT - JWT аутентификация
- pandas - агрегация данных
- chart.js - графики (frontend)

## Troubleshooting

**Проблема:** Ошибка 503 "Orchestrator not initialized"
- **Решение:** Убедитесь что дашборд запущен через main_v6.py или вызван init_dashboard()

**Проблема:** Данные не обновляются
- **Решение:** Проверьте WebSocket подключение в консоли браузера

**Проблема:** 401 Unauthorized
- **Решение:** Токен истек, войдите заново
