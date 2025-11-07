
"""
Real-Time Web Dashboard для AI Earning Orchestrator
FastAPI + Socket.IO + JWT Authentication
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends, WebSocket
try:
    import jwt as pyjwt
except ImportError:
    # Fallback if jwt module name conflicts
    from jose import jwt as pyjwt
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
import socketio
import pandas as pd
import uvicorn

# Импорт модулей системы
import sys
sys.path.append(str(Path(__file__).parent.parent))

from analytics.income_tracker import IncomeTracker
from core.orchestrator import EarningOrchestrator
from agents.arbitrage_agent import ArbitrageAgent
from agents.product_factory_agent import ProductFactoryAgent
from agents.reputation_agent import ReputationAgent
from ml.predictor import IncomePredictor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# JWT Secret
JWT_SECRET = os.getenv('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'

# FastAPI App
app = FastAPI(title="AI Earning Dashboard", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Socket.IO
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')
socket_app = socketio.ASGIApp(sio, app)

# Security
security = HTTPBearer()

# Глобальные ссылки
orchestrator: Optional[EarningOrchestrator] = None
income_tracker: Optional[IncomeTracker] = None
income_predictor: Optional[IncomePredictor] = None


def init_dashboard(orch: EarningOrchestrator):
    """Инициализация дашборда с оркестратором"""
    global orchestrator, income_tracker, income_predictor
    orchestrator = orch
    income_tracker = orch.income_tracker
    income_predictor = orch.income_predictor
    logger.info("✅ Dashboard инициализирован с оркестратором")


def create_jwt_token(telegram_id: int) -> str:
    """Создать JWT токен"""
    payload = {
        'telegram_id': telegram_id,
        'exp': datetime.utcnow() + timedelta(days=7)
    }
    return pyjwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_jwt_token(token: str) -> Optional[int]:
    """Проверить JWT токен и вернуть Telegram ID"""
    try:
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get('telegram_id')
    except pyjwt.ExpiredSignatureError:
        return None
    except pyjwt.InvalidTokenError:
        return None


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    """Получить текущего пользователя из JWT"""
    telegram_id = verify_jwt_token(credentials.credentials)
    if not telegram_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return telegram_id


# === ENDPOINTS ===

@app.get("/")
async def root():
    """Главная страница"""
    return {"message": "AI Earning Dashboard API", "version": "1.0.0"}


@app.post("/auth/telegram")
async def auth_telegram(telegram_id: int):
    """Аутентификация по Telegram ID"""
    # В продакшене здесь должна быть проверка через Telegram Bot API
    token = create_jwt_token(telegram_id)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/api/stats")
async def get_stats(telegram_id: int = Depends(get_current_user)):
    """Получить общую статистику"""
    if not orchestrator or not income_tracker:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    # Основная статистика
    system_status = orchestrator.get_status()
    today_earnings = income_tracker.get_total_earned(days=1)
    week_earnings = income_tracker.get_total_earned(days=7)
    month_earnings = income_tracker.get_total_earned(days=30)
    platform_stats = income_tracker.get_platform_stats()
    
    # ML прогноз
    predicted_daily = income_predictor.predict_daily_income() if income_predictor else 0
    
    # Расчет ROI
    roi_by_platform = {}
    for platform, stats in platform_stats.items():
        # Упрощенный ROI: доход / количество транзакций
        roi_by_platform[platform] = {
            'total_income': stats['total'],
            'transactions': stats['count'],
            'avg_per_transaction': stats['average'],
            'roi_score': stats['average'] / 10  # Нормализация для визуализации
        }
    
    return {
        'system': {
            'is_running': system_status['is_running'],
            'mode': system_status['mode'],
            'cycle_count': system_status['cycle_count']
        },
        'earnings': {
            'today': today_earnings,
            'week': week_earnings,
            'month': month_earnings,
            'predicted_daily': predicted_daily
        },
        'platforms': platform_stats,
        'roi': roi_by_platform,
        'timestamp': datetime.now().isoformat()
    }


@app.get("/api/transactions")
async def get_transactions(
    limit: int = 100,
    platform: Optional[str] = None,
    telegram_id: int = Depends(get_current_user)
):
    """Получить историю транзакций"""
    if not income_tracker:
        raise HTTPException(status_code=503, detail="Income tracker not initialized")
    
    # Получить историю
    transactions = income_tracker.income_data[-limit:]
    
    # Фильтр по платформе
    if platform:
        transactions = [t for t in transactions if t['platform'] == platform]
    
    return {
        'transactions': transactions,
        'total': len(transactions),
        'timestamp': datetime.now().isoformat()
    }


@app.get("/api/agents")
async def get_agents_status(telegram_id: int = Depends(get_current_user)):
    """Получить статус всех агентов"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    agents_status = {
        'arbitrage': orchestrator.arbitrage_agent.get_stats() if hasattr(orchestrator, 'arbitrage_agent') else {},
        'product_factory': orchestrator.product_factory_agent.get_stats() if hasattr(orchestrator, 'product_factory_agent') else {},
        'reputation': orchestrator.reputation_agent.get_stats() if hasattr(orchestrator, 'reputation_agent') else {},
        'timestamp': datetime.now().isoformat()
    }
    
    return agents_status


