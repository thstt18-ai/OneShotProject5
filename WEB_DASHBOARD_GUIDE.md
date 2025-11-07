
# Руководство по веб-дашборду AI Earning v6.5

## Доступные интерфейсы

### 1. FastAPI Dashboard (Рекомендуется) 
**URL:** `http://0.0.0.0:8080/dashboard`

**Возможности:**
- 📊 Real-time графики дохода (Chart.js)
- 🔐 JWT аутентификация
- 🔄 WebSocket обновления каждые 5 секунд
- 📱 Адаптивный дизайн
- 📈 ML прогнозы дохода
- 💼 Управление аккаунтами
- 🤖 Мониторинг агентов

**Вход:**
1. Откройте `http://0.0.0.0:8080/dashboard`
2. Введите свой Telegram ID
3. Получите JWT токен

### 2. Telegram Mini App
**Доступ:** Через кнопку в Telegram боте

**Возможности:**
- 📅 Конструктор графика работы
- 🎯 Маркетплейс стратегий
- ⚡ Быстрые действия
- 👤 Управление аккаунтами
- 📊 Компактная статистика

## API Endpoints

### Аутентификация
```bash
POST /auth/telegram
Body: {"telegram_id": 123456}
Response: {"access_token": "...", "token_type": "bearer"}
```

### Статистика (требует JWT)
```bash
GET /api/stats
Headers: Authorization: Bearer <token>
```

### График дохода
```bash
GET /api/chart/income?period=day
Params: period = day | week | month
```

### Транзакции
```bash
GET /api/transactions?limit=100&platform=taskpay
```

### Управление
```bash
POST /api/settings
Body: {"mode": "aggressive"}
```

## Запуск

Веб-дашборд запускается автоматически с `main_v6.py`:

```bash
python main_v6.py
```

**Порты:**
- 8080 - FastAPI Dashboard (основной)
- 5000 - Flask API (легаси, для Mini App)

## Безопасность

### Продакшн настройки:
1. Установите `JWT_SECRET` в переменные окружения
2. Включите HTTPS
3. Настройте CORS для конкретных доменов
4. Добавьте rate limiting

### Пример .env:
```bash
JWT_SECRET=your-super-secret-key-change-me
ALLOWED_ORIGINS=https://yourdomain.com
```

## Мониторинг

### Проверка здоровья:
```bash
curl http://0.0.0.0:8080/
```

### WebSocket подключение:
```javascript
const socket = io('http://0.0.0.0:8080', {
  auth: {token: 'your-jwt-token'}
});

socket.on('stats_update', (data) => {
  console.log('Earnings today:', data.earnings_today);
});
```

## Troubleshooting

**Ошибка 503:** Orchestrator not initialized
- Убедитесь что `init_dashboard(orchestrator)` вызван до `run_dashboard()`

**Нет обновлений в реальном времени:**
- Проверьте WebSocket подключение в консоли браузера
- Убедитесь что `broadcast_stats()` запущен

**401 Unauthorized:**
- JWT токен истек, войдите заново
- Проверьте правильность `JWT_SECRET`

## Дополнительные функции

### Экспорт отчетов
```bash
GET /api/report/pdf
GET /api/report/excel
```

### Уведомления
```bash
POST /api/notifications/settings
Body: {
  "notify_income_threshold": 500,
  "notify_bans": true,
  "notify_errors": true
}
```
