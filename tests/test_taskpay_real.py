"""
Тесты для TaskPayClient
Запуск: pytest tests/test_taskpay_real.py -v
Запуск production тестов: TASKPAY_EMAIL=test@example.com TASKPAY_PASSWORD=pass pytest tests/test_taskpay_real.py -v
"""
import asyncio
import os
import pytest
from datetime import datetime
from platforms.taskpay_client import TaskPayClient, FingerprintManager, Session, Task


class TestFingerprintManager:
    """Тесты для менеджера fingerprints"""
    
    def test_load_fingerprints(self):
        """Проверка загрузки fingerprints"""
        manager = FingerprintManager()
        assert len(manager.fingerprints) > 0
        assert manager.current_index == 0
    
    def test_get_next_fingerprint(self):
        """Проверка ротации fingerprints"""
        manager = FingerprintManager()
        fp1 = manager.get_next_fingerprint()
        fp2 = manager.get_next_fingerprint()
        
        assert 'user_agent' in fp1
        assert 'viewport' in fp1
        assert fp1['id'] != fp2['id'] or len(manager.fingerprints) == 1


class TestTaskPayClientDemo:
    """Тесты в demo режиме (без реальных запросов)"""
    
    @pytest.fixture
    async def client(self):
        """Создание клиента в demo режиме"""
        client = TaskPayClient(demo_mode=True)
        yield client
        await client.close()
    
    @pytest.mark.asyncio
    async def test_demo_login(self, client):
        """Тест авторизации в demo режиме"""
        session = await client.login("test@example.com", "password123")
        
        assert isinstance(session, Session)
        assert session.is_authenticated is True
        assert session.email == "test@example.com"
        assert session.balance > 0
        assert session.rating >= 0
    
    @pytest.mark.asyncio
    async def test_demo_get_tasks(self, client):
        """Тест получения заданий в demo режиме"""
        await client.login("test@example.com", "password123")
        tasks = await client.get_available_tasks(limit=10)
        
        assert isinstance(tasks, list)
        assert len(tasks) > 0
        assert all(isinstance(task, Task) for task in tasks)
        assert all(task.price > 0 for task in tasks)
    
    @pytest.mark.asyncio
    async def test_demo_execute_task(self, client):
        """Тест выполнения задания в demo режиме"""
        await client.login("test@example.com", "password123")
        
        result = await client.execute_task(
            task_id="demo_task_001",
            solution_data={"answer": "test solution"}
        )
        
        assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_demo_withdraw(self, client):
        """Тест вывода средств в demo режиме"""
        await client.login("test@example.com", "password123")
        
        tx_id = await client.withdraw(
            amount=100.0,
            wallet="0x1234567890abcdef"
        )
        
        assert isinstance(tx_id, str)
        assert "demo_tx_" in tx_id
    
    @pytest.mark.asyncio
    async def test_context_manager(self):
        """Тест использования как context manager"""
        async with TaskPayClient(demo_mode=True) as client:
            session = await client.login("test@example.com", "password")
            assert session.is_authenticated


class TestTaskPayClientProduction:
    """Тесты для production режима (требуют реальные credentials)"""
    
    @pytest.mark.asyncio
    async def test_client_initialization_production(self):
        """Smoke test: Инициализация клиента в production mode"""
        client = TaskPayClient(demo_mode=False)
        assert client.demo_mode == False
        assert client.fingerprint_manager is not None
        await client.close()
    
    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not os.getenv('TASKPAY_EMAIL') or not os.getenv('TASKPAY_PASSWORD'),
        reason="Требуются TASKPAY_EMAIL и TASKPAY_PASSWORD в .env для real integration теста"
    )
    async def test_real_login(self):
        """Тест реальной авторизации (запускается только если credentials в .env)"""
        import os
        
        client = TaskPayClient(demo_mode=False)
        
        try:
            session = await client.login(
                email=os.getenv('TASKPAY_EMAIL'),
                password=os.getenv('TASKPAY_PASSWORD')
            )
            assert session.is_authenticated
            assert session.email == os.getenv('TASKPAY_EMAIL')
        finally:
            await client.close()
    
    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not os.getenv('TASKPAY_EMAIL') or not os.getenv('TASKPAY_PASSWORD'),
        reason="Требуются credentials в .env"
    )
    async def test_real_get_tasks(self):
        """Тест получения реальных заданий (запускается только если credentials в .env)"""
        import os
        
        client = TaskPayClient(demo_mode=False)
        
        try:
            await client.login(
                email=os.getenv('TASKPAY_EMAIL'),
                password=os.getenv('TASKPAY_PASSWORD')
            )
            tasks = await client.get_available_tasks(limit=5)
            assert isinstance(tasks, list)
            # В реальном режиме может быть 0 заданий - это нормально
        finally:
            await client.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])
