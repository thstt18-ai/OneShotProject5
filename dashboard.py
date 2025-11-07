#!/usr/bin/env python3
import json
import yaml
from pathlib import Path
from typing import Dict, Any


class Dashboard:
    """Панель настроек для управления всеми параметрами системы"""
    
    def __init__(self):
        self.config_dir = Path('config')
        self.settings_file = self.config_dir / 'settings.json'
        self.crypto_file = self.config_dir / 'crypto.yaml'
        self.telegram_file = self.config_dir / 'telegram.yaml'
        self.platforms_file = self.config_dir / 'platforms.yaml'
    
    def load_settings(self) -> Dict:
        """Загрузить все настройки"""
        settings = {}
        
        with open(self.settings_file, 'r', encoding='utf-8') as f:
            settings['general'] = json.load(f)
        
        with open(self.crypto_file, 'r', encoding='utf-8') as f:
            settings['crypto'] = yaml.safe_load(f)
        
        with open(self.telegram_file, 'r', encoding='utf-8') as f:
            settings['telegram'] = yaml.safe_load(f)
        
        with open(self.platforms_file, 'r', encoding='utf-8') as f:
            settings['platforms'] = yaml.safe_load(f)
        
        return settings
    
    def save_settings(self, settings: Dict):
        """Сохранить настройки"""
        if 'general' in settings:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings['general'], f, indent=2, ensure_ascii=False)
        
        if 'crypto' in settings:
            with open(self.crypto_file, 'w', encoding='utf-8') as f:
                yaml.dump(settings['crypto'], f, allow_unicode=True)
        
        if 'telegram' in settings:
            with open(self.telegram_file, 'w', encoding='utf-8') as f:
                yaml.dump(settings['telegram'], f, allow_unicode=True)
        
        if 'platforms' in settings:
            with open(self.platforms_file, 'w', encoding='utf-8') as f:
                yaml.dump(settings['platforms'], f, allow_unicode=True)
    
    def update_crypto_address(self, network: str, address: str):
        """Обновить адрес криптокошелька"""
        with open(self.crypto_file, 'r', encoding='utf-8') as f:
            crypto_config = yaml.safe_load(f)
        
        if network in crypto_config:
            crypto_config[network]['address'] = address
        
        with open(self.crypto_file, 'w', encoding='utf-8') as f:
            yaml.dump(crypto_config, f, allow_unicode=True)
        
        print(f"✅ Адрес {network} обновлен: {address}")
    
    def update_withdrawal_threshold(self, platform: str, threshold: float):
        """Обновить порог вывода для платформы"""
        with open(self.settings_file, 'r', encoding='utf-8') as f:
            settings = json.load(f)
        
        settings['withdrawal_thresholds'][platform] = threshold
        
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Порог вывода {platform}: {threshold}₽")
    
    def update_work_schedule(self, hours: str, max_hours: int):
        """Обновить расписание работы"""
        with open(self.settings_file, 'r', encoding='utf-8') as f:
            settings = json.load(f)
        
        settings['work_schedule']['active_hours'] = hours
        settings['work_schedule']['max_hours_per_day'] = max_hours
        
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Расписание обновлено: {hours}, макс {max_hours}ч/день")
    
    def enable_platform(self, platform: str, enabled: bool):
        """Включить/выключить платформу"""
        with open(self.platforms_file, 'r', encoding='utf-8') as f:
            platforms = yaml.safe_load(f)
        
        if platform in platforms:
            platforms[platform]['enabled'] = enabled
        
        with open(self.platforms_file, 'w', encoding='utf-8') as f:
            yaml.dump(platforms, f, allow_unicode=True)
        
        status = "включена" if enabled else "выключена"
        print(f"✅ Платформа {platform} {status}")
    
    def display_menu(self):
        """Отобразить меню настроек"""
        print("\n" + "="*60)
        print("🔧 ПАНЕЛЬ НАСТРОЕК - AI EARNING AGENT")
        print("="*60)
        print("\n📊 ДОСТУПНЫЕ НАСТРОЙКИ:\n")
        print("1. 💎 Криптовалютные адреса (USDT, TON, BTC)")
        print("2. 💰 Пороги вывода средств")
        print("3. ⏰ Расписание работы")
        print("4. 📱 Платформы (включить/выключить)")
        print("5. 🤖 Telegram Bot настройки")
        print("6. 🧠 AI параметры (Gemini)")
        print("7. 🔒 Безопасность и лимиты")
        print("8. 📈 Аналитика и оптимизация")
        print("9. 📄 Просмотр текущих настроек")
        print("0. ❌ Выход")
        print("\n" + "="*60)
    
    def show_current_settings(self):
        """Показать текущие настройки"""
        settings = self.load_settings()
        
        print("\n" + "="*60)
        print("📄 ТЕКУЩИЕ НАСТРОЙКИ")
        print("="*60)
        
        print("\n💎 Криптовалюты:")
        print(f"  USDT TRC20: {settings['crypto']['usdt_trc20']['address']}")
        print(f"  TON: {settings['crypto']['ton']['address']}")
        print(f"  BTC: {settings['crypto']['bitcoin']['address']}")
        
        print("\n💰 Пороги вывода:")
        for platform, threshold in settings['general']['withdrawal_thresholds'].items():
            print(f"  {platform}: {threshold}₽")
        
        print("\n⏰ Расписание:")
        schedule = settings['general']['work_schedule']
        print(f"  Часы работы: {schedule['active_hours']}")
        print(f"  Макс часов/день: {schedule['max_hours_per_day']}")
        
        print("\n📱 Активные платформы:")
        for platform, config in settings['platforms'].items():
            if platform != 'general' and config.get('enabled'):
                print(f"  ✅ {platform}")
        
        print("\n" + "="*60)


def main():
    """Главная функция панели настроек"""
    dashboard = Dashboard()
    
    while True:
        dashboard.display_menu()
        
        try:
            choice = input("\n🎯 Выберите пункт (0-9): ").strip()
            
            if choice == '0':
                print("\n👋 До свидания!")
                break
            elif choice == '9':
                dashboard.show_current_settings()
            elif choice == '1':
                print("\n💎 Обновление криптоадресов")
                network = input("Сеть (usdt_trc20/ton/bitcoin): ").strip()
                address = input("Новый адрес: ").strip()
                dashboard.update_crypto_address(network, address)
            elif choice == '2':
                print("\n💰 Обновление порогов вывода")
                platform = input("Платформа (taskpay/yandex_toloka/etc): ").strip()
                threshold = float(input("Порог (₽): ").strip())
                dashboard.update_withdrawal_threshold(platform, threshold)
            elif choice == '3':
                print("\n⏰ Обновление расписания")
                hours = input("Часы работы (например, 10:00-23:00): ").strip()
                max_hours = int(input("Макс часов/день: ").strip())
                dashboard.update_work_schedule(hours, max_hours)
            elif choice == '4':
                print("\n📱 Управление платформами")
                platform = input("Платформа: ").strip()
                enabled = input("Включить? (yes/no): ").strip().lower() == 'yes'
                dashboard.enable_platform(platform, enabled)
            else:
                print("⚠️ Функция в разработке")
            
            input("\nНажмите Enter для продолжения...")
            
        except Exception as e:
            print(f"\n❌ Ошибка: {e}")
            input("\nНажмите Enter для продолжения...")


if __name__ == '__main__':
    main()
