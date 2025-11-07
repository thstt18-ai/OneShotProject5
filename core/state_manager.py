"""
Система checkpoint & recovery для самовосстановления
Обеспечивает сохранение состояния и восстановление после падения
"""
import asyncio
import json
import logging
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable

logger = logging.getLogger(__name__)


@dataclass
class Checkpoint:
    """Контрольная точка состояния системы"""
    id: str
    timestamp: float
    agent_states: Dict[str, Any]  # Состояния всех агентов
    task_progress: Dict[str, Any]  # Прогресс выполнения задач
    account_states: Dict[str, Any]  # Состояния аккаунтов
    earnings: Dict[str, float]  # Заработок по платформам
    metadata: Dict[str, Any]  # Дополнительные метаданные
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Checkpoint':
        return cls(**data)


class StateManager:
    """
    Менеджер состояния системы
    Автоматически сохраняет checkpoints и восстанавливает состояние
    """
    
    def __init__(
        self,
        db_path: str = "data/state.db",
        checkpoint_interval: int = 300,  # 5 минут
        demo_mode: bool = True
    ):
        """
        Args:
            db_path: Путь к БД SQLite
            checkpoint_interval: Интервал автосохранения (секунды)
            demo_mode: Демо режим (без реальной БД)
        """
        self.db_path = Path(db_path)
        self.checkpoint_interval = checkpoint_interval
        self.demo_mode = demo_mode
        
        # Создание директории
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Инициализация БД
        if not demo_mode:
            self._init_database()
        
        # In-memory storage для demo
        self._demo_checkpoints: List[Checkpoint] = []
        self._demo_current_state: Optional[Checkpoint] = None
        
        # Текущее состояние
        self.current_state = {
            'agents': {},
            'tasks': {},
            'accounts': {},
            'earnings': {},
            'metadata': {}
        }
        
        # Счетчик автосохранений
        self._last_checkpoint_time = time.time()
        self._checkpoint_task: Optional[asyncio.Task] = None
        
        logger.info(f"StateManager initialized (demo_mode={demo_mode})")
    
    def _init_database(self) -> None:
        """Инициализация структуры БД"""
        try:
            with self._get_db() as conn:
                cursor = conn.cursor()
                
                # Таблица checkpoints
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS checkpoints (
                        id TEXT PRIMARY KEY,
                        timestamp REAL NOT NULL,
                        data TEXT NOT NULL,
                        metadata TEXT
                    )
                ''')
                
                # Таблица tasks (детализированный прогресс)
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS tasks (
                        task_id TEXT PRIMARY KEY,
                        type TEXT NOT NULL,
                        platform TEXT NOT NULL,
                        status TEXT NOT NULL,
                        progress REAL DEFAULT 0,
                        data TEXT,
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL
                    )
                ''')
                
                # Таблица accounts (состояния аккаунтов)
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS accounts (
                        account_id TEXT PRIMARY KEY,
                        platform TEXT NOT NULL,
                        status TEXT NOT NULL,
                        last_used REAL,
                        trust_score REAL DEFAULT 1.0,
                        data TEXT
                    )
                ''')
                
                # Таблица earnings (история заработка)
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS earnings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp REAL NOT NULL,
                        platform TEXT NOT NULL,
                        amount REAL NOT NULL,
                        task_id TEXT,
                        metadata TEXT
                    )
                ''')
                
                # Индексы
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_checkpoints_timestamp ON checkpoints(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_earnings_timestamp ON earnings(timestamp)')
                
                conn.commit()
                logger.info("✅ Database initialized")
        
        except sqlite3.Error as e:
            logger.error(f"❌ Database initialization failed: {e}")
            raise
    
    @contextmanager
    def _get_db(self):
        """Context manager для подключения к БД"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def save_checkpoint(
        self,
        checkpoint_id: Optional[str] = None,
        force: bool = False
    ) -> str:
        """
        Сохранить контрольную точку
        
        Args:
            checkpoint_id: ID checkpoint (генерируется автоматически)
            force: Принудительное сохранение (игнорировать интервал)
        
        Returns:
            ID сохраненного checkpoint
        """
        # Проверка интервала
        if not force and (time.time() - self._last_checkpoint_time) < self.checkpoint_interval:
            return None
        
        checkpoint_id = checkpoint_id or f"cp_{int(time.time())}"
        
        checkpoint = Checkpoint(
            id=checkpoint_id,
            timestamp=time.time(),
            agent_states=self.current_state.get('agents', {}),
            task_progress=self.current_state.get('tasks', {}),
            account_states=self.current_state.get('accounts', {}),
            earnings=self.current_state.get('earnings', {}),
            metadata=self.current_state.get('metadata', {})
        )
        
        if self.demo_mode:
            self._demo_checkpoints.append(checkpoint)
            self._demo_current_state = checkpoint
            logger.info(f"[DEMO] Checkpoint saved: {checkpoint_id}")
        else:
            try:
                with self._get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO checkpoints (id, timestamp, data, metadata)
                        VALUES (?, ?, ?, ?)
                    ''', (
                        checkpoint_id,
                        checkpoint.timestamp,
                        json.dumps(checkpoint.to_dict()),
                        json.dumps(checkpoint.metadata)
                    ))
                    conn.commit()
                    logger.info(f"✅ Checkpoint saved: {checkpoint_id}")
            
            except sqlite3.Error as e:
                logger.error(f"❌ Failed to save checkpoint: {e}")
                raise
        
        self._last_checkpoint_time = time.time()
        return checkpoint_id
    
    def restore_state(self, checkpoint_id: Optional[str] = None) -> bool:
        """
        Восстановить состояние из checkpoint
        
        Args:
            checkpoint_id: ID checkpoint (последний если None)
        
        Returns:
            True если успешно
        """
        if self.demo_mode:
            if not self._demo_checkpoints:
                logger.warning("[DEMO] No checkpoints to restore")
                return False
            
            if checkpoint_id:
                checkpoint = next(
                    (cp for cp in self._demo_checkpoints if cp.id == checkpoint_id),
                    None
                )
            else:
                checkpoint = self._demo_checkpoints[-1]
            
            if checkpoint:
                self.current_state = {
                    'agents': checkpoint.agent_states,
                    'tasks': checkpoint.task_progress,
                    'accounts': checkpoint.account_states,
                    'earnings': checkpoint.earnings,
                    'metadata': checkpoint.metadata
                }
                logger.info(f"[DEMO] State restored from: {checkpoint.id}")
                return True
            
            return False
        
        try:
            with self._get_db() as conn:
                cursor = conn.cursor()
                
                if checkpoint_id:
                    query = 'SELECT * FROM checkpoints WHERE id = ?'
                    cursor.execute(query, (checkpoint_id,))
                else:
                    query = 'SELECT * FROM checkpoints ORDER BY timestamp DESC LIMIT 1'
                    cursor.execute(query)
                
                row = cursor.fetchone()
                
                if not row:
                    logger.warning("⚠️ No checkpoint found")
                    return False
                
                checkpoint_data = json.loads(row['data'])
                checkpoint = Checkpoint.from_dict(checkpoint_data)
                
                self.current_state = {
                    'agents': checkpoint.agent_states,
                    'tasks': checkpoint.task_progress,
                    'accounts': checkpoint.account_states,
                    'earnings': checkpoint.earnings,
                    'metadata': checkpoint.metadata
                }
                
                logger.info(f"✅ State restored from checkpoint: {checkpoint.id}")
                return True
        
        except sqlite3.Error as e:
            logger.error(f"❌ Failed to restore state: {e}")
            return False
    
    def update_task_progress(
        self,
        task_id: str,
        task_type: str,
        platform: str,
        status: str,
        progress: float = 0.0,
        data: Optional[Dict] = None
    ) -> None:
        """
        Обновить прогресс задачи
        
        Args:
            task_id: ID задачи
            task_type: Тип задачи
            platform: Платформа
            status: Статус
            progress: Прогресс (0.0-1.0)
            data: Дополнительные данные
        """
        task_info = {
            'task_id': task_id,
            'type': task_type,
            'platform': platform,
            'status': status,
            'progress': progress,
            'data': data or {},
            'updated_at': time.time()
        }
        
        self.current_state['tasks'][task_id] = task_info
        
        if not self.demo_mode:
            try:
                with self._get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT OR REPLACE INTO tasks
                        (task_id, type, platform, status, progress, data, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        task_id,
                        task_type,
                        platform,
                        status,
                        progress,
                        json.dumps(data or {}),
                        task_info.get('created_at', time.time()),
                        task_info['updated_at']
                    ))
                    conn.commit()
            
            except sqlite3.Error as e:
                logger.error(f"❌ Failed to update task progress: {e}")
    
    def record_earning(
        self,
        platform: str,
        amount: float,
        task_id: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> None:
        """Записать заработок"""
        earning_record = {
            'timestamp': time.time(),
            'platform': platform,
            'amount': amount,
            'task_id': task_id,
            'metadata': metadata or {}
        }
        
        # Обновить текущий state
        if platform not in self.current_state['earnings']:
            self.current_state['earnings'][platform] = 0.0
        self.current_state['earnings'][platform] += amount
        
        if not self.demo_mode:
            try:
                with self._get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO earnings (timestamp, platform, amount, task_id, metadata)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (
                        earning_record['timestamp'],
                        platform,
                        amount,
                        task_id,
                        json.dumps(metadata or {})
                    ))
                    conn.commit()
                    logger.info(f"✅ Earning recorded: {platform} +{amount}₽")
            
            except sqlite3.Error as e:
                logger.error(f"❌ Failed to record earning: {e}")
    
    def get_total_earnings(self) -> Dict[str, float]:
        """Получить общий заработок по платформам"""
        return self.current_state.get('earnings', {})
    
    def get_pending_tasks(self) -> List[Dict]:
        """Получить незавершенные задачи"""
        return [
            task for task in self.current_state.get('tasks', {}).values()
            if task['status'] not in ['completed', 'failed']
        ]
    
    async def start_auto_checkpoint(self) -> None:
        """Запустить автоматическое сохранение"""
        logger.info(f"🔄 Auto-checkpoint started (interval={self.checkpoint_interval}s)")
        
        while True:
            try:
                await asyncio.sleep(self.checkpoint_interval)
                self.save_checkpoint()
            except asyncio.CancelledError:
                logger.info("🛑 Auto-checkpoint stopped")
                break
            except Exception as e:
                logger.error(f"❌ Auto-checkpoint error: {e}")
    
    def list_checkpoints(self, limit: int = 10) -> List[Dict]:
        """Получить список checkpoints"""
        if self.demo_mode:
            return [cp.to_dict() for cp in self._demo_checkpoints[-limit:]]
        
        try:
            with self._get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, timestamp, metadata
                    FROM checkpoints
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
                
                rows = cursor.fetchall()
                return [
                    {
                        'id': row['id'],
                        'timestamp': row['timestamp'],
                        'metadata': json.loads(row['metadata']) if row['metadata'] else {}
                    }
                    for row in rows
                ]
        
        except sqlite3.Error as e:
            logger.error(f"❌ Failed to list checkpoints: {e}")
            return []


def resumable_task(func: Callable) -> Callable:
    """
    Декоратор для автоматического возобновления задач
    Использование:
    
    @resumable_task
    async def my_task(task_id, state_manager, ...):
        ...
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Извлечение state_manager из kwargs
        state_manager = kwargs.get('state_manager')
        task_id = kwargs.get('task_id') or args[0] if args else None
        
        if not state_manager or not task_id:
            logger.warning("⚠️ @resumable_task: state_manager or task_id not provided")
            return await func(*args, **kwargs)
        
        try:
            # Проверка наличия сохраненного прогресса
            task_progress = state_manager.current_state.get('tasks', {}).get(task_id)
            
            if task_progress and task_progress.get('status') == 'in_progress':
                logger.info(f"🔄 Resuming task: {task_id} from progress {task_progress.get('progress', 0):.1%}")
                kwargs['resume_from'] = task_progress
            
            # Выполнение функции
            result = await func(*args, **kwargs)
            
            # Сохранение успешного завершения
            state_manager.update_task_progress(
                task_id=task_id,
                task_type=kwargs.get('task_type', 'unknown'),
                platform=kwargs.get('platform', 'unknown'),
                status='completed',
                progress=1.0
            )
            state_manager.save_checkpoint()
            
            return result
        
        except Exception as e:
            # Сохранение состояния при ошибке
            logger.error(f"❌ Task {task_id} failed: {e}")
            
            if state_manager:
                state_manager.update_task_progress(
                    task_id=task_id,
                    task_type=kwargs.get('task_type', 'unknown'),
                    platform=kwargs.get('platform', 'unknown'),
                    status='failed',
                    data={'error': str(e)}
                )
                state_manager.save_checkpoint()
            
            raise
    
    return wrapper
