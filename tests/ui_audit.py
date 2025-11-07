"""
UI Audit Script - Автоматическая проверка всех кнопок Telegram Bot

Этот скрипт:
1. Извлекает все callback_data из telegram/keyboards.py
2. Проверяет наличие обработчиков в telegram/callback_handlers.py
3. Выводит список НЕРАБ

ОТАЮЩИХ кнопок с причинами
4. Генерирует отчет в UI_AUDIT_REPORT.md
"""

import re
import logging
from pathlib import Path
from typing import List, Dict, Set
from collections import defaultdict

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


class UIAuditor:
    """Аудит Telegram UI кнопок"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.keyboards_file = self.project_root / 'telegram' / 'keyboards.py'
        self.handlers_file = self.project_root / 'telegram' / 'callback_handlers.py'
        
        self.all_callbacks: Set[str] = set()
        self.implemented_handlers: Set[str] = set()
        self.stub_handlers: Set[str] = set()
        self.categories: Dict[str, List[str]] = defaultdict(list)
    
    def extract_callbacks_from_keyboards(self) -> Set[str]:
        """Извлечь все callback_data из keyboards.py"""
        logger.info("🔍 Извлечение callback_data из keyboards.py...")
        
        if not self.keyboards_file.exists():
            logger.error(f"❌ Файл не найден: {self.keyboards_file}")
            return set()
        
        content = self.keyboards_file.read_text(encoding='utf-8')
        
        # Паттерн для поиска callback_data
        # callback_data="value" или callback_data=variable
        pattern = r'callback_data=["\']([^"\']+)["\']'
        matches = re.findall(pattern, content)
        
        callbacks = set(matches)
        logger.info(f"✅ Найдено {len(callbacks)} уникальных callback_data")
        
        # Категоризация
        for callback in callbacks:
            if callback.startswith('menu_'):
                self.categories['Навигация'].append(callback)
            elif callback.startswith('balance_'):
                self.categories['Баланс'].append(callback)
            elif callback.startswith('stats_'):
                self.categories['Статистика'].append(callback)
            elif callback.startswith('agent_'):
                self.categories['Агенты'].append(callback)
            elif callback.startswith('settings_'):
                self.categories['Настройки'].append(callback)
            elif callback.startswith('system_'):
                self.categories['Система'].append(callback)
            elif callback.startswith('emergency_'):
                self.categories['Emergency'].append(callback)
            elif callback == 'back_main':
                self.categories['Навигация'].append(callback)
            else:
                self.categories['Другое'].append(callback)
        
        self.all_callbacks = callbacks
        return callbacks
    
    def check_handler_implementation(self) -> Dict[str, str]:
        """Проверить реализацию обработчиков"""
        logger.info("🔍 Проверка реализации обработчиков...")
        
        if not self.handlers_file.exists():
            logger.error(f"❌ Файл не найден: {self.handlers_file}")
            return {}
        
        content = self.handlers_file.read_text(encoding='utf-8')
        
        handler_status = {}
        
        for callback in self.all_callbacks:
            # Проверить прямое упоминание в коде
            if f'data == "{callback}"' in content or f"data == '{callback}'" in content:
                # Проверить, есть ли заглушка "🚧 Функция в разработке"
                # Найти метод, который обрабатывает этот callback
                method_pattern = rf'elif data == "{callback}":\s+await self\._(\w+)\(callback'
                method_match = re.search(method_pattern, content)
                
                if method_match:
                    method_name = method_match.group(1)
                    # Найти определение метода
                    method_def_pattern = rf'async def {method_name}\(.*?\):.*?(?=\n    async def|\Z)'
                    method_def = re.search(method_def_pattern, content, re.DOTALL)
                    
                    if method_def:
                        method_body = method_def.group(0)
                        if '🚧 Функция в разработке' in method_body or '🚧' in method_body:
                            handler_status[callback] = 'STUB'
                            self.stub_handlers.add(callback)
                        else:
                            handler_status[callback] = 'IMPLEMENTED'
                            self.implemented_handlers.add(callback)
                    else:
                        handler_status[callback] = 'UNKNOWN'
                else:
                    # Возможно, обрабатывается напрямую
                    handler_status[callback] = 'IMPLEMENTED'
                    self.implemented_handlers.add(callback)
            
            # Проверить, обрабатывается ли через startswith
            elif any(callback.startswith(prefix) for prefix in ['balance_', 'stats_', 'agent_', 'settings_', 'system_', 'emergency_']):
                prefix = callback.split('_')[0] + '_'
                if f'data.startswith("{prefix}")' in content or f"data.startswith('{prefix}')" in content:
                    # Найти метод обработчика
                    handler_method = f'_handle_{prefix.rstrip("_")}_action'
                    if handler_method in content:
                        # Проверить, есть ли заглушка
                        method_pattern = rf'async def {handler_method}\(.*?\):.*?(?=\n    async def|\Z)'
                        method_def = re.search(method_pattern, content, re.DOTALL)
                        
                        if method_def:
                            method_body = method_def.group(0)
                            if '🚧 Функция в разработке' in method_body or '🚧' in method_body:
                                handler_status[callback] = 'STUB'
                                self.stub_handlers.add(callback)
                            else:
                                handler_status[callback] = 'IMPLEMENTED'
                                self.implemented_handlers.add(callback)
                        else:
                            handler_status[callback] = 'NOT_FOUND'
                    else:
                        handler_status[callback] = 'NOT_FOUND'
                else:
                    handler_status[callback] = 'NOT_FOUND'
            else:
                handler_status[callback] = 'NOT_FOUND'
        
        logger.info(f"✅ Проверено {len(handler_status)} обработчиков")
        return handler_status
    
    def generate_report(self, handler_status: Dict[str, str]):
        """Сгенерировать отчет"""
        logger.info("📝 Генерация отчета...")
        
        report = []
        report.append("# 🔍 UI AUDIT REPORT - Telegram Bot Buttons")
        report.append(f"\n**Дата:** {Path(__file__).stat().st_mtime}")
        report.append("\n---\n")
        
        # Общая статистика
        total = len(self.all_callbacks)
        implemented = len(self.implemented_handlers)
        stub = len(self.stub_handlers)
        not_found = total - implemented - stub
        
        report.append("## 📊 ОБЩАЯ СТАТИСТИКА\n")
        report.append(f"**Всего кнопок:** {total}")
        report.append(f"**Работающих:** {implemented} ({implemented/total*100:.1f}%)")
        report.append(f"**Заглушек (🚧):** {stub} ({stub/total*100:.1f}%)")
        report.append(f"**Не найдено:** {not_found} ({not_found/total*100:.1f}%)")
        
        # Прогресс бар
        progress = '█' * int(implemented/total*20) + '░' * (20 - int(implemented/total*20))
        report.append(f"\n**Прогресс:** [{progress}] {implemented}/{total}")
        
        report.append("\n---\n")
        
        # Детальный отчет по категориям
        report.append("## 📋 ДЕТАЛЬНЫЙ ОТЧЕТ ПО КАТЕГОРИЯМ\n")
        
        for category, callbacks in self.categories.items():
            report.append(f"### {category} ({len(callbacks)} кнопок)\n")
            
            working = [cb for cb in callbacks if handler_status.get(cb) == 'IMPLEMENTED']
            stubs = [cb for cb in callbacks if handler_status.get(cb) == 'STUB']
            missing = [cb for cb in callbacks if handler_status.get(cb) in ['NOT_FOUND', 'UNKNOWN']]
            
            report.append(f"- ✅ **Работающих:** {len(working)}/{len(callbacks)}")
            report.append(f"- 🚧 **Заглушек:** {len(stubs)}/{len(callbacks)}")
            report.append(f"- ❌ **Отсутствующих:** {len(missing)}/{len(callbacks)}\n")
            
            if working:
                report.append("**Работающие:**")
                for cb in sorted(working):
                    report.append(f"  - ✅ `{cb}`")
                report.append("")
            
            if stubs:
                report.append("**Заглушки (требуют реализации):**")
                for cb in sorted(stubs):
                    report.append(f"  - 🚧 `{cb}` → Функция в разработке")
                report.append("")
            
            if missing:
                report.append("**Отсутствующие обработчики:**")
                for cb in sorted(missing):
                    report.append(f"  - ❌ `{cb}` → Обработчик не найден")
                report.append("")
            
            report.append("---\n")
        
        # Критические проблемы
        report.append("## 🚨 КРИТИЧЕСКИЕ ПРОБЛЕМЫ\n")
        
        critical_stubs = [
            cb for cb in self.stub_handlers 
            if cb.startswith(('balance_', 'emergency_', 'agent_'))
        ]
        
        if critical_stubs:
            report.append(f"**Критические заглушки ({len(critical_stubs)}):**")
            for cb in sorted(critical_stubs):
                report.append(f"- 🚨 `{cb}` - критическая функциональность не работает")
            report.append("")
        
        # Рекомендации
        report.append("## 💡 РЕКОМЕНДАЦИИ\n")
        report.append("1. **Приоритет 1:** Реализовать критические обработчики (Emergency, Balance)")
        report.append("2. **Приоритет 2:** Реализовать обработчики агентов")
        report.append("3. **Приоритет 3:** Реализовать обработчики статистики и настроек")
        report.append("4. **Тестирование:** После реализации запустить интеграционные тесты")
        
        # Сохранить отчет
        report_file = self.project_root / 'UI_AUDIT_REPORT.md'
        report_file.write_text('\n'.join(report), encoding='utf-8')
        logger.info(f"✅ Отчет сохранен: {report_file}")
        
        # Вывод в консоль
        print("\n" + "="*60)
        print("🔍 UI AUDIT - КРАТКАЯ СВОДКА")
        print("="*60)
        print(f"Всего кнопок:       {total}")
        print(f"✅ Работающих:      {implemented} ({implemented/total*100:.1f}%)")
        print(f"🚧 Заглушек:        {stub} ({stub/total*100:.1f}%)")
        print(f"❌ Отсутствующих:   {not_found} ({not_found/total*100:.1f}%)")
        print(f"\nПрогресс: [{progress}] {implemented}/{total}")
        print("="*60)
        print(f"📄 Полный отчет: {report_file}")
        print("="*60 + "\n")
    
    def run_audit(self):
        """Запустить полный аудит"""
        logger.info("🚀 Запуск UI аудита...")
        
        # Шаг 1: Извлечь callback_data
        self.extract_callbacks_from_keyboards()
        
        if not self.all_callbacks:
            logger.error("❌ Не найдено ни одной callback_data кнопки!")
            return
        
        # Шаг 2: Проверить обработчики
        handler_status = self.check_handler_implementation()
        
        # Шаг 3: Сгенерировать отчет
        self.generate_report(handler_status)
        
        logger.info("✅ UI аудит завершен!")


if __name__ == '__main__':
    auditor = UIAuditor()
    auditor.run_audit()
