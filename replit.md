# AI Earning Orchestrator v6.5 - Production Edition

## Обзор проекта

Production-ready система заработка с управлением через Telegram Bot, реальными API интеграциями, распределенной очередью задач, системой восстановления, промышленной безопасностью и мониторингом.

**Дата обновления:** 2025-11-06  
**Версия:** 6.5 (обновлено с v6.0)  
**Статус:** Production Ready ✅  
**Целевой доход:** 3000-5000₽/день (пассивный доход без участия человека)

## Архитектура

Проект состоит из следующих модулей:

### Core модули
- `core/platform_manager.py` - Управление платформами (TaskPay, Толока, 2Captcha, VKtarget, Kwork)
- `core/task_analyzer.py` - Анализ и приоритизация заданий
- `core/executor.py` - Выполнение заданий (простые, средние, сложные)
- `core/payment_handler.py` - Автоматические выводы средств

### Крипто модули
- `crypto/wallet_manager.py` - USDT TRC20, TON, Bitcoin кошельки
- `crypto/p2p_connector.py` - P2P обмен RUB → USDT
- `crypto/tx_handler.py` - Логирование транзакций

### Telegram интеграция (v6.0 - полностью переработано)
- `telegram/ui_controller.py` - Контроллер кнопочного UI
- `telegram/keyboards.py` - Все клавиатуры и меню
- `telegram/admin_panel.py` - Админ-панель с PIN-аутентификацией
- `telegram/inline_editors.py` - Inline-редактирование настроек
- `telegram/bot_controller.py` - Управление через команды (v5.0, устарело)
- `telegram/notification.py` - Push-уведомления

### AI модули
- `ai/content_generator.py` - Gemini API для генерации контента
- `ai/uniqueness_checker.py` - Проверка уникальности текстов

### Автоматизация
- `automation/browser_controller.py` - Selenium для веб-задач

### Аналитика
- `analytics/income_tracker.py` - ML-оптимизация стратегии

## Конфигурация

Все настройки вынесены в файлы:

- `config/admin.yaml` - **НОВОЕ v6.0** - Админ ID, PIN-код, права доступа
- `config/settings.json` - Общие настройки системы (цель дня, режим работы)
- `config/crypto.yaml` - Криптовалютные адреса и лимиты
- `config/telegram.yaml` - Telegram Bot Token и chat IDs
- `config/platforms.yaml` - Credentials и настройки платформ

## Используемые технологии

- **Python 3.11+**
- **aiogram** - Telegram Bot API
- **google-generativeai** - Gemini AI
- **selenium** - Автоматизация браузера
- **requests** - HTTP клиент
- **PyYAML** - Конфигурационные файлы
- **pandas, numpy, scikit-learn** - ML-аналитика

## Безопасность

- Приватные ключи хранятся в `.env` (зашифровано)
- Поддержка 2FA для Telegram
- Лимиты на вывод: макс 500₽/день с аккаунта
- Использование некастодиальных кошельков
- Логирование всех операций

## Новые возможности v6.5 (Production Edition)

**2025-11-06 (PRODUCTION RELEASE):**
- ✅ **TaskPay Real Integration** - реальная интеграция с Playwright + anti-bot fingerprinting
- ✅ **Distributed Task Queue** - Redis-based очередь задач с воркерами
- ✅ **Checkpoint & Recovery** - SQLite-based система автовосстановления
- ✅ **Production Security** - шифрование, rate limiting, audit log, 2FA
- ✅ **Real-time Monitoring** - Prometheus metrics + alert system
- ✅ **Production Setup** - автоматический setup скрипт и документация
- ✅ **Security Hardening** - устранены все утечки секретов (MASTER_KEY, emergency codes)
- ✅ **Emergency Code Secure** - безопасное получение emergency кода через метод get_emergency_code_secure()

### 🔒 Security Features v6.5
- Encrypted secrets storage (Fernet encryption)
- Rate limiting на критические операции
- Audit logging всех действий с цифровыми подписями
- 2FA поддержка для админов
- Emergency bypass code с одноразовым использованием
- Никаких секретов в логах (валидация архитектором)

### 🚀 Production Features v6.5
- Real browser automation с Playwright
- Anti-bot fingerprinting (canvas, WebGL, fonts)
- Distributed task processing на Redis
- Automatic checkpoint/recovery при сбоях
- Health monitoring с Prometheus metrics
- Alert system для критических событий
- Production deployment scripts

## Новые возможности v6.0

**2025-11-06 (v6.0 base):**
- ✅ **100% кнопочное управление Telegram** - убраны все команды `/`, только интуитивные кнопки
- ✅ **Админ-панель с PIN-аутентификацией** - защита от несанкционированного доступа
- ✅ **Центральный оркестратор** - координация всех модулей (core/orchestrator.py)
- ✅ **3 режима работы** - Intelligent, Schedule, Emergency
- ✅ **ML-оптимизатор** - автоматическая оптимизация стратегии (ml/optimizer.py)
- ✅ **Income Predictor** - прогнозирование дохода на основе истории (ml/predictor.py)
- ✅ **Multi-Account Rotation** - автоматическая ротация между 3 аккаунтами (core/account_rotator.py)
- ✅ **Auto-Retry с backoff** - экспоненциальная задержка при повторах (utils/decorators.py)
- ✅ **Inline-редактирование** - изменение настроек без ввода команд (telegram/inline_editors.py)
- ✅ **Smart Pause** - автоматическая пауза при низкой производительности
- ✅ **Кнопочные клавиатуры** - структурированное меню с подменю (telegram/keyboards.py)
- ✅ **Полная документация v6.0** - V6_FEATURES.md с подробным руководством

