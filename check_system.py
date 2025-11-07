#!/usr/bin/env python3
"""
Автоматическая проверка и диагностика AI Earning System v6.0
"""

import sys
import subprocess
from pathlib import Path
import os

def check_python_version():
    """Проверка версии Python"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"❌ Python {version.major}.{version.minor} - требуется 3.10+")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_dependencies():
    """Проверка зависимостей"""
    required = {
        'flask': 'Flask',
        'aiogram': 'aiogram',
        'pandas': 'pandas',
        'fastapi': 'fastapi',
        'uvicorn': 'uvicorn',
        'python-jose': 'python-jose[cryptography]', # Corrected package name
    }

    missing = []
    installed = []

    for module, package in required.items():
        try:
            __import__(module)
            installed.append(package)
        except ImportError:
            missing.append(package)

    if installed:
        print(f"✅ Установлено: {', '.join(installed)}")

    if missing:
        print(f"❌ Отсутствует: {', '.join(missing)}")
        print(f"\n📦 Установка: pip install {' '.join(missing)}")

        response = input("\nУстановить отсутствующие пакеты? (y/n): ")
        if response.lower() == 'y':
            try:
                # Use check_call for synchronous execution
                subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing)
                print("✅ Зависимости установлены")
                return True
            except subprocess.CalledProcessError as e:
                print(f"❌ Ошибка установки: {e}")
                return False
        return False

    return True

def check_directories():
    """Проверка директорий"""
    required_dirs = ['logs', 'data', 'config', 'backups']

    for dir_name in required_dirs:
        path = Path(dir_name)
        if not path.exists():
            print(f"📁 Создание директории: {dir_name}")
            try:
                path.mkdir(exist_ok=True)
            except OSError as e:
                print(f"❌ Ошибка создания директории {dir_name}: {e}")
                return False
        else:
            print(f"✅ Директория существует: {dir_name}")

    return True

def check_config_files():
    """Проверка конфигурационных файлов"""
    config_files = [
        'config/settings.json',
        'config/platforms.yaml',
        'config/telegram.yaml',
        'config/admin.yaml',
        'config/crypto.yaml',
        'config/browser_profiles.yaml'
    ]

    all_exist = True
    for config_file in config_files:
        if Path(config_file).exists():
            print(f"✅ Конфиг: {config_file}")
        else:
            print(f"⚠️ Отсутствует: {config_file}")
            all_exist = False

    return all_exist

def check_secrets():
    """Проверка переменных окружения"""
    secrets = {
        'TELEGRAM_BOT_TOKEN': 'Telegram Bot управление',
        'GEMINI_API_KEY': 'AI генерация контента',
        'JWT_SECRET': 'Dashboard аутентификация'
    }

    configured = []
    missing = []

    for key, description in secrets.items():
        if os.getenv(key):
            configured.append(f"{key} ({description})")
        else:
            missing.append(f"{key} ({description})")

    if configured:
        print(f"✅ Настроены: {', '.join([s.split()[0] for s in configured])}")

    if missing:
        print(f"⚠️ Не настроены (опционально): {', '.join([s.split()[0] for s in missing])}")
        print("   Система будет работать в ограниченном режиме")

    return True

def main():
    """Основная функция проверки"""
    print("="*60)
    print("🔍 Проверка AI Earning System v6.0")
    print("="*60)
    print()

    checks = [
        ("Python версия", check_python_version),
        ("Зависимости", check_dependencies),
        ("Директории", check_directories),
        ("Конфигурация", check_config_files),
        ("Secrets", check_secrets),
    ]

    results = []
    for name, check_func in checks:
        print(f"\n📋 Проверка: {name}")
        print("-" * 60)
        result = check_func()
        results.append((name, result))

    # Проверка критических модулей
    print("\n📋 Проверка: Критические модули")
    print("-" * 60)
    critical_modules_ok = True
    try:
        # Assuming these imports are necessary for the system to run
        from core.orchestrator import EarningOrchestrator
        print("✅ core.orchestrator")
    except ImportError as e:
        print(f"❌ core.orchestrator: {e}")
        critical_modules_ok = False
    except Exception as e:
        print(f"❌ core.orchestrator: Неизвестная ошибка при импорте - {e}")
        critical_modules_ok = False

    try:
        from core.executor import Executor
        print("✅ core.executor")
    except ImportError as e:
        print(f"❌ core.executor: {e}")
        critical_modules_ok = False
    except Exception as e:
        print(f"❌ core.executor: Неизвестная ошибка при импорте - {e}")
        critical_modules_ok = False

    try:
        from core.safety_monitor import SafetyMonitor
        print("✅ core.safety_monitor")
    except ImportError as e:
        print(f"❌ core.safety_monitor: {e}")
        critical_modules_ok = False
    except Exception as e:
        print(f"❌ core.safety_monitor: Неизвестная ошибка при импорте - {e}")
        critical_modules_ok = False

    print("\n" + "=" * 60)
    print("📊 Финальный отчет")
    print("=" * 60)

    all_ok = True
    for name, result in results:
        status = "✅" if result else "❌"
        print(f"{status} {name}")
        if not result:
            all_ok = False

    if not critical_modules_ok:
        print(f"❌ Критические модули")
        all_ok = False
    else:
        print(f"✅ Критические модули")

    print()
    if all_ok:
        print("🎉 Система готова к запуску!")
        print("\n🚀 Запустите: python main_v6.py")
    else:
        print("⚠️ Обнаружены проблемы. Проверьте вывод выше.")
        print("\n📖 Подробности: cat TROUBLESHOOTING.md")

    return 0 if all_ok else 1

if __name__ == '__main__':
    sys.exit(main())