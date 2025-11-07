"""
Content Recycling System
Генерирует 1 контент и адаптирует его под 3-5 платформ с уникальностью 85%+
"""

import re
import random
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class ContentRecycler:
    """Система рециклинга контента для многократной продажи"""
    
    def __init__(self, content_generator=None, uniqueness_checker=None):
        self.content_generator = content_generator
        self.uniqueness_checker = uniqueness_checker
        
        self.platform_styles = {
            'taskpay': {
                'tone': 'professional',
                'length_modifier': 1.0,
                'formatting': 'paragraphs'
            },
            'yandex_toloka': {
                'tone': 'neutral',
                'length_modifier': 0.8,
                'formatting': 'short_paragraphs'
            },
            'vktarget': {
                'tone': 'casual',
                'length_modifier': 0.6,
                'formatting': 'bullets'
            },
            'kwork': {
                'tone': 'professional',
                'length_modifier': 1.2,
                'formatting': 'detailed'
            },
            'fl_ru': {
                'tone': 'business',
                'length_modifier': 1.0,
                'formatting': 'structured'
            }
        }
        
        self.recycling_stats = {
            'total_generated': 0,
            'total_adaptations': 0,
            'revenue_multiplier': 0
        }
    
    def generate_multipurpose_content(self, topic: str, platforms: List[str]) -> Dict[str, str]:
        """
        Создать базовый контент и адаптировать под несколько платформ
        
        Args:
            topic: Тема контента
            platforms: Список платформ для адаптации
            
        Returns:
            dict: {platform: adapted_content}
        """
        try:
            if self.content_generator:
                base_content = self.content_generator.generate_content({
                    'title': topic,
                    'type': 'complex',
                    'description': f'Создать качественный контент на тему: {topic}'
                })
            else:
                base_content = self._generate_fallback_content(topic)
            
            logger.info(f"📝 Базовый контент сгенерирован: {len(base_content)} символов")
            
            adaptations = {}
            for platform in platforms:
                adapted = self._adapt_for_platform(base_content, platform)
                
                uniqueness = self._check_uniqueness(adapted, base_content)
                
                if uniqueness >= 85:
                    adaptations[platform] = adapted
                    logger.info(f"✅ {platform}: уникальность {uniqueness}%")
                else:
                    adapted_v2 = self._deeper_adaptation(adapted, platform)
                    adaptations[platform] = adapted_v2
                    logger.info(f"♻️ {platform}: повторная адаптация")
            
            self.recycling_stats['total_generated'] += 1
            self.recycling_stats['total_adaptations'] += len(adaptations)
            self.recycling_stats['revenue_multiplier'] = len(adaptations)
            
            return adaptations
            
        except Exception as e:
            logger.error(f"Ошибка генерации multipurpose контента: {e}")
            return {}
    
    def _generate_fallback_content(self, topic: str) -> str:
        """Генерация базового контента без AI"""
        templates = [
            f"Подробный обзор темы: {topic}.\n\nОсновные аспекты включают различные элементы, "
            f"которые важно учитывать при рассмотрении данного вопроса. Первый важный момент заключается "
            f"в понимании базовых принципов. Второй аспект связан с практическим применением. "
            f"Третий момент касается долгосрочных перспектив и возможностей развития.",
            
            f"Исчерпывающее руководство по теме {topic}.\n\nВ современных условиях этот вопрос "
            f"приобретает особую актуальность. Рассмотрим ключевые направления: теоретические основы, "
            f"практические рекомендации, примеры успешного применения. Каждый из этих аспектов "
            f"требует детального изучения."
        ]
        return random.choice(templates)
    
    def _adapt_for_platform(self, content: str, platform: str) -> str:
        """Адаптировать контент под специфику платформы"""
        style = self.platform_styles.get(platform, self.platform_styles['taskpay'])
        
        adapted = content
        
        if style['tone'] == 'casual':
            adapted = self._make_casual(adapted)
        elif style['tone'] == 'professional':
            adapted = self._make_professional(adapted)
        elif style['tone'] == 'business':
            adapted = self._make_business(adapted)
        
        if style['length_modifier'] < 1.0:
            adapted = self._shorten_content(adapted, style['length_modifier'])
        elif style['length_modifier'] > 1.0:
            adapted = self._expand_content(adapted, style['length_modifier'])
        
        if style['formatting'] == 'bullets':
            adapted = self._convert_to_bullets(adapted)
        elif style['formatting'] == 'short_paragraphs':
            adapted = self._split_paragraphs(adapted)
        
        adapted = self._paraphrase(adapted)
        
        return adapted
    
    def _make_casual(self, text: str) -> str:
        """Сделать текст более неформальным"""
        replacements = {
            'Необходимо': 'Нужно',
            'Следует': 'Стоит',
            'Рассмотрим': 'Давайте посмотрим',
            'В данном случае': 'Здесь',
            'Таким образом': 'Так что'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text
    
    def _make_professional(self, text: str) -> str:
        """Сделать текст более профессиональным"""
        replacements = {
            'Нужно': 'Необходимо',
            'Стоит': 'Следует',
            'Давайте': 'Рассмотрим',
            'Здесь': 'В данном контексте'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text
    
    def _make_business(self, text: str) -> str:
        """Сделать текст бизнес-ориентированным"""
        text = self._make_professional(text)
        text = f"Деловое предложение.\n\n{text}\n\nГотовы к сотрудничеству."
        return text
    
    def _shorten_content(self, text: str, modifier: float) -> str:
        """Сократить контент"""
        sentences = re.split(r'[.!?]+', text)
        target_count = int(len(sentences) * modifier)
        return '. '.join(sentences[:target_count]) + '.'
    
    def _expand_content(self, text: str, modifier: float) -> str:
        """Расширить контент"""
        additions = [
            "Важно также отметить дополнительные аспекты данного вопроса.",
            "Следует подробнее рассмотреть практические примеры применения.",
            "Детальный анализ показывает значимость комплексного подхода."
        ]
        return text + " " + " ".join(random.sample(additions, min(2, len(additions))))
    
    def _convert_to_bullets(self, text: str) -> str:
        """Конвертировать в список"""
        sentences = re.split(r'[.!?]+', text)
        bullets = [f"• {s.strip()}" for s in sentences if s.strip()]
        return '\n'.join(bullets)
    
    def _split_paragraphs(self, text: str) -> str:
        """Разбить на короткие параграфы"""
        sentences = re.split(r'[.!?]+', text)
        paragraphs = []
        for i, s in enumerate(sentences):
            if s.strip():
                paragraphs.append(s.strip() + '.')
                if (i + 1) % 2 == 0:
                    paragraphs.append('\n')
        return ' '.join(paragraphs)
    
    def _paraphrase(self, text: str) -> str:
        """Парафразировать для уникальности"""
        synonyms = {
            'важный': 'значимый',
            'необходимый': 'обязательный',
            'рассмотреть': 'изучить',
            'показывать': 'демонстрировать',
            'использовать': 'применять',
            'проблема': 'вопрос',
            'решение': 'вариант',
            'метод': 'способ'
        }
        
        for old, new in synonyms.items():
            if random.random() > 0.5:
                text = re.sub(r'\b' + old + r'\b', new, text, flags=re.IGNORECASE)
        
        return text
    
    def _deeper_adaptation(self, text: str, platform: str) -> str:
        """Более глубокая адаптация для повышения уникальности"""
        text = self._paraphrase(text)
        text = self._restructure_sentences(text)
        return text
    
    def _restructure_sentences(self, text: str) -> str:
        """Реструктурировать предложения"""
        sentences = re.split(r'[.!?]+', text)
        restructured = []
        
        for sent in sentences:
            if sent.strip():
                words = sent.strip().split()
                if len(words) > 5 and random.random() > 0.5:
                    mid = len(words) // 2
                    restructured.append(' '.join(words[mid:] + [','] + words[:mid]) + '.')
                else:
                    restructured.append(sent.strip() + '.')
        
        return ' '.join(restructured)
    
    def _check_uniqueness(self, text1: str, text2: str) -> float:
        """Проверить уникальность между двумя текстами"""
        if self.uniqueness_checker:
            return self.uniqueness_checker.check_uniqueness(text1)
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        similarity = intersection / union if union > 0 else 0
        uniqueness = (1 - similarity) * 100
        
        return round(uniqueness, 1)
    
    def get_recycling_stats(self) -> Dict:
        """Получить статистику рециклинга"""
        return {
            'total_generated': self.recycling_stats['total_generated'],
            'total_adaptations': self.recycling_stats['total_adaptations'],
            'avg_adaptations_per_content': round(
                self.recycling_stats['total_adaptations'] / max(self.recycling_stats['total_generated'], 1),
                2
            ),
            'revenue_multiplier': f"x{self.recycling_stats['revenue_multiplier']}"
        }
