#!/bin/bash
# Автоматическая установка Multi-Platform AI Earning Agent v5.0

echo "🚀 Установка Hyper-Efficient Crypto Agent v5.0..."

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3.10+ не найден. Установите Python."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✅ Python версия: $PYTHON_VERSION"

# Создание директорий
echo "📁 Создание структуры директорий..."
mkdir -p logs/{tasks,arbitrage,performance}
mkdir -p models
mkdir -p data
mkdir -p config

# Создание .env если не существует
if [ ! -f .env ]; then
    echo "⚙️ Создание .env из .env.example..."
    cp .env.example .env
    echo "⚠️  ВАЖНО: Заполните .env файл своими API ключами!"
    echo ""
    echo "   Необходимые ключи:"
    echo "   - TELEGRAM_BOT_TOKEN"
    echo "   - GEMINI_API_KEY"
    echo "   - API ключи платформ (TaskPay, Толока, и т.д.)"
    echo ""
fi

# Установка зависимостей
echo "📦 Установка зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt

# Проверка установки
echo "🔍 Проверка установленных пакетов..."
python3 -c "import sklearn; import pandas; import numpy; print('✅ ML библиотеки установлены')" || echo "⚠️ Ошибка установки ML библиотек"
python3 -c "import aiogram; print('✅ Aiogram установлен')" || echo "⚠️ Ошибка установки Aiogram"
python3 -c "import yaml; print('✅ PyYAML установлен')" || echo "⚠️ Ошибка установки PyYAML"

# Инициализация ML-модели
echo "🧠 Инициализация ML-модели..."
python3 -c "from analytics.ml_optimizer import MLOptimizer; opt = MLOptimizer(); print('✅ ML-оптимизатор готов')" || echo "⚠️ Модель создастся при первом запуске"

# Создание конфигурации прокси
if [ ! -f config/proxies.txt ]; then
    echo "🌐 Создание шаблона proxies.txt..."
    cat > config/proxies.txt << EOF
# Формат: протокол://адрес:порт
# Примеры:
# http://185.162.228.100:3128
# socks5://user:pass@proxy.com:1080

# Добавьте свои прокси здесь
EOF
    echo "⚠️  Добавьте реальные прокси в config/proxies.txt"
fi

echo ""
echo "✅ Установка завершена!"
echo ""
echo "📋 Следующие шаги:"
echo ""
echo "1. Настройте API ключи в .env:"
echo "   nano .env"
echo ""
echo "2. Добавьте прокси (опционально) в:"
echo "   nano config/proxies.txt"
echo ""
echo "3. Настройте платформы через панель:"
echo "   python dashboard.py"
echo ""
echo "4. Запустите демо для тестирования:"
echo "   python demo.py"
echo ""
echo "5. Запустите агента в production:"
echo "   python main.py"
echo ""
echo "📖 Документация: см. README.md и IMPLEMENTATION_STATUS.md"
echo ""
echo "🎯 Целевой доход: 1000+ USDT/месяц"
echo "⚡ Версия: 5.0 с ML-оптимизацией"
echo ""
