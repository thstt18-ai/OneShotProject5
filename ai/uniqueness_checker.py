import logging
from typing import List
import re

logger = logging.getLogger(__name__)


class UniquenessChecker:
    """Проверка уникальности текста"""
    
    def __init__(self):
        self.known_texts = []
        logger.info("✅ UniquenessChecker инициализирован")
    
    def check_uniqueness(self, text: str, threshold: float = 90.0) -> float:
        """Проверить уникальность текста"""
        try:
            if not self.known_texts:
                self.known_texts.append(text)
                return 100.0
            
            max_similarity = 0.0
            
            for known_text in self.known_texts:
                similarity = self._calculate_similarity(text, known_text)
                max_similarity = max(max_similarity, similarity)
            
            uniqueness = 100.0 - max_similarity
            
            logger.info(f"🔍 Уникальность текста: {uniqueness:.1f}%")
            
            if uniqueness >= threshold:
                self.known_texts.append(text)
            
            return uniqueness
            
        except Exception as e:
            logger.error(f"❌ Ошибка проверки уникальности: {e}")
            return 100.0
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Рассчитать схожесть двух текстов"""
        try:
            words1 = set(self._tokenize(text1.lower()))
            words2 = set(self._tokenize(text2.lower()))
            
            if not words1 or not words2:
                return 0.0
            
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            
            similarity = (intersection / union * 100) if union > 0 else 0.0
            
            return similarity
            
        except Exception as e:
            logger.error(f"❌ Ошибка расчета схожести: {e}")
            return 0.0
    
    def _tokenize(self, text: str) -> List[str]:
        """Разбить текст на слова"""
        text = re.sub(r'[^\w\s]', '', text)
        
        words = text.split()
        
        words = [w for w in words if len(w) > 2]
        
        return words
    
    def is_unique(self, text: str, threshold: float = 90.0) -> bool:
        """Проверить, является ли текст уникальным"""
        uniqueness = self.check_uniqueness(text, threshold)
        return uniqueness >= threshold
    
    def clear_cache(self):
        """Очистить кэш известных текстов"""
        self.known_texts = []
        logger.info("🗑️ Кэш текстов очищен")
