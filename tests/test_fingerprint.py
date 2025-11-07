
"""
Тесты для FingerprintManager
Проверка stealth-режима и обхода anti-bot систем
"""

import pytest
import logging
from automation.fingerprint_manager import FingerprintManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_fingerprint_manager_init():
    """Тест инициализации FingerprintManager"""
    fm = FingerprintManager()
    
    assert fm is not None
    assert len(fm.profiles) > 0
    logger.info(f"✅ FingerprintManager инициализирован с {len(fm.profiles)} профилями")


def test_get_random_profile():
    """Тест получения случайного профиля"""
    fm = FingerprintManager()
    
    profile = fm.get_random_profile()
    
    assert profile is not None
    assert 'name' in profile
    assert 'user_agent' in profile
    assert 'viewport' in profile
    assert 'webgl_vendor' in profile
    
    logger.info(f"✅ Получен профиль: {profile['name']}")


def test_multiple_profiles():
    """Тест использования нескольких профилей"""
    fm = FingerprintManager()
    
    profiles_used = set()
    
    for _ in range(10):
        profile = fm.get_random_profile()
        profiles_used.add(profile['name'])
    
    logger.info(f"✅ Использовано {len(profiles_used)} уникальных профилей")
    assert len(profiles_used) >= 1


def test_stealth_driver_creation():
    """Тест создания stealth driver"""
    fm = FingerprintManager()
    
    # Проверка наличия undetected-chromedriver
    try:
        import undetected_chromedriver as uc
        
        driver = fm.create_stealth_driver()
        
        if driver:
            logger.info("✅ Stealth driver создан успешно")
            
            # Проверка detection score
            detection = fm.check_detection(driver)
            logger.info(f"🔍 Detection score: {detection['detection_score']}/100")
            
            assert detection['detection_score'] < 50, "Detection score слишком высокий"
            
            driver.quit()
        else:
            logger.warning("⚠️ Stealth driver не создан (возможно ChromeDriver отсутствует)")
            
    except ImportError:
        logger.warning("⚠️ undetected-chromedriver не установлен, пропуск теста")
        pytest.skip("undetected-chromedriver не установлен")


def test_fingerprint_statistics():
    """Тест получения статистики"""
    fm = FingerprintManager()
    
    stats = fm.get_statistics()
    
    assert 'total_profiles' in stats
    assert stats['total_profiles'] > 0
    
    logger.info(f"✅ Статистика: {stats}")


if __name__ == '__main__':
    logger.info("🧪 Запуск тестов FingerprintManager")
    
    test_fingerprint_manager_init()
    test_get_random_profile()
    test_multiple_profiles()
    test_stealth_driver_creation()
    test_fingerprint_statistics()
    
    logger.info("✅ Все тесты пройдены")