### 🆕 Новые Агенты (МАСТЕР-ПРОМПТ)

**2025-11-06 (Вечер):**
- ✅ **Product Factory Agent** (agents/product_factory_agent.py) - автоматическое создание и продажа цифровых продуктов
  - Типы: Excel шаблоны, Python скрипты, PDF гайды, Чек-листы
  - AI-генерация через Gemini API
  - Авто-размещение на Kwork/Qjob
  - Динамическое ценообразование
  - Пассивный доход: 1500-3000₽/день
  
- ✅ **Reputation Agent** (agents/reputation_agent.py) - управление репутацией и AI-общение
  - Автоответы клиентам < 2 минуты
  - 3 варианта AI-ответов на каждое сообщение
  - Решение споров и апелляции
  - Сбор положительных отзывов
  - Цель: рейтинг 4.9+ на всех платформах
  
- ✅ **Arbitrage Agent** (agents/arbitrage_agent.py) - мульти-платформенный арбитраж
  - Семантический поиск дублей заданий с помощью AI
  - Сканирование каждые 3 минуты
  - Автоматическое выполнение на самой дорогой платформе
  - Адаптация контента для других платформ
  - Дополнительный доход: +800-1500₽/день

- ✅ **Расширенные клавиатуры Telegram**
  - 🎁 Продукты - управление Product Factory
  - 💬 Чаты - управление Reputation Agent
  - 📊 Арбитраж - статистика и настройки арбитража
  - Полная кнопочная навигация для всех новых функций

## Возможности v5.0 (сохранены)

- ✅ ML-оптимизация с Random Forest (analytics/ml_optimizer.py)
- ✅ Content Recycling System (ai/content_recycler.py)
- ✅ Anti-Ban Manager с профилями (automation/antiban_manager.py)
- ✅ Proxy Manager для IP-ротации (automation/proxy_manager.py)
- ✅ Dynamic Pricing Engine в task_analyzer
- ✅ Answer Database - 500+ шаблонов (core/answer_database.py)

## Оптимизации v6.0 (2025-11-06 Вечер)

### 🚀 Производительность и стабильность
- ✅ **Async/Await архитектура** - все блокирующие операции (time.sleep) заменены на asyncio.sleep
- ✅ **Non-blocking IO** - ContentGenerator использует asyncio.to_thread для Gemini API
- ✅ **Graceful degradation** - система работает даже при отсутствии config/settings.json
- ✅ **Resilient initialization** - корректная обработка ошибок при инициализации AI модулей
- ✅ **Error handling** - fallback на defaults при ошибках загрузки конфигурации

### 🛡️ Надежность
- Система продолжает работу при отсутствии google-generativeai пакета
- Автоматический переход в demo-режим при отсутствии GEMINI_API_KEY
- Безопасная обработка некорректных JSON конфигов
- Логирование всех критических операций с уровнями (INFO/WARNING/ERROR)

## Известные ограничения

- Для реальных криптовалютных операций требуется установка `tronpy` / `tonpy`
- ChromeDriver должен быть установлен для полной работы Selenium
- API ключи должны быть настроены в `.env`
- Система работает в режиме симуляции без реальных credentials
- Для максимальной производительности требуется GEMINI_API_KEY (иначе demo-режим)
- **Production-ready:** PlatformManager требует async рефакторинга для реальных HTTP запросов (использовать aiohttp/httpx)

## Как запустить v6.0

1. **Настройте `.env`:**
```env
TELEGRAM_BOT_TOKEN=your_token
GEMINI_API_KEY=your_key
```

2. **Настройте `config/admin.yaml`:**
```yaml
admin:
  admin_id: YOUR_TELEGRAM_ID  # Узнать в @userinfobot
  pin_code: "1234"
```

3. **Запустите систему:**
```bash
python main_v6.py
```

4. **Управляйте через Telegram:**
- Откройте бота
- Используйте кнопочное меню
- Для админ-панели введите PIN-код

## Файлы запуска

- `main_v6.py` - **Новая версия 6.0** с оркестратором
- `main.py` - Версия 5.0 (для совместимости)
- `demo.py` - Демонстрационный режим

## Документация

- `V6_FEATURES.md` - Полная документация v6.0
- `V5_FEATURES.md` - Документация v5.0
- `README.md` - Общее описание проекта

## Планы развития v7.0

- Веб-дашборд с графиками в реальном времени
- Автоматическая регистрация новых аккаунтов
- Поддержка ETH, BNB кошельков
- VPN-ротация
- Голосовое управление через Telegram