@app.get("/api/queue")
async def get_queue_status(telegram_id: int = Depends(get_current_user)):
    """Получить статус очереди задач"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    queue_status = orchestrator.get_queue_status() if hasattr(orchestrator, 'get_queue_status') else {'enabled': False}
    
    return {
        'queue': queue_status,
        'timestamp': datetime.now().isoformat()
    }


@app.get("/api/chart/income")
async def get_income_chart(
    period: str = "day",  # day, week, month
    telegram_id: int = Depends(get_current_user)
):
    """Получить данные для графика дохода"""
    if not income_tracker:
        raise HTTPException(status_code=503, detail="Income tracker not initialized")
    
    # Определить период
    if period == "day":
        days = 1
        interval = "hour"
    elif period == "week":
        days = 7
        interval = "day"
    elif period == "month":
        days = 30
        interval = "day"
    else:
        raise HTTPException(status_code=400, detail="Invalid period")
    
    # Получить данные
    cutoff_date = datetime.now() - timedelta(days=days)
    recent_data = [
        e for e in income_tracker.income_data
        if datetime.fromisoformat(e['timestamp']) >= cutoff_date
    ]
    
    # Агрегация с pandas
    if recent_data:
        df = pd.DataFrame(recent_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['amount_rub'] = df['amount_rub'].astype(float)
        
        if interval == "hour":
            df['period'] = df['timestamp'].dt.floor('H')
        else:
            df['period'] = df['timestamp'].dt.floor('D')
        
        # Группировка
        grouped = df.groupby('period')['amount_rub'].sum().reset_index()
        grouped['period'] = grouped['period'].astype(str)
        
        chart_data = {
            'labels': grouped['period'].tolist(),
            'values': grouped['amount_rub'].tolist()
        }
    else:
        chart_data = {'labels': [], 'values': []}
    
    return {
        'period': period,
        'data': chart_data,
        'timestamp': datetime.now().isoformat()
    }


@app.get("/api/accounts")
async def get_accounts(telegram_id: int = Depends(get_current_user)):
    """Получить список аккаунтов"""
    if not orchestrator or not hasattr(orchestrator, 'account_factory'):
        return {'accounts': [], 'total': 0}
    
    accounts = orchestrator.account_factory.get_all_accounts()
    stats = orchestrator.account_factory.get_statistics()
    
    return {
        'accounts': accounts,
        'statistics': stats,
        'timestamp': datetime.now().isoformat()
    }


@app.post("/api/settings")
async def update_settings(settings: Dict, telegram_id: int = Depends(get_current_user)):
    """Обновить настройки системы"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    # Обновление режима
    if 'mode' in settings:
        orchestrator.set_mode(settings['mode'])
    
    # Другие настройки можно добавить здесь
    
    return {"status": "success", "settings": settings}


# === SOCKET.IO EVENTS ===

@sio.event
async def connect(sid, environ):
    """Клиент подключился"""
    logger.info(f"Client connected: {sid}")
    await sio.emit('connected', {'message': 'Connected to AI Earning Dashboard'}, to=sid)


@sio.event
async def disconnect(sid):
    """Клиент отключился"""
    logger.info(f"Client disconnected: {sid}")


@sio.event
async def subscribe_stats(sid, data):
    """Подписаться на обновления статистики"""
    logger.info(f"Client {sid} subscribed to stats")
    # Добавить в комнату
    await sio.enter_room(sid, 'stats_room')


