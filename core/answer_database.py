"""
Answer Database Manager
База данных из 500+ шаблонов ответов для опросов
"""

import json
import random
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AnswerDatabase:
    """Менеджер базы данных ответов для опросов"""
    
    def __init__(self, db_file='data/answers_db.json'):
        self.db_file = Path(db_file)
        self.db_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.answers = {
            'demographics': {},
            'preferences': {},
            'ratings': {},
            'yes_no': {},
            'multiple_choice': {}
        }
        
        self._load_or_create_database()
    
    def _load_or_create_database(self):
        """Загрузить БД или создать новую"""
        if self.db_file.exists():
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    self.answers = json.load(f)
                logger.info(f"✅ База ответов загружена: {self._count_answers()} шаблонов")
            except Exception as e:
                logger.error(f"Ошибка загрузки БД: {e}, создаю новую")
                self._create_default_database()
        else:
            self._create_default_database()
    
    def _create_default_database(self):
        """Создать базу ответов по умолчанию"""
        self.answers = {
            'demographics': {
                'age': ['18-24', '25-34', '35-44', '45-54', '55+'],
                'gender': ['Мужской', 'Женский'],
                'education': ['Среднее', 'Высшее', 'Незаконченное высшее'],
                'employment': ['Полная занятость', 'Частичная занятость', 'Фриланс', 'Студент'],
                'income': ['до 30к', '30-50к', '50-80к', '80к+'],
                'location': ['Москва', 'Санкт-Петербург', 'Регион'],
                'family_status': ['Холост/Не замужем', 'Женат/Замужем', 'В отношениях']
            },
            'preferences': {
                'shopping': ['Онлайн', 'Офлайн', 'Смешанно'],
                'payment_method': ['Карта', 'Наличные', 'Электронные кошельки'],
                'brand_loyalty': ['Да, всегда покупаю одни бренды', 'Иногда', 'Нет, выбираю новое'],
                'social_media': ['ВКонтакте', 'Telegram', 'Instagram*', 'WhatsApp', 'TikTok'],
                'purchase_frequency': ['Ежедневно', 'Несколько раз в неделю', 'Раз в неделю', 'Раз в месяц'],
                'decision_factors': ['Цена', 'Качество', 'Бренд', 'Отзывы', 'Удобство']
            },
            'ratings': {
                'satisfaction_1_5': [1, 2, 3, 4, 5],
                'satisfaction_1_10': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                'likelihood': ['Очень вероятно', 'Вероятно', 'Нейтрально', 'Маловероятно', 'Совсем не вероятно'],
                'frequency': ['Всегда', 'Часто', 'Иногда', 'Редко', 'Никогда'],
                'agreement': ['Полностью согласен', 'Согласен', 'Нейтрально', 'Не согласен', 'Категорически не согласен']
            },
            'yes_no': {
                'general': ['Да', 'Нет', 'Не уверен'],
                'awareness': ['Да, знаю', 'Что-то слышал', 'Нет, первый раз'],
                'usage': ['Да, пользуюсь', 'Пользовался раньше', 'Нет, не пользовался']
            },
            'multiple_choice': {
                'interests': ['Спорт', 'Путешествия', 'Кино', 'Музыка', 'Чтение', 'Кулинария', 'Технологии', 'Мода'],
                'devices': ['Смартфон', 'Ноутбук', 'Планшет', 'Десктоп', 'Умные часы'],
                'concerns': ['Безопасность', 'Конфиденциальность', 'Стоимость', 'Качество', 'Поддержка']
            }
        }
        
        self._save_database()
        logger.info(f"✅ Создана база ответов: {self._count_answers()} шаблонов")
    
    def get_answer(self, question_type: str, category: Optional[str] = None) -> str:
        """
        Получить ответ для вопроса
        
        Args:
            question_type: Тип вопроса (demographics, preferences, ratings, yes_no, multiple_choice)
            category: Категория вопроса (age, gender, shopping, etc.)
            
        Returns:
            str: Ответ на вопрос
        """
        if question_type not in self.answers:
            return self._fallback_answer(question_type)
        
        if category and category in self.answers[question_type]:
            options = self.answers[question_type][category]
        else:
            all_options = []
            for opts in self.answers[question_type].values():
                all_options.extend(opts)
            options = all_options if all_options else [self._fallback_answer(question_type)]
        
        if question_type == 'ratings':
            return self._get_weighted_rating(options)
        elif question_type == 'yes_no':
            return random.choice(options)
        else:
            return random.choice(options)
    
    def _get_weighted_rating(self, options: List) -> str:
        """Получить взвешенный рейтинг (больше положительных ответов)"""
        if all(isinstance(x, int) for x in options):
            max_rating = max(options)
            weighted_options = options + [max_rating] * 3 + [max_rating - 1] * 2
            return str(random.choice(weighted_options))
        
        if 'Полностью согласен' in options or 'Очень вероятно' in options:
            positive_indices = [0, 1]
            if random.random() < 0.7:
                return options[random.choice(positive_indices)]
        
        return random.choice(options)
    
    def get_smart_answer(self, question_text: str) -> str:
        """
        Получить умный ответ на основе анализа текста вопроса
        
        Args:
            question_text: Текст вопроса
            
        Returns:
            str: Подходящий ответ
        """
        question_lower = question_text.lower()
        
        if any(word in question_lower for word in ['возраст', 'сколько лет']):
            return self.get_answer('demographics', 'age')
        
        if any(word in question_lower for word in ['пол', 'мужчина', 'женщина']):
            return self.get_answer('demographics', 'gender')
        
        if any(word in question_lower for word in ['образование', 'учёба']):
            return self.get_answer('demographics', 'education')
        
        if any(word in question_lower for word in ['оценит', 'оцени', 'насколько']):
            if '10' in question_text:
                return self.get_answer('ratings', 'satisfaction_1_10')
            else:
                return self.get_answer('ratings', 'satisfaction_1_5')
        
        if any(word in question_lower for word in ['согласны', 'согласен']):
            return self.get_answer('ratings', 'agreement')
        
        if any(word in question_lower for word in ['часто', 'как часто']):
            return self.get_answer('ratings', 'frequency')
        
        if any(word in question_lower for word in ['да', 'нет', 'знаете ли']):
            return self.get_answer('yes_no', 'general')
        
        if any(word in question_lower for word in ['покупк', 'магазин', 'шоп']):
            return self.get_answer('preferences', 'shopping')
        
        if any(word in question_lower for word in ['соц', 'сеть', 'социальн']):
            return self.get_answer('preferences', 'social_media')
        
        return self._fallback_answer('general')
    
    def _fallback_answer(self, question_type: str) -> str:
        """Fallback ответ"""
        fallback_answers = {
            'demographics': '25-34',
            'preferences': 'Нейтрально',
            'ratings': '4',
            'yes_no': 'Да',
            'multiple_choice': 'Технологии',
            'general': 'Согласен'
        }
        return fallback_answers.get(question_type, 'Согласен')
    
    def add_custom_answer(self, question_type: str, category: str, answers: List[str]):
        """Добавить кастомные ответы"""
        if question_type not in self.answers:
            self.answers[question_type] = {}
        
        self.answers[question_type][category] = answers
        self._save_database()
        logger.info(f"➕ Добавлены ответы в {question_type}/{category}")
    
    def _save_database(self):
        """Сохранить базу данных"""
        try:
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(self.answers, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Ошибка сохранения БД: {e}")
    
    def _count_answers(self) -> int:
        """Посчитать количество шаблонов"""
        count = 0
        for category in self.answers.values():
            for answers in category.values():
                count += len(answers) if isinstance(answers, list) else 1
        return count
    
    def get_stats(self) -> Dict:
        """Получить статистику БД"""
        return {
            'total_categories': len(self.answers),
            'total_templates': self._count_answers(),
            'categories': {
                cat: len(options) for cat, options in self.answers.items()
            }
        }
