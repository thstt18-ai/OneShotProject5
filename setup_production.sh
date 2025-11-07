#!/bin/bash
# Production Setup Script for AI Earning System v6.5
# Автоматическая настройка production окружения

set -e  # Exit on error

echo "🚀 AI Earning System v6.5 - Production Setup"
echo "============================================="

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функция для вывода с цветом
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Проверка Python
echo ""
echo "📦 Проверка зависимостей..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 не найден!"
    exit 1
fi
print_status "Python 3 найден: $(python3 --version)"

# Проверка pip
if ! command -v pip &> /dev/null; then
    print_error "pip не найден!"
    exit 1
fi
print_status "pip найден"

# Установка зависимостей
echo ""
echo "📥 Установка зависимостей..."
pip install -r requirements.txt --quiet
print_status "Зависимости установлены"

# Установка Playwright browsers
echo ""
echo "🌐 Установка Playwright browsers..."
python3 -m playwright install chromium
print_status "Playwright browsers установлены"

# Создание необходимых директорий
echo ""
echo "📁 Создание директорий..."
mkdir -p logs
mkdir -p data
mkdir -p state
mkdir -p config
mkdir -p tests/fixtures
print_status "Директории созданы"

# Проверка .env файла
echo ""
echo "🔐 Проверка конфигурации..."
if [ ! -f .env ]; then
    print_warning ".env файл не найден. Создание из шаблона..."
    cat > .env << 'EOF'
# AI Earning System v6.5 - Production Configuration

# === КРИТИЧЕСКИЕ НАСТРОЙКИ ===
# Сгенерируйте новый MASTER_KEY: python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
MASTER_KEY=your_master_key_here

# Секретный ключ для audit log (любая строка)
AUDIT_SECRET_KEY=your_audit_secret_here

# === API КЛЮЧИ ===
# Telegram Bot Token (получить у @BotFather)
TELEGRAM_BOT_TOKEN=

# Gemini API Key (получить на https://makersuite.google.com/app/apikey)
GEMINI_API_KEY=

# === REDIS (опционально) ===
# Для production используйте внешний Redis
REDIS_URL=redis://localhost:6379

# === РЕЖИМ РАБОТЫ ===
# Установите "false" для production
DEMO_MODE=true

# === НАСТРОЙКИ БЕЗОПАСНОСТИ ===
# PIN-код для админ-панели (4-6 цифр)
ADMIN_PIN=1234

# === ПЛАТФОРМЫ ===
# Credentials для TaskPay (и других платформ)
TASKPAY_EMAIL=
TASKPAY_PASSWORD=

# === MONITORING ===
# Webhook для критических алертов (опционально)
ALERT_WEBHOOK_URL=
EOF
    print_warning "Создан .env файл. ОБЯЗАТЕЛЬНО настройте его перед запуском!"
    print_warning "Особенно важно: MASTER_KEY, TELEGRAM_BOT_TOKEN, GEMINI_API_KEY"
else
    print_status ".env файл найден"
fi

# Генерация MASTER_KEY если не установлен
if ! grep -q "MASTER_KEY=your_master_key_here" .env 2>/dev/null; then
    print_status "MASTER_KEY уже установлен"
else
    print_warning "MASTER_KEY не установлен!"
    read -p "Сгенерировать новый MASTER_KEY? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        NEW_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
        sed -i "s/MASTER_KEY=your_master_key_here/MASTER_KEY=$NEW_KEY/" .env
        print_status "MASTER_KEY сгенерирован и сохранен в .env"
    fi
fi

# Проверка критических переменных
echo ""
echo "🔍 Проверка критических настроек..."
MISSING_VARS=()

# Проверка TELEGRAM_BOT_TOKEN (не пустой и не заглушка)
if ! grep -E "^TELEGRAM_BOT_TOKEN=.+$" .env | grep -v "TELEGRAM_BOT_TOKEN=$" | grep -q .; then
    MISSING_VARS+=("TELEGRAM_BOT_TOKEN")
fi

# Проверка GEMINI_API_KEY (не пустой и не заглушка)
if ! grep -E "^GEMINI_API_KEY=.+$" .env | grep -v "GEMINI_API_KEY=$" | grep -q .; then
    MISSING_VARS+=("GEMINI_API_KEY")
fi

if [ ${#MISSING_VARS[@]} -gt 0 ]; then
    print_warning "Не установлены обязательные переменные:"
    for var in "${MISSING_VARS[@]}"; do
        echo "  - $var"
    done
    print_warning "Система будет работать в DEMO режиме с ограниченным функционалом"
else
    print_status "Все критические настройки установлены"
fi

# Инициализация базы данных
echo ""
echo "💾 Инициализация базы данных..."
python3 -c "
from core.state_manager import StateManager
import os
os.makedirs('data', exist_ok=True)
sm = StateManager(demo_mode=False)
print('✅ База данных инициализирована')
"
print_status "База данных готова"

# Запуск тестов
echo ""
read -p "Запустить тесты? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🧪 Запуск тестов..."
    python3 -m pytest tests/test_taskpay_real.py -v --tb=short
    print_status "Тесты пройдены"
fi

# Финальная информация
echo ""
echo "============================================="
print_status "Production setup завершен!"
echo ""
echo "📋 Следующие шаги:"
echo "1. Настройте .env файл (особенно TELEGRAM_BOT_TOKEN и GEMINI_API_KEY)"
echo "2. Для production установите DEMO_MODE=false в .env"
echo "3. Запустите систему: python3 main_v6.py"
echo "4. Мониторинг метрик: http://localhost:5000/metrics (Prometheus)"
echo ""
echo "📚 Документация:"
echo "- V6_FEATURES.md - Описание функций v6.0"
echo "- PRODUCTION_GUIDE.md - Руководство по production"
echo "- logs/orchestrator_v6.log - Логи системы"
echo "- logs/audit.log - Audit trail"
echo ""
print_warning "ВАЖНО: Перед production запуском протестируйте систему в demo режиме!"
echo "============================================="
