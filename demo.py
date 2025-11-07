#!/usr/bin/env python3
"""
Демонстрационный режим Multi-Platform AI Earning Agent
Показывает работу всех компонентов в режиме симуляции
"""

import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

Path('logs').mkdir(exist_ok=True)


def demo_platform_manager():
    """Демонстрация менеджера платформ"""
    from core.platform_manager import PlatformManager
    
    print("\n" + "="*60)
    print("📱 ДЕМО: Platform Manager")
    print("="*60)
    
    pm = PlatformManager()
    
    print("\n1️⃣ Авторизация на платформах...")
    pm.login_all()
    
    print("\n2️⃣ Проверка балансов...")
    balances = pm.get_all_balances()
    for platform, balance in balances.items():
        print(f"   💰 {platform}: {balance:.2f}₽")
    
    print("\n3️⃣ Сканирование заданий...")
    tasks = pm.scan_tasks()
    print(f"   📊 Найдено заданий: {len(tasks)}")
    for task in tasks[:3]:
        print(f"   - {task['title']} ({task['price']}₽, сложность: {task['complexity']})")


def demo_task_analyzer():
    """Демонстрация анализатора заданий"""
    from core.task_analyzer import TaskAnalyzer
    from core.platform_manager import PlatformManager
    
    print("\n" + "="*60)
    print("📊 ДЕМО: Task Analyzer")
    print("="*60)
    
    pm = PlatformManager()
    ta = TaskAnalyzer()
    
    tasks = pm.scan_tasks()
    
    print(f"\n1️⃣ Анализ {len(tasks)} заданий...")
    filtered = ta.filter_tasks(tasks, max_tasks=5)
    
    print(f"\n2️⃣ Топ-5 приоритетных заданий:")
    for i, task in enumerate(filtered, 1):
        print(f"   {i}. {task['title']} - {task['price']}₽ (приоритет: {task['priority_score']:.2f})")


def demo_crypto():
    """Демонстрация крипто-модуля"""
    from crypto.wallet_manager import CryptoWalletManager
    from crypto.p2p_connector import P2PConnector
    
    print("\n" + "="*60)
    print("💎 ДЕМО: Crypto Module")
    print("="*60)
    
    wallet = CryptoWalletManager()
    p2p = P2PConnector()
    
    print("\n1️⃣ Проверка балансов кошельков...")
    balances = wallet.get_all_balances()
    for crypto, balance in balances.items():
        print(f"   💰 {crypto}: {balance:.4f}")
    
    print("\n2️⃣ Получение курсов P2P обмена...")
    rates = p2p.get_best_rate(1000)
    print(f"   💱 Лучший курс: {rates['best_rate']:.2f} RUB/USDT")
    print(f"   📊 Обменник: {rates['best_exchange']}")


def demo_telegram():
    """Демонстрация Telegram Bot"""
    from telegram.bot_controller import TelegramBotController
    
    print("\n" + "="*60)
    print("🤖 ДЕМО: Telegram Bot")
    print("="*60)
    
    bot = TelegramBotController()
    
    if bot.bot:
        print("\n✅ Telegram Bot инициализирован")
        print(f"   📝 Доступные команды:")
        print("   - /start - запуск бота")
        print("   - /balance - показать балансы")
        print("   - /withdraw - вывести средства")
        print("   - /report - дневной отчет")
        print("   - /stats - статистика")
    else:
        print("\n⚠️ Telegram Bot не настроен (нет токена)")
        print("   Настройте TELEGRAM_BOT_TOKEN в .env")


def demo_ai():
    """Демонстрация AI-генератора"""
    from ai.content_generator import ContentGenerator
    from ai.uniqueness_checker import UniquenessChecker
    
    print("\n" + "="*60)
    print("🧠 ДЕМО: AI Content Generator")
    print("="*60)
    
    generator = ContentGenerator()
    checker = UniquenessChecker()
    
    print("\n1️⃣ Генерация контента...")
    task = {
        'title': 'Написать отзыв о приложении',
        'type': 'complex',
        'description': 'Качественный отзыв о мобильном приложении'
    }
    
    content = generator.generate_content(task)
    print(f"   📝 Сгенерировано: {len(content)} символов")
    print(f"   {content[:100]}...")
    
    print("\n2️⃣ Проверка уникальности...")
    uniqueness = checker.check_uniqueness(content)
    print(f"   ✅ Уникальность: {uniqueness:.1f}%")


def demo_analytics():
    """Демонстрация аналитики"""
    from analytics.income_tracker import IncomeTracker
    
    print("\n" + "="*60)
    print("📈 ДЕМО: Analytics & ML")
    print("="*60)
    
    tracker = IncomeTracker()
    
    print("\n1️⃣ Симуляция заработка...")
    tracker.log_earning('taskpay', 25.50, 'simple')
    tracker.log_earning('yandex_toloka', 105.30, 'medium')
    tracker.log_earning('twocaptcha', 15.80, 'simple')
    
    print("\n2️⃣ Статистика платформ...")
    stats = tracker.get_platform_stats()
    for platform, data in stats.items():
        print(f"   📱 {platform}: {data['total']:.2f}₽ ({data['count']} задач)")
    
    print("\n3️⃣ ML-оптимизация...")
    recommendations = tracker.optimize_strategy()
    print(f"   💡 Рекомендация: {recommendations.get('recommendation', 'н/д')}")


def main():
    """Главная функция демо"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🤖  MULTI-PLATFORM AI EARNING AGENT - DEMO  🤖       ║
    ║                   Демонстрационный режим                  ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    try:
        demo_platform_manager()
        demo_task_analyzer()
        demo_crypto()
        demo_telegram()
        demo_ai()
        demo_analytics()
        
        print("\n" + "="*60)
        print("✅ ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
        print("="*60)
        print("\n📖 Для полной версии см. IMPLEMENTATION_STATUS.md")
        print("⚙️ Для настроек запустите: python dashboard.py")
        print("🚀 Для запуска агента: python main.py")
        print()
        
    except Exception as e:
        logger.error(f"❌ Ошибка в демо: {e}", exc_info=True)


if __name__ == '__main__':
    main()
