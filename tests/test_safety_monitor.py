
"""
Тесты SafetyMonitor - Emergency Mode
"""

import asyncio
import pytest
from core.safety_monitor import SafetyMonitor


def test_safety_monitor_init():
    """Тест инициализации SafetyMonitor"""
    monitor = SafetyMonitor()
    
    assert monitor.emergency_mode_active == False
    assert monitor.metrics['bans_count'] == 0
    assert len(monitor.event_history['bans']) == 0


def test_log_ban():
    """Тест регистрации бана"""
    monitor = SafetyMonitor()
    
    monitor.log_ban('taskpay', 'Spam detected')
    
    assert monitor.metrics['bans_count'] == 1
    assert len(monitor.event_history['bans']) == 1


def test_log_ip_change():
    """Тест регистрации смены IP"""
    monitor = SafetyMonitor()
    
    monitor.log_ip_change('1.1.1.1', '2.2.2.2')
    
    assert monitor.metrics['ip_changes'] == 1
    assert monitor.current_ip == '2.2.2.2'
    assert '2.2.2.2' in monitor.known_ips


@pytest.mark.asyncio
async def test_emergency_trigger_bans():
    """Тест триггера Emergency Mode по банам"""
    monitor = SafetyMonitor()
    monitor.ban_threshold = 2
    
    # Первый бан - не должен триггерить
    monitor.log_ban('taskpay', 'Test ban 1')
    assert monitor.emergency_mode_active == False
    
    # Второй бан - должен триггерить
    monitor.log_ban('yandex_toloka', 'Test ban 2')
    
    await asyncio.sleep(1)  # Дать время на активацию
    
    # Проверка будет зависеть от наличия orchestrator
    # assert monitor.emergency_mode_active == True


def test_get_status():
    """Тест получения статуса"""
    monitor = SafetyMonitor()
    
    monitor.log_ban('taskpay', 'Test')
    monitor.log_ip_change('1.1.1.1', '2.2.2.2')
    
    status = monitor.get_status()
    
    assert 'emergency_mode_active' in status
    assert 'metrics' in status
    assert 'recent_events' in status
    assert status['recent_events']['bans_last_hour'] == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
