"""
Flask API для Telegram Mini App
"""

from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Отключить логи Flask для чистоты вывода
import logging as flask_logging
flask_logging.getLogger('werkzeug').setLevel(flask_logging.ERROR)

# Глобальная ссылка на оркестратор
orchestrator = None


def init_api(orch):
    """Инициализировать API с оркестратором"""
    global orchestrator
    orchestrator = orch
    logger.info("✅ Flask API инициализирован с оркестратором")


@app.route('/')
def index():
    """Главная страница - Mini App"""
    try:
        # Правильный путь к dashboard.html
        current_dir = Path(__file__).parent
        dashboard_path = current_dir / 'dashboard.html'

        logger.info(f"🔍 Текущая директория: {current_dir}")
        logger.info(f"🔍 Попытка загрузить dashboard из: {dashboard_path}")
        logger.info(f"🔍 Существует ли файл: {dashboard_path.exists()}")

        if dashboard_path.exists():
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                content = f.read()
            logger.info("✅ Dashboard HTML успешно загружен")
            logger.info(f"📝 Размер файла: {len(content)} байт")
            return Response(content, mimetype='text/html')
        else:
            # Попробовать альтернативные пути
            alt_paths = [
                Path('web/dashboard.html'),
                Path('./dashboard.html'),
                Path(__file__).parent.parent / 'web' / 'dashboard.html'
            ]

            logger.error(f"❌ dashboard.html не найден по пути: {dashboard_path}")
            logger.info("🔍 Проверяю альтернативные пути...")

            for alt_path in alt_paths:
                logger.info(f"  - {alt_path}: {alt_path.exists()}")
                if alt_path.exists():
                    with open(alt_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    logger.info(f"✅ Dashboard загружен из альтернативного пути: {alt_path}")
                    return Response(content, mimetype='text/html')

            # Если ничего не нашли - создать базовую страницу
            basic_html = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Earning Dashboard</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .card {
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
        }
        h1 { text-align: center; }
        .metric { font-size: 24px; font-weight: bold; margin: 10px 0; }
        a { color: #ffd700; }
    </style>
</head>
<body>
    <h1>🤖 AI Earning System</h1>
    <div class="card">
        <h2>📊 Статус</h2>
        <div class="metric">✅ Система работает</div>
        <p>Flask API запущен на порту 5000</p>
        <p>Telegram Bot активен</p>
    </div>
    <div class="card">
        <h2>📡 API Endpoints</h2>
        <ul>
            <li><a href="/api/status">/api/status</a> - Статус системы</li>
            <li><a href="/api/balance">/api/balance</a> - Баланс</li>
            <li><a href="/api/stats">/api/stats</a> - Статистика</li>
            <li><a href="/api/dashboard">/api/dashboard</a> - Данные дашборда</li>
        </ul>
    </div>
    <div class="card">
        <h2>⚠️ Примечание</h2>
        <p>Файл dashboard.html не найден. Показана базовая версия.</p>
        <p>Проверьте наличие файла: <code>web/dashboard.html</code></p>
    </div>
</body>
</html>
            """
            logger.warning("⚠️ Возвращаю базовую HTML страницу")
            return Response(basic_html, mimetype='text/html')

    except Exception as e:
        logger.error(f"❌ Ошибка загрузки dashboard.html: {e}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": str(e),
            "available_endpoints": {
                "status": "/api/status",
                "balance": "/api/balance",
                "stats": "/api/stats",
                "dashboard": "/api/dashboard"
            }
        }), 500


@app.route('/api/status')
def get_status():
    """Статус системы"""
    if not orchestrator:
        return jsonify({"error": "Orchestrator not initialized"}), 500

    try:
        response = jsonify({
            "status": "running",
            "earned_today": orchestrator.earned_today,
            "tasks_completed": getattr(orchestrator, 'tasks_completed', 0),
            "uptime": getattr(orchestrator, 'uptime', 'N/A')
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
    except Exception as e:
        logger.error(f"Ошибка в /api/status: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/balance')
def get_balance():
    """Баланс"""
    if not orchestrator:
        return jsonify({"error": "Orchestrator not initialized"}), 500

    balances = {}
    # Проверяем наличие platform_manager и итерируемся по платформам
    if hasattr(orchestrator, 'platform_manager'):
        for platform_id, platform in orchestrator.platform_manager.platforms.items():
            balance_info = platform.get_balance()
            if balance_info:
                # Сохраняем баланс в рублях, если он доступен
                balances[platform_id] = balance_info.get('rub', 0)

    return jsonify({
        "today": orchestrator.earned_today,
        "total": getattr(orchestrator, 'total_earned', 0),
        "platforms": balances # Добавлен словарь балансов по платформам
    })


@app.route('/api/stats')
def get_stats():
    """Статистика"""
    if not orchestrator:
        return jsonify({"error": "Orchestrator not initialized"}), 500

    return jsonify({
        "earned_today": orchestrator.earned_today,
        "tasks_completed": getattr(orchestrator, 'tasks_completed', 0),
        "platforms_count": len(getattr(orchestrator, 'platform_manager', {}).platforms) if hasattr(orchestrator, 'platform_manager') else 0,
        "agents": { # Добавлена информация о статусе агентов
            "arbitrage": getattr(orchestrator, 'arbitrage_enabled', True),
            "factory": getattr(orchestrator, 'factory_enabled', True),
            "reputation": getattr(orchestrator, 'reputation_enabled', True)
        }
    })


@app.route('/api/tasks')
def get_tasks():
    """Список задач"""
    if not orchestrator:
        return jsonify({"error": "Orchestrator not initialized"}), 500

    return jsonify({
        "active": getattr(orchestrator, 'tasks_completed', 0),
        "queue": [], # Очередь задач (пока пустая)
        "completed_today": getattr(orchestrator, 'tasks_completed', 0) # Количество выполненных сегодня задач
    })


@app.route('/api/strategies')
def get_strategies():
    """Стратегии заработка"""
    if not orchestrator:
        return jsonify({"error": "Orchestrator not initialized"}), 500

    return jsonify({
        "strategies": [
            {
                "id": "arbitrage",
                "name": "Арбитраж",
                "enabled": getattr(orchestrator, 'arbitrage_enabled', True), # Статус агента арбитража
                "earned_today": orchestrator.earned_today * 0.4 # Примерное распределение дохода
            },
            {
                "id": "factory",
                "name": "Продуктовая фабрика",
                "enabled": getattr(orchestrator, 'factory_enabled', True), # Статус агента фабрики
                "earned_today": orchestrator.earned_today * 0.35 # Примерное распределение дохода
            },
            {
                "id": "reputation",
                "name": "Репутационный агент",
                "enabled": getattr(orchestrator, 'reputation_enabled', True), # Статус репутационного агента
                "earned_today": orchestrator.earned_today * 0.25 # Примерное распределение дохода
            }
        ]
    })


@app.route('/dashboard')
def dashboard_page():
    """Страница дашборда"""
    return index()


@app.route('/api/dashboard')
def get_dashboard():
    """Данные для дашборда"""
    try:
        if not orchestrator:
            logger.warning("⚠️ Orchestrator не инициализирован для /api/dashboard")
            return jsonify({
                "error": "Orchestrator not initialized",
                "system": {"status": "initializing", "uptime": "N/A", "mode": "demo"},
                "earnings": {"today": 0, "total": 0, "goal": 3000},
                "tasks": {"completed": 0, "active": 0, "queue": 0},
                "platforms": {"count": 0, "active": 0},
                "agents": {"arbitrage": False, "factory": False, "reputation": False},
                "total_balance_rub": 0,
                "total_balance_usdt": 0,
                "balances": {}
            }), 200

        # Безопасное получение всех данных
        balances = {}
        total_balance = 0

        if hasattr(orchestrator, 'platform_manager') and orchestrator.platform_manager:
            try:
                balances = orchestrator.platform_manager.get_all_balances()
                total_balance = sum(balances.values())
            except Exception as e:
                logger.error(f"Ошибка получения балансов: {e}")

        response_data = {
            "system": {
                "status": "running" if orchestrator.is_running else "stopped",
                "uptime": getattr(orchestrator, 'uptime', 'N/A'),
                "mode": orchestrator.settings.get('mode', 'intelligent')
            },
            "earnings": {
                "today": float(orchestrator.earned_today),
                "total": float(getattr(orchestrator, 'total_earned', 0)),
                "goal": int(orchestrator.settings.get('daily_target_rub', 3000))
            },
            "tasks": {
                "completed": int(getattr(orchestrator, 'tasks_completed', 0)),
                "active": 0,
                "queue": 0
            },
            "platforms": {
                "count": len(orchestrator.platform_manager.platforms) if hasattr(orchestrator, 'platform_manager') and orchestrator.platform_manager else 0,
                "active": 4
            },
            "agents": {
                "arbitrage": bool(getattr(orchestrator.arbitrage_agent, 'enabled', False)) if hasattr(orchestrator, 'arbitrage_agent') else False,
                "factory": bool(getattr(orchestrator.product_factory_agent, 'enabled', False)) if hasattr(orchestrator, 'product_factory_agent') else False,
                "reputation": bool(getattr(orchestrator.reputation_agent, 'enabled', False)) if hasattr(orchestrator, 'reputation_agent') else False
            },
            "total_balance_rub": float(total_balance),
            "total_balance_usdt": float(total_balance / 85),
            "balances": balances
        }

        response = jsonify(response_data)
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        logger.info(f"✅ Dashboard data sent: {orchestrator.earned_today:.2f}₽")
        return response

    except Exception as e:
        logger.error(f"❌ Критическая ошибка в /api/dashboard: {e}", exc_info=True)
        return jsonify({
            "error": str(e),
            "system": {"status": "error", "uptime": "N/A", "mode": "demo"},
            "earnings": {"today": 0, "total": 0, "goal": 3000},
            "tasks": {"completed": 0, "active": 0, "queue": 0},
            "platforms": {"count": 0, "active": 0},
            "agents": {"arbitrage": False, "factory": False, "reputation": False},
            "total_balance_rub": 0,
            "total_balance_usdt": 0,
            "balances": {}
        }), 500


# --- Старые эндпоинты, которые были заменены или удалены ---
# @app.route('/', methods=['GET'])
# def serve_dashboard():
#     """Главная страница - HTML дашборд"""
#     try:
#         dashboard_path = Path(__file__).parent / 'dashboard.html'
#         return send_file(dashboard_path)
#     except Exception as e:
#         logger.error(f"Error serving dashboard: {e}")
#         return jsonify({'error': 'Dashboard not found'}), 404

# @app.route('/api/dashboard', methods=['GET'])
# def get_dashboard_data():
#     """Получить данные для дашборда"""
#     if not orchestrator:
#         return jsonify({'error': 'Orchestrator not initialized'}), 500

#     try:
#         status = orchestrator.get_status() if hasattr(orchestrator, 'get_status') else {}

#         # Получаем балансы со всех платформ
#         balances = {}
#         if hasattr(orchestrator, 'platform_manager') and orchestrator.platform_manager:
#             for platform in orchestrator.platform_manager.platforms.values():
#                 balance = platform.get_balance()
#                 if balance and 'rub' in balance:
#                     balances[platform.platform_name] = balance['rub']

#         total_balance_rub = sum(balances.values()) if balances else 0

#         # Получаем заработок за сегодня
#         earned_today = 0
#         if hasattr(orchestrator, 'income_tracker') and orchestrator.income_tracker:
#             today_data = orchestrator.income_tracker.get_total_earned(days=1)
#             earned_today = today_data.get('total_rub', 0) if isinstance(today_data, dict) else 0

#         return jsonify({
#             'total_balance_rub': total_balance_rub,
#             'total_balance_usdt': total_balance_rub / 85,
#             'balances': balances,
#             'earned_today': earned_today,
#             'cycle_count': status.get('cycle_count', 0),
#             'mode': status.get('mode', 'intelligent'),
#             'is_running': status.get('is_running', False)
#         })
#     except Exception as e:
#         logger.error(f"Error getting dashboard data: {e}")
#         return jsonify({'error': str(e)}), 500


# @app.route('/api/strategies', methods=['GET'])
# def get_strategies_old():
#     """Получить список стратегий (старая версия)"""
#     strategies = [
#         {
#             'id': 'conservative',
#             'name': 'Консервативная',
#             'description': 'Низкий риск, стабильный доход',
#             'expected_income': '2000-2500₽/день',
#             'risk_level': 'low',
#             'rating': 4.8,
#             'users': 1234
#         },
#         {
#             'id': 'aggressive',
#             'name': 'Агрессивная',
#             'description': 'Максимальный доход, высокая нагрузка',
#             'expected_income': '4000-6000₽/день',
#             'risk_level': 'high',
#             'rating': 4.5,
#             'users': 567
#         },
#         {
#             'id': 'night',
#             'name': 'Ночная',
#             'description': 'Работа в ночное время (22:00-06:00)',
#             'expected_income': '1500-2000₽/день',
#             'risk_level': 'medium',
#             'rating': 4.6,
#             'users': 890
#         },
#         {
#             'id': 'balanced',
#             'name': 'Сбалансированная',
#             'description': 'Оптимальный баланс риска и дохода',
#             'expected_income': '3000-4000₽/день',
#             'risk_level': 'medium',
#             'rating': 4.9,
#             'users': 2345
#         }
#     ]
#     return jsonify(strategies)


# @app.route('/api/schedule', methods=['POST'])
# def save_schedule():
#     """Сохранить график работы"""
#     try:
#         data = request.json
#         if not data:
#             return jsonify({'status': 'error', 'message': 'No data provided'}), 400

#         hours = data.get('hours', [])

#         logger.info(f"Schedule saved: {hours}")
#         return jsonify({'status': 'success', 'hours': hours})
#     except Exception as e:
#         logger.error(f"Error saving schedule: {e}")
#         return jsonify({'status': 'error', 'message': str(e)}), 500


# @app.route('/api/strategy/apply', methods=['POST'])
# def apply_strategy():
#     """Применить стратегию"""
#     try:
#         data = request.json
#         if not data:
#             return jsonify({'status': 'error', 'message': 'No data provided'}), 400

#         strategy_id = data.get('strategy_id')
#         if not strategy_id:
#             return jsonify({'status': 'error', 'message': 'Strategy ID required'}), 400

#         logger.info(f"Strategy applied: {strategy_id}")
#         return jsonify({'status': 'success', 'strategy_id': strategy_id})
#     except Exception as e:
#         logger.error(f"Error applying strategy: {e}")
#         return jsonify({'status': 'error', 'message': str(e)}), 500


# @app.route('/api/settings', methods=['POST'])
# def save_settings():
#     """Сохранить настройки"""
#     try:
#         settings = request.json
#         if not settings:
#             return jsonify({'status': 'error', 'message': 'No settings provided'}), 400

#         logger.info(f"Settings saved: {settings}")
#         return jsonify({'status': 'success', 'settings': settings})
#     except Exception as e:
#         logger.error(f"Error saving settings: {e}")
#         return jsonify({'status': 'error', 'message': str(e)}), 500

# Добавление endpoint для Mini App данных
# @app.route('/api/mini-app/init', methods=['POST'])
# def mini_app_init():
#     """Инициализация Mini App с данными пользователя"""
#     try:
#         data = request.get_json()
#         user_id = data.get('user_id')

#         # Проверка авторизации через Telegram
#         # В продакшене здесь должна быть проверка initData

#         return jsonify({
#             'success': True,
#             'user': {
#                 'id': user_id,
#                 'premium': False
#             },
#             'config': {
#                 'refresh_interval': 5000
#             }
#         })
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/api/stats', methods=['GET'])
# def get_stats_old():
#     """Получить статистику системы (старая версия)"""
#     if not orchestrator: # Изменено orchestrator_instance на orchestrator
#         return jsonify({'error': 'Orchestrator not initialized'}), 500

#     try:
#         # Здесь должна быть реальная логика получения статистики
#         # Пример:
#         status = orchestrator.get_status() if hasattr(orchestrator, 'get_status') else {}
#         stats_data = {
#             'active_users': 100,
#             'transactions_today': 50,
#             'revenue_today': 1000.50,
#             'system_load': 'normal',
#             'bot_status': status.get('is_running', False)
#         }
#         return jsonify(stats_data)
#     except Exception as e:
#         logger.error(f"Error getting stats: {e}")
#         return jsonify({'error': str(e)}), 500


def run_api(port=5000):
    """Запустить API сервер"""
    try:
        logger.info(f"🌐 Запуск Flask API на порту {port}...")
        # use_reloader=False и debug=False важны для продакшена, чтобы избежать
        # дублирования процессов и неожиданных перезагрузок.
        app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
    except Exception as e:
        logger.error(f"❌ Ошибка запуска Flask API: {e}")