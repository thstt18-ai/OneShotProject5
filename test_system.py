
import asyncio
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_system():
    """Полная диагностика системы"""
    
    print("="*60)
    print("🔍 ДИАГНОСТИКА AI EARNING SYSTEM v6.6")
    print("="*60)
    
    results = {}
    
    # 1. Проверка файлов
    print("\n📁 Проверка критических файлов...")
    critical_files = [
        'web/dashboard.html',
        'telegram/callback_handlers.py',
        'telegram/keyboards.py',
        'core/orchestrator.py',
        'main_v6.py'
    ]
    
    for file_path in critical_files:
        exists = Path(file_path).exists()
        status = "✅" if exists else "❌"
        print(f"{status} {file_path}")
        results[file_path] = exists
    
    # 2. Проверка импортов
    print("\n📦 Проверка импортов...")
    try:
        from core.orchestrator import EarningOrchestrator
        print("✅ EarningOrchestrator")
        results['orchestrator_import'] = True
    except Exception as e:
        print(f"❌ EarningOrchestrator: {e}")
        results['orchestrator_import'] = False
    
    try:
        from telegram.bot_controller import TelegramBotController
        print("✅ TelegramBotController")
        results['bot_import'] = True
    except Exception as e:
        print(f"❌ TelegramBotController: {e}")
        results['bot_import'] = False
    
    try:
        from telegram.callback_handlers import CallbackHandlers
        print("✅ CallbackHandlers")
        results['callback_import'] = True
    except Exception as e:
        print(f"❌ CallbackHandlers: {e}")
        results['callback_import'] = False
    
    try:
        from telegram.keyboards import MainKeyboards, CallbackRegistry
        print("✅ Keyboards & CallbackRegistry")
        results['keyboards_import'] = True
    except Exception as e:
        print(f"❌ Keyboards: {e}")
        results['keyboards_import'] = False
    
    try:
        from web.api import app, init_api
        print("✅ Flask API")
        results['flask_import'] = True
    except Exception as e:
        print(f"❌ Flask API: {e}")
        results['flask_import'] = False
    
    # 3. Проверка CallbackRegistry
    print("\n🔘 Проверка CallbackRegistry...")
    try:
        from telegram.keyboards import CallbackRegistry
        all_callbacks = CallbackRegistry.get_all_callbacks()
        print(f"✅ Зарегистрировано callback: {len(all_callbacks)}")
        
        stats = CallbackRegistry.get_statistics()
        for category, count in stats.items():
            print(f"  - {category}: {count}")
        
        results['callback_registry'] = True
    except Exception as e:
        print(f"❌ CallbackRegistry: {e}")
        results['callback_registry'] = False
    
    # 4. Проверка переменных окружения
    print("\n🔐 Проверка переменных окружения...")
    import os
    
    env_vars = {
        'TELEGRAM_BOT_TOKEN': os.getenv('TELEGRAM_BOT_TOKEN', ''),
        'GOOGLE_API_KEY': os.getenv('GOOGLE_API_KEY', ''),
        'TASKPAY_EMAIL': os.getenv('TASKPAY_EMAIL', ''),
    }
    
    for var, value in env_vars.items():
        if value:
            print(f"✅ {var}: установлен")
            results[var] = True
        else:
            print(f"⚠️ {var}: не установлен")
            results[var] = False
    
    # 5. Итоги
    print("\n" + "="*60)
    print("📊 ИТОГИ ДИАГНОСТИКИ")
    print("="*60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed
    
    print(f"Всего проверок: {total}")
    print(f"✅ Пройдено: {passed}")
    print(f"❌ Провалено: {failed}")
    print(f"Процент успеха: {passed/total*100:.1f}%")
    
    if failed == 0:
        print("\n🎉 Все проверки пройдены! Система готова к работе.")
    else:
        print(f"\n⚠️ Обнаружено {failed} проблем. Исправьте их перед запуском.")
    
    return results

if __name__ == '__main__':
    asyncio.run(test_system())
