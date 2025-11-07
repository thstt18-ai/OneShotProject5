"""
ML-оптимизатор для предсказания прибыльности заданий
Использует Random Forest для анализа исторических данных
"""

import os
import json
import pickle
from datetime import datetime, timedelta
from pathlib import Path
import logging

try:
    import numpy as np
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import train_test_split
    import joblib
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("ML библиотеки не установлены. Используется fallback режим.")

logger = logging.getLogger(__name__)


class MLOptimizer:
    """ML-оптимизатор для максимизации прибыли"""
    
    def __init__(self, model_dir='models'):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        self.model_path = self.model_dir / 'task_predictor.pkl'
        
        if ML_AVAILABLE:
            self.model = self._load_or_create_model()
        else:
            self.model = None
        
        self.min_profit_per_minute = 10.0
        
    def _load_or_create_model(self):
        """Загрузить существующую модель или создать новую"""
        if self.model_path.exists():
            try:
                return joblib.load(self.model_path)
            except Exception as e:
                logger.error(f"Ошибка загрузки модели: {e}")
        
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self._train_initial_model(model)
        return model
    
    def _train_initial_model(self, model):
        """Обучить модель на начальных данных"""
        X_train = np.array([
            [10, 1, 0, 4.8, 15, 50],
            [18, 1, 0, 4.8, 25, 100],
            [14, 2, 1, 4.5, 18, 75],
            [20, 3, 2, 4.9, 30, 120],
            [11, 1, 1, 4.7, 12, 45],
        ])
        
        y_train = np.array([50, 100, 75, 120, 45])
        
        try:
            model.fit(X_train, y_train)
            joblib.dump(model, self.model_path)
            logger.info("✅ ML модель обучена и сохранена")
        except Exception as e:
            logger.error(f"Ошибка обучения модели: {e}")
    
    def _save_model(self, model):
        """Сохранить модель"""
        try:
            joblib.dump(model, self.model_path)
        except Exception as e:
            logger.error(f"Ошибка сохранения модели: {e}")
    
    def predict_task_profitability(self, task, platform_stats):
        """
        Предсказать прибыльность задания с использованием ML
        
        Args:
            task: Словарь с данными задания
            platform_stats: Статистика платформы
            
        Returns:
            float: Скор прибыльности (0-10)
        """
        if not ML_AVAILABLE or self.model is None:
            return self._fallback_scoring(task)
        
        try:
            features = self._extract_features(task, platform_stats)
            
            predicted_income = self.model.predict([features])[0]
            
            base_profit = task['price'] / max(task.get('time_minutes', 10), 1)
            
            score = (base_profit / self.min_profit_per_minute) * 10
            
            score *= (predicted_income / 300)
            
            if task.get('urgent', False):
                score *= 1.5
            if task.get('bonus_available', False):
                score *= 1.3
            
            return min(10.0, max(0.0, score))
            
        except Exception as e:
            logger.error(f"Ошибка ML предсказания: {e}")
            return self._fallback_scoring(task)
    
    def _extract_features(self, task, platform_stats):
        """Извлечь признаки для ML-модели"""
        return [
            datetime.now().hour,
            datetime.now().weekday(),
            self._platform_to_id(task.get('platform', 'taskpay')),
            platform_stats.get('my_rating', 4.5),
            task.get('price', 0),
            task.get('time_minutes', 10)
        ]
    
    def _platform_to_id(self, platform_name):
        """Конвертировать название платформы в ID"""
        mapping = {
            'taskpay': 0,
            'yandex_toloka': 1,
            'vktarget': 2,
            'twocaptcha': 3,
            'kwork': 4
        }
        return mapping.get(platform_name.lower(), 0)
    
    def _fallback_scoring(self, task):
        """Простой скоринг без ML"""
        base_score = (task['price'] / max(task.get('time_minutes', 10), 1)) / self.min_profit_per_minute * 10
        
        if task.get('urgent', False):
            base_score *= 1.3
        
        return min(10.0, max(0.0, base_score))
    
    def predict_best_schedule(self, days_ahead=1):
        """
        Спрогнозировать лучший график работы
        
        Args:
            days_ahead: Количество дней для прогноза
            
        Returns:
            list: Топ-часы для работы
        """
        if not ML_AVAILABLE or self.model is None:
            return self._default_schedule()
        
        target_date = datetime.now() + timedelta(days=days_ahead)
        dow = target_date.weekday()
        
        predictions = []
        platforms = ['taskpay', 'yandex_toloka', 'vktarget', 'twocaptcha', 'kwork']
        
        for hour in range(0, 24):
            for platform_id, platform_name in enumerate(platforms):
                features = [hour, dow, platform_id, 4.9, 25, 60]
                
                try:
                    pred_income = self.model.predict([features])[0]
                    
                    predictions.append({
                        'hour': hour,
                        'platform': platform_name,
                        'predicted_income': pred_income,
                        'confidence': 0.85
                    })
                except Exception as e:
                    logger.error(f"Ошибка предсказания для {hour}:00: {e}")
        
        sorted_predictions = sorted(predictions, key=lambda x: x['predicted_income'], reverse=True)
        return sorted_predictions[:10]
    
    def _default_schedule(self):
        """Базовое расписание на основе известных пиковых часов"""
        return [
            {'hour': 18, 'platform': 'taskpay', 'predicted_income': 350, 'confidence': 0.7},
            {'hour': 19, 'platform': 'taskpay', 'predicted_income': 340, 'confidence': 0.7},
            {'hour': 20, 'platform': 'vktarget', 'predicted_income': 320, 'confidence': 0.7},
            {'hour': 11, 'platform': 'yandex_toloka', 'predicted_income': 310, 'confidence': 0.7},
            {'hour': 21, 'platform': 'taskpay', 'predicted_income': 300, 'confidence': 0.7},
            {'hour': 12, 'platform': 'yandex_toloka', 'predicted_income': 290, 'confidence': 0.7},
            {'hour': 22, 'platform': 'vktarget', 'predicted_income': 280, 'confidence': 0.7},
            {'hour': 13, 'platform': 'yandex_toloka', 'predicted_income': 270, 'confidence': 0.7},
        ]
    
    def update_model_with_results(self, task_results):
        """
        Обновить модель на основе реальных результатов
        
        Args:
            task_results: Список результатов выполненных заданий
        """
        if not ML_AVAILABLE or self.model is None or not task_results:
            return
        
        try:
            X_new = []
            y_new = []
            
            for result in task_results:
                features = [
                    result['hour'],
                    result['day_of_week'],
                    self._platform_to_id(result['platform']),
                    result.get('rating', 4.5),
                    result.get('price', 0),
                    result.get('time_minutes', 10)
                ]
                X_new.append(features)
                y_new.append(result['actual_income'])
            
            X_new = np.array(X_new)
            y_new = np.array(y_new)
            
            self.model.fit(X_new, y_new)
            self._save_model(self.model)
            
            logger.info(f"✅ Модель обновлена на {len(task_results)} примерах")
            
        except Exception as e:
            logger.error(f"Ошибка обновления модели: {e}")
    
    def get_optimization_recommendations(self):
        """Получить рекомендации по оптимизации"""
        schedule = self.predict_best_schedule()
        
        if not schedule:
            return {
                'recommendation': 'Работать в стандартные пиковые часы: 18:00-23:00',
                'best_platform': 'taskpay',
                'expected_income': 300
            }
        
        top_hour = schedule[0]
        best_platform = max(set([s['platform'] for s in schedule[:5]]), 
                          key=lambda p: sum(s['predicted_income'] for s in schedule if s['platform'] == p))
        
        return {
            'recommendation': f"Работать с {top_hour['hour']:02d}:00 на {top_hour['platform']}",
            'best_platform': best_platform,
            'expected_income': int(sum(s['predicted_income'] for s in schedule[:8]) / 8),
            'top_hours': [s['hour'] for s in schedule[:5]]
        }