async def broadcast_stats():
    """Рассылка статистики всем подключенным клиентам"""
    while True:
        try:
            if orchestrator and income_tracker:
                # Собрать данные
                stats_data = {
                    'earnings_today': income_tracker.get_total_earned(days=1).get('total_rub', 0),
                    'cycle_count': orchestrator.cycle_count,
                    'is_running': orchestrator.is_running,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Отправить в комнату
                await sio.emit('stats_update', stats_data, room='stats_room')
            
            await asyncio.sleep(5)  # Обновление каждые 5 секунд
            
        except Exception as e:
            logger.error(f"Error broadcasting stats: {e}")
            await asyncio.sleep(5)


# === СТАТИЧЕСКАЯ HTML СТРАНИЦА ===

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page():
    """Страница дашборда"""
    html_content = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Earning Dashboard</title>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        .header {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        .tabs {
            display: flex;
            gap: 10px;
            margin-top: 15px;
            overflow-x: auto;
        }
        .tab {
            padding: 12px 24px;
            border-radius: 10px;
            background: #f0f0f0;
            cursor: pointer;
            transition: all 0.3s;
            white-space: nowrap;
        }
        .tab.active {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .content {
            background: white;
            border-radius: 15px;
            padding: 20px;
            display: none;
        }
        .content.active { display: block; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
        }
        .stat-value {
            font-size: 32px;
            font-weight: bold;
            margin-bottom: 5px;
        }
        .stat-label {
            font-size: 14px;
            opacity: 0.9;
        }
        .chart-container {
            position: relative;
            height: 300px;
            margin: 20px 0;
        }
        .live-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            background: #00ff00;
            border-radius: 50%;
            margin-left: 10px;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        @media (max-width: 375px) {
            .container { padding: 10px; }
            .stats-grid { grid-template-columns: 1fr; }
            .stat-value { font-size: 24px; }
        }
        .login-form {
            max-width: 400px;
            margin: 100px auto;
            background: white;
            padding: 30px;
            border-radius: 15px;
        }
        .login-form input {
            width: 100%;
            padding: 12px;
            margin: 10px 0;
            border: 1px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
        }
        .login-form button {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            cursor: pointer;
        }
    </style>
</head>
<body>
    <div id="login-screen" class="login-form">
        <h2>🔐 Вход в Dashboard</h2>
        <input type="number" id="telegram-id" placeholder="Telegram ID" />
        <button onclick="login()">Войти</button>
    </div>
    
    <div id="dashboard-screen" style="display: none;">
        <div class="container">
            <div class="header">
                <h1>🤖 AI Earning Dashboard <span class="live-indicator"></span></h1>
                <div class="tabs">
                    <div class="tab active" onclick="switchTab('income')">📈 Доход</div>
                    <div class="tab" onclick="switchTab('agents')">🤖 Агенты</div>
                    <div class="tab" onclick="switchTab('accounts')">💼 Аккаунты</div>
                    <div class="tab" onclick="switchTab('settings')">⚙️ Настройки</div>
                </div>
            </div>
            
            <div id="income" class="content active">
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value" id="today-income">0₽</div>
                        <div class="stat-label">Сегодня</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="week-income">0₽</div>
                        <div class="stat-label">Неделя</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="month-income">0₽</div>
                        <div class="stat-label">Месяц</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="predicted-income">0₽</div>
                        <div class="stat-label">Прогноз ML</div>
                    </div>
                </div>
                
                <h3>График за <select id="period-select" onchange="updateChart()">
                    <option value="day">День</option>
                    <option value="week">Неделю</option>
                    <option value="month">Месяц</option>
                </select></h3>
                <div class="chart-container">
                    <canvas id="incomeChart"></canvas>
                </div>
                
                <h3>ROI по платформам</h3>
                <div class="chart-container">
                    <canvas id="roiChart"></canvas>
                </div>
            </div>
            
            <div id="agents" class="content">
                <h3>Статус агентов</h3>
                <div id="agents-list"></div>
            </div>
            
            <div id="accounts" class="content">
                <h3>Управление аккаунтами</h3>
                <div id="accounts-list"></div>
            </div>
            
            <div id="settings" class="content">
                <h3>Настройки системы</h3>
                <div id="settings-form"></div>
            </div>
        </div>
    </div>
    
    <script>
        let token = null;
        let socket = null;
        let incomeChart = null;
        let roiChart = null;
        
        async function login() {
            const telegramId = document.getElementById('telegram-id').value;
            if (!telegramId) return alert('Введите Telegram ID');
            
            try {
                const response = await fetch('/auth/telegram', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({telegram_id: parseInt(telegramId)})
                });
                const data = await response.json();
                token = data.access_token;
                
                document.getElementById('login-screen').style.display = 'none';
                document.getElementById('dashboard-screen').style.display = 'block';
                
                initDashboard();
            } catch (error) {
                alert('Ошибка входа: ' + error.message);
            }
        }
        
        function initDashboard() {
            connectSocket();
            loadStats();
            loadAgents();
            loadAccounts();
            updateChart();
            
            setInterval(loadStats, 5000);
        }
        
        function connectSocket() {
            socket = io({
                auth: {token: token}
            });
            
            socket.on('connected', (data) => {
                console.log('Socket connected:', data);
                socket.emit('subscribe_stats', {});
            });
            
            socket.on('stats_update', (data) => {
                document.getElementById('today-income').textContent = data.earnings_today.toFixed(0) + '₽';
            });
        }
        
        async function loadStats() {
            try {
                const response = await fetch('/api/stats', {
                    headers: {'Authorization': `Bearer ${token}`}
                });
                const data = await response.json();
                
                document.getElementById('today-income').textContent = data.earnings.today.total_rub.toFixed(0) + '₽';
                document.getElementById('week-income').textContent = data.earnings.week.total_rub.toFixed(0) + '₽';
                document.getElementById('month-income').textContent = data.earnings.month.total_rub.toFixed(0) + '₽';
                document.getElementById('predicted-income').textContent = data.earnings.predicted_daily.toFixed(0) + '₽';
                
                updateROIChart(data.roi);
            } catch (error) {
                console.error('Error loading stats:', error);
            }
        }
        
        async function loadAgents() {
            try {
                const response = await fetch('/api/agents', {
                    headers: {'Authorization': `Bearer ${token}`}
                });
                const data = await response.json();
                
                const list = document.getElementById('agents-list');
                list.innerHTML = JSON.stringify(data, null, 2);
            } catch (error) {
                console.error('Error loading agents:', error);
            }
        }
        
        async function loadAccounts() {
            try {
                const response = await fetch('/api/accounts', {
                    headers: {'Authorization': `Bearer ${token}`}
                });
                const data = await response.json();
                
                const list = document.getElementById('accounts-list');
                list.innerHTML = `<p>Всего аккаунтов: ${data.statistics.total_accounts}</p>`;
            } catch (error) {
                console.error('Error loading accounts:', error);
            }
        }
        
        async function updateChart() {
            const period = document.getElementById('period-select').value;
            
            try {
                const response = await fetch(`/api/chart/income?period=${period}`, {
                    headers: {'Authorization': `Bearer ${token}`}
                });
                const chartData = await response.json();
                
                if (incomeChart) incomeChart.destroy();
                
                const ctx = document.getElementById('incomeChart').getContext('2d');
                incomeChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: chartData.data.labels,
                        datasets: [{
                            label: 'Доход, ₽',
                            data: chartData.data.values,
                            borderColor: '#667eea',
                            backgroundColor: 'rgba(102, 126, 234, 0.1)',
                            fill: true
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false
                    }
                });
            } catch (error) {
                console.error('Error updating chart:', error);
            }
        }
        
        function updateROIChart(roiData) {
            if (roiChart) roiChart.destroy();
            
            const platforms = Object.keys(roiData);
            const values = platforms.map(p => roiData[p].avg_per_transaction);
            
            const ctx = document.getElementById('roiChart').getContext('2d');
            roiChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: platforms,
                    datasets: [{
                        label: 'Средний доход на транзакцию',
                        data: values,
                        backgroundColor: '#667eea'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }
        
        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.content').forEach(c => c.classList.remove('active'));
            
            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');
        }
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


async def startup_event():
    """Событие при запуске"""
    logger.info("🚀 Dashboard starting up...")
    # Запуск broadcast задачи
    asyncio.create_task(broadcast_stats())


app.add_event_handler("startup", startup_event)


def run_dashboard(port: int = 8080):
    """Запуск дашборда"""
    logger.info(f"🌐 Запуск Dashboard на порту {port}...")
    uvicorn.run(socket_app, host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AI Earning Dashboard")
    parser.add_argument('--port', type=int, default=8080, help='Port to run on')
    args = parser.parse_args()
    
    run_dashboard(port=args.port)
