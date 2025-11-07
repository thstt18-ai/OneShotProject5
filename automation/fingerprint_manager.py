
"""
Fingerprint Manager для обхода anti-bot систем
Использует undetected-chromedriver и генерирует реалистичные fingerprint
"""

import logging
import random
import json
from typing import Dict, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    import undetected_chromedriver as uc
    UNDETECTED_AVAILABLE = True
except ImportError:
    UNDETECTED_AVAILABLE = False
    logger.warning("⚠️ undetected-chromedriver не установлен")

try:
    from fake_useragent import UserAgent
    FAKE_UA_AVAILABLE = True
except ImportError:
    FAKE_UA_AVAILABLE = False
    logger.warning("⚠️ fake-useragent не установлен")


class FingerprintManager:
    """Менеджер браузерных fingerprint для stealth-режима"""
    
    def __init__(self, profiles_file: str = 'config/browser_profiles.yaml'):
        self.profiles_file = profiles_file
        self.profiles = []
        self.current_profile = None
        self.ua_generator = UserAgent() if FAKE_UA_AVAILABLE else None
        
        self._load_profiles()
        
        self.stealth_log_file = 'logs/stealth.log'
        self._init_stealth_logging()
        
        logger.info("✅ FingerprintManager инициализирован")
    
    def _init_stealth_logging(self):
        """Инициализация логирования stealth-режима"""
        try:
            stealth_logger = logging.getLogger('stealth')
            stealth_handler = logging.FileHandler(self.stealth_log_file)
            stealth_handler.setFormatter(
                logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            )
            stealth_logger.addHandler(stealth_handler)
            stealth_logger.setLevel(logging.INFO)
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации stealth логирования: {e}")
    
    def _load_profiles(self):
        """Загрузить профили браузеров"""
        try:
            import yaml
            with open(self.profiles_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                self.profiles = data.get('profiles', [])
            
            if self.profiles:
                logger.info(f"✅ Загружено {len(self.profiles)} браузерных профилей")
            else:
                logger.warning("⚠️ Профили не найдены, используются fallback")
                self._create_fallback_profiles()
                
        except FileNotFoundError:
            logger.warning(f"Файл {self.profiles_file} не найден, используются fallback профили")
            self._create_fallback_profiles()
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки профилей: {e}")
            self._create_fallback_profiles()
    
    def _create_fallback_profiles(self):
        """Создать fallback профили"""
        self.profiles = [
            {
                'name': 'Desktop Chrome Win10',
                'platform': 'Win32',
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'viewport': {'width': 1920, 'height': 1080},
                'screen': {'width': 1920, 'height': 1080, 'color_depth': 24, 'pixel_ratio': 1},
                'webgl_vendor': 'Google Inc. (NVIDIA)',
                'webgl_renderer': 'ANGLE (NVIDIA GeForce GTX 1660 Ti Direct3D11 vs_5_0 ps_5_0)',
                'languages': ['en-US', 'en'],
                'timezone': 'America/New_York',
                'fonts': ['Arial', 'Verdana', 'Times New Roman', 'Courier New'],
                'audio_context': True,
                'canvas_noise': 0.01
            },
            {
                'name': 'Desktop Safari Mac',
                'platform': 'MacIntel',
                'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
                'viewport': {'width': 1440, 'height': 900},
                'screen': {'width': 1440, 'height': 900, 'color_depth': 24, 'pixel_ratio': 2},
                'webgl_vendor': 'Apple Inc.',
                'webgl_renderer': 'Apple M1',
                'languages': ['en-US', 'en'],
                'timezone': 'America/Los_Angeles',
                'fonts': ['Helvetica Neue', 'Helvetica', 'Arial', 'San Francisco'],
                'audio_context': True,
                'canvas_noise': 0.02
            },
            {
                'name': 'Mobile Chrome Android',
                'platform': 'Linux armv8l',
                'user_agent': 'Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
                'viewport': {'width': 412, 'height': 915},
                'screen': {'width': 412, 'height': 915, 'color_depth': 24, 'pixel_ratio': 2.625},
                'webgl_vendor': 'Qualcomm',
                'webgl_renderer': 'Adreno (TM) 650',
                'languages': ['en-US', 'en'],
                'timezone': 'Europe/London',
                'fonts': ['Roboto', 'Noto Sans', 'Droid Sans'],
                'audio_context': True,
                'canvas_noise': 0.015
            }
        ]
        logger.info(f"📝 Созданы {len(self.profiles)} fallback профилей")
    
    def get_random_profile(self) -> Dict:
        """Получить случайный профиль"""
        if not self.profiles:
            self._create_fallback_profiles()
        
        self.current_profile = random.choice(self.profiles)
        logger.info(f"🎭 Выбран профиль: {self.current_profile['name']}")
        
        return self.current_profile
    
    def create_stealth_driver(self, profile: Optional[Dict] = None, proxy: Optional[str] = None) -> any:
        """Создать stealth браузер с fingerprint"""
        if not UNDETECTED_AVAILABLE:
            logger.error("❌ undetected-chromedriver недоступен")
            return None
        
        try:
            if not profile:
                profile = self.get_random_profile()
            
            options = uc.ChromeOptions()
            
            # Базовые настройки
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            
            # User-Agent
            options.add_argument(f'user-agent={profile["user_agent"]}')
            
            # Viewport
            viewport = profile['viewport']
            options.add_argument(f'--window-size={viewport["width"]},{viewport["height"]}')
            
            # Proxy
            if proxy:
                options.add_argument(f'--proxy-server={proxy}')
                logger.info(f"🔐 Используется прокси: {proxy}")
            
            # Создание драйвера
            driver = uc.Chrome(options=options, version_main=120)
            
            # Применение fingerprint через JavaScript
            self._inject_fingerprint(driver, profile)
            
            logger.info(f"✅ Stealth браузер создан: {profile['name']}")
            self._log_stealth(f"Создан stealth браузер: {profile['name']}, proxy={proxy}")
            
            return driver
            
        except Exception as e:
            logger.error(f"❌ Ошибка создания stealth браузера: {e}")
            self._log_stealth(f"ОШИБКА создания браузера: {e}", level='ERROR')
            return None
    
    def _inject_fingerprint(self, driver, profile: Dict):
        """Инъекция fingerprint через JavaScript"""
        try:
            # WebGL fingerprint
            webgl_script = f"""
            Object.defineProperty(HTMLCanvasElement.prototype, 'getContext', {{
                value: function(type) {{
                    if (type === 'webgl' || type === 'webgl2') {{
                        const gl = HTMLCanvasElement.prototype.getContext.call(this, type);
                        const getParameter = gl.getParameter;
                        gl.getParameter = function(parameter) {{
                            if (parameter === 37445) return '{profile["webgl_vendor"]}';
                            if (parameter === 37446) return '{profile["webgl_renderer"]}';
                            return getParameter.call(this, parameter);
                        }};
                        return gl;
                    }}
                    return HTMLCanvasElement.prototype.getContext.call(this, type);
                }}
            }});
            """
            driver.execute_script(webgl_script)
            
            # Canvas fingerprint с шумом
            canvas_noise = profile.get('canvas_noise', 0.01)
            canvas_script = f"""
            const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function() {{
                const context = this.getContext('2d');
                const imageData = context.getImageData(0, 0, this.width, this.height);
                for (let i = 0; i < imageData.data.length; i += 4) {{
                    imageData.data[i] = imageData.data[i] + Math.random() * {canvas_noise};
                }}
                context.putImageData(imageData, 0, 0);
                return originalToDataURL.apply(this, arguments);
            }};
            """
            driver.execute_script(canvas_script)
            
            # Navigator properties
            navigator_script = f"""
            Object.defineProperty(navigator, 'platform', {{
                get: function() {{ return '{profile["platform"]}'; }}
            }});
            Object.defineProperty(navigator, 'languages', {{
                get: function() {{ return {json.dumps(profile["languages"])}; }}
            }});
            Object.defineProperty(navigator, 'hardwareConcurrency', {{
                get: function() {{ return {random.choice([4, 8, 16])}; }}
            }});
            Object.defineProperty(navigator, 'deviceMemory', {{
                get: function() {{ return {random.choice([4, 8, 16])}; }}
            }});
            """
            driver.execute_script(navigator_script)
            
            # Screen properties
            screen = profile['screen']
            screen_script = f"""
            Object.defineProperty(screen, 'width', {{
                get: function() {{ return {screen['width']}; }}
            }});
            Object.defineProperty(screen, 'height', {{
                get: function() {{ return {screen['height']}; }}
            }});
            Object.defineProperty(screen, 'colorDepth', {{
                get: function() {{ return {screen['color_depth']}; }}
            }});
            Object.defineProperty(window, 'devicePixelRatio', {{
                get: function() {{ return {screen['pixel_ratio']}; }}
            }});
            """
            driver.execute_script(screen_script)
            
            # AudioContext fingerprint
            if profile.get('audio_context'):
                audio_script = """
                const audioContext = window.AudioContext || window.webkitAudioContext;
                if (audioContext) {
                    const OriginalAudioContext = audioContext;
                    window.AudioContext = function() {
                        const context = new OriginalAudioContext();
                        const createOscillator = context.createOscillator;
                        context.createOscillator = function() {
                            const oscillator = createOscillator.call(this);
                            oscillator.frequency.value += Math.random() * 0.0001;
                            return oscillator;
                        };
                        return context;
                    };
                }
                """
                driver.execute_script(audio_script)
            
            # Fonts
            fonts_script = f"""
            Object.defineProperty(document, 'fonts', {{
                get: function() {{
                    return {{
                        check: function(font) {{
                            const availableFonts = {json.dumps(profile.get('fonts', []))};
                            return availableFonts.some(f => font.includes(f));
                        }}
                    }};
                }}
            }});
            """
            driver.execute_script(fonts_script)
            
            # Timezone
            timezone_script = f"""
            Date.prototype.getTimezoneOffset = function() {{
                return new Intl.DateTimeFormat('en-US', {{
                    timeZone: '{profile.get("timezone", "UTC")}'
                }}).resolvedOptions().timeZone === 'UTC' ? 0 : -180;
            }};
            """
            driver.execute_script(timezone_script)
            
            logger.info("✅ Fingerprint инъекция завершена")
            self._log_stealth("Fingerprint успешно применен")
            
        except Exception as e:
            logger.error(f"❌ Ошибка инъекции fingerprint: {e}")
            self._log_stealth(f"ОШИБКА инъекции fingerprint: {e}", level='ERROR')
    
    def _log_stealth(self, message: str, level: str = 'INFO'):
        """Логирование в stealth.log"""
        try:
            stealth_logger = logging.getLogger('stealth')
            if level == 'ERROR':
                stealth_logger.error(message)
            elif level == 'WARNING':
                stealth_logger.warning(message)
            else:
                stealth_logger.info(message)
        except Exception as e:
            logger.error(f"❌ Ошибка записи в stealth.log: {e}")
    
    def check_detection(self, driver) -> Dict:
        """Проверка обнаружения бота"""
        try:
            detection_checks = {
                'webdriver': False,
                'chrome': False,
                'permissions': False,
                'plugins': False,
                'languages': False
            }
            
            # Проверка webdriver флага
            webdriver_check = driver.execute_script("return navigator.webdriver")
            detection_checks['webdriver'] = webdriver_check is True
            
            # Проверка chrome объекта
            chrome_check = driver.execute_script("return window.chrome !== undefined")
            detection_checks['chrome'] = chrome_check
            
            # Проверка permissions
            permissions_check = driver.execute_script("return navigator.permissions !== undefined")
            detection_checks['permissions'] = permissions_check
            
            # Подсчет detection score
            detected_flags = sum(1 for v in detection_checks.values() if v)
            total_flags = len(detection_checks)
            detection_score = (detected_flags / total_flags) * 100
            
            result = {
                'detection_score': detection_score,
                'flags': detection_checks,
                'detected': detection_score > 20
            }
            
            logger.info(f"🔍 Detection score: {detection_score:.1f}/100")
            self._log_stealth(f"Detection check: score={detection_score:.1f}, flags={detection_checks}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Ошибка проверки обнаружения: {e}")
            return {'detection_score': 100, 'flags': {}, 'detected': True}
    
    def get_statistics(self) -> Dict:
        """Получить статистику fingerprint"""
        return {
            'total_profiles': len(self.profiles),
            'current_profile': self.current_profile.get('name') if self.current_profile else None,
            'undetected_available': UNDETECTED_AVAILABLE,
            'fake_ua_available': FAKE_UA_AVAILABLE
        }
